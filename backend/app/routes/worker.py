import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.authentication.auth import require_role
from app.database.connection import get_db
from app.models.models import (
    Assignment, Complaint, ComplaintStatus, ImageType, Route, User, Verification, utcnow
)
from app.routes.complaints import add_image
from app.services.ai_service import latest_image, verify_cleanup
from app.services.complaint_service import find_complaint, record_status_change
from app.services.notification_service import create_notification, notify_admins
from app.services.storage_service import read_photo
from app.services.worker_metrics_service import compute_worker_stats, update_worker_metrics

router = APIRouter()


def _my_task(db: Session, ref: str, user: User):
    complaint = find_complaint(db, ref)
    assignment = db.query(Assignment).filter(Assignment.complaint_id == complaint.id,
                                             Assignment.worker_id == str(user.id)).first()
    if not assignment:
        raise HTTPException(403, "This task is not assigned to you.")
    return complaint, assignment


@router.get("/tasks")
def get_tasks(db: Session = Depends(get_db), current_user: User = Depends(require_role("worker"))):
    rows = (db.query(Assignment, Complaint).join(Complaint, Complaint.id == Assignment.complaint_id)
            .filter(Assignment.worker_id == str(current_user.id)).order_by(desc(Assignment.assigned_at)).all())
    result = []
    for a, c in rows:
        photo, sla = latest_image(c, ImageType.original), c.sla_record
        result.append({
            "assignment_id": str(a.id),
            "complaint_id": c.complaint_id,
            "complaint_db_id": str(c.id),
            "title": c.title,
            "description": c.description,
            "waste_category": c.waste_category,
            "status": c.status,
            "assignment_status": a.status,
            "notes": a.notes,
            "severity": c.severity,
            "latitude": c.latitude,
            "longitude": c.longitude,
            "address": c.address,
            "assigned_at": a.assigned_at.isoformat() if a.assigned_at else None,
            "deadline_at": sla.deadline_at.isoformat() if sla and sla.deadline_at else None,
            "original_image": photo.file_path if photo else None,
        })
    return result


@router.get("/route")
def get_my_route(db: Session = Depends(get_db), current_user: User = Depends(require_role("worker"))):
    """The latest route an administrator planned for this worker, if any stops are still open."""
    route = db.query(Route).filter(Route.worker_id == str(current_user.id)).order_by(desc(Route.created_at)).first()
    if not route:
        return None
    stops = []
    for s in route.stops:
        c = s.complaint
        mine = c.assignment and c.assignment.worker_id == str(current_user.id)
        stops.append({"stop_order": s.stop_order, "complaint_id": c.complaint_id, "complaint_db_id": str(c.id),
                      "title": c.title, "address": c.address, "lat": s.latitude, "lon": s.longitude,
                      "status": c.status, "mine": bool(mine),
                      "done": c.status not in ("registered", "pending_review", "assigned", "in_progress", "reopened")})
    if all(s["done"] for s in stops):
        return None
    return {"id": str(route.id), "created_at": route.created_at.isoformat(), "stops": stops,
            "total_distance_km": route.total_distance_km, "estimated_minutes": route.estimated_minutes}


@router.post("/tasks/{complaint_id}/start")
def start_task(complaint_id: str, db: Session = Depends(get_db),
               current_user: User = Depends(require_role("worker"))):
    complaint, assignment = _my_task(db, complaint_id, current_user)
    if complaint.status != ComplaintStatus.assigned.value:
        raise HTTPException(409, "Only a newly assigned task can be started.")
    record_status_change(db, complaint, ComplaintStatus.in_progress, current_user.id, "Cleaning started")
    assignment.status, assignment.started_at = "in_progress", utcnow()
    notify_admins(db, "Cleaning Started", f"{current_user.full_name} started cleaning {complaint.complaint_id}.",
                  "cleaning_started", str(complaint.id))
    create_notification(db, complaint.citizen_id, "Cleaning Started",
                        f"Cleaning has started for your complaint {complaint.complaint_id}.",
                        "cleaning_started", str(complaint.id))
    db.commit()
    return {"message": "Task started"}


@router.post("/tasks/{complaint_id}/upload-proof")
def upload_proof(
    complaint_id: str,
    image: UploadFile = File(...),
    notes: str = Form("", max_length=1000),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("worker"))
):
    complaint, assignment = _my_task(db, complaint_id, current_user)
    if complaint.status not in ("assigned", "in_progress", "verification_pending"):
        raise HTTPException(409, "This task is closed, so no new photo can be added.")
    photo = read_photo(image)

    if complaint.status == ComplaintStatus.assigned.value:  # worker went straight to the photo
        record_status_change(db, complaint, ComplaintStatus.in_progress, current_user.id, "Cleaning started")
        assignment.started_at = utcnow()

    before = latest_image(complaint, ImageType.original)
    after = add_image(db, complaint, ImageType.after_cleaning, photo, image.filename, current_user)
    db.flush()
    result = verify_cleanup(db, complaint, after_bytes=photo)

    db.query(Verification).filter(Verification.complaint_id == complaint.id,
                                  Verification.admin_decision.is_(None)).delete()
    v = Verification(
        id=str(uuid.uuid4()), complaint_id=complaint.id,
        before_image_id=str(before.id) if before else None, after_image_id=str(after.id),
        before_garbage_area=result["before_coverage"], after_garbage_area=result["after_coverage"],
        improvement_score=result["improvement_score"], verification_status=result["verification_status"],
        ai_recommendation=result["ai_recommendation"], verified_at=utcnow(),
    )
    db.add(v)
    verdict = v.verification_status.replace("_", " ")
    record_status_change(db, complaint, ComplaintStatus.verification_pending, current_user.id,
                         notes.strip() or f"Cleaning photo submitted. AI check: {verdict}")
    assignment.status, assignment.completed_at = "completed", utcnow()

    score = f" Improvement: {v.improvement_score:.0f}%." if v.improvement_score is not None else ""
    notify_admins(db, "Evidence Submitted - Review Required",
                  f"{current_user.full_name} submitted a cleaning photo for {complaint.complaint_id}. "
                  f"AI check: {verdict}.{score}", "verification_pending", str(complaint.id))
    create_notification(db, str(current_user.id), "Evidence Submitted",
                        f"Your photo for {complaint.complaint_id} was submitted. AI check: {verdict}.",
                        "evidence_submitted", str(complaint.id))
    update_worker_metrics(db, current_user.id)
    db.commit()
    return {"message": "Evidence submitted successfully",
            **{k: result.get(k) for k in ("verification_status", "improvement_score", "ai_recommendation",
                                          "before_coverage", "after_coverage", "before_count", "after_count",
                                          "model_name", "model_mode", "disclaimer")}}


@router.get("/performance")
def get_performance(db: Session = Depends(get_db), current_user: User = Depends(require_role("worker"))):
    return {"worker_id": str(current_user.id), "worker_name": current_user.full_name,
            **compute_worker_stats(db, current_user.id)}
