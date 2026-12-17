import csv
import io
import uuid
from typing import Optional

from fastapi import APIRouter, Body, Depends, HTTPException, Query, Response
from sqlalchemy import case, desc, func, or_
from sqlalchemy.orm import Session, selectinload

from app.authentication.auth import get_password_hash, require_role
from app.database.connection import get_db
from app.models.models import (
    AnomalyAlert, Assignment, Complaint, ComplaintStatus, ImageType, SLARecord, User, Verification, utcnow
)
from app.routes.auth import find_user
from app.schemas.schemas import StaffCreate, UserResponse
from app.services.ai_service import latest_image
from app.services.complaint_service import find_complaint, record_status_change
from app.services.hotspot_service import run_anomaly_scan
from app.services.notification_service import create_notification
from app.services.sla_service import check_overdue
from app.services.worker_metrics_service import compute_worker_stats, last_known_location, update_worker_metrics

router = APIRouter()
admin_only = require_role("admin")
S = ComplaintStatus


@router.get("/dashboard")
def get_dashboard(db: Session = Depends(get_db), current_user: User = Depends(admin_only)):
    check_overdue(db)
    counts = dict(db.query(Complaint.status, func.count()).group_by(Complaint.status).all())
    overdue = (db.query(SLARecord).join(Complaint, Complaint.id == SLARecord.complaint_id)
               .filter(SLARecord.is_overdue.is_(True), Complaint.status.notin_(["resolved", "rejected"])).count())
    return {
        "total_complaints": sum(counts.values()),
        "registered": counts.get("registered", 0),
        "pending": sum(counts.get(s, 0) for s in
                       ("registered", "pending_review", "assigned", "in_progress", "reopened")),
        "resolved": counts.get("resolved", 0),
        "rejected": counts.get("rejected", 0),
        "reopened": counts.get("reopened", 0),
        "active_workers": db.query(User).filter(User.role == "worker", User.is_active.is_(True)).count(),
        "overdue_complaints": overdue,
        "verification_pending": counts.get("verification_pending", 0),
    }


def _filtered(db: Session, status, category, severity, search, overdue, worker_id=None):
    q = db.query(Complaint)
    if status:
        q = q.filter(Complaint.status == status)
    if category:
        q = q.filter(Complaint.waste_category == category)
    if severity:
        q = q.filter(Complaint.severity == severity)
    if search and search.strip():
        like = "%" + search.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        q = q.filter(or_(*(col.ilike(like, escape="\\") for col in
                           (Complaint.complaint_id, Complaint.title, Complaint.address, Complaint.description))))
    if overdue:
        q = q.join(SLARecord, SLARecord.complaint_id == Complaint.id).filter(
            SLARecord.is_overdue.is_(True), Complaint.status.notin_(["resolved", "rejected"]))
    if worker_id:
        q = q.join(Assignment, Assignment.complaint_id == Complaint.id).filter(Assignment.worker_id == worker_id)
    return q


def _ordered(q, sort):
    if sort == "oldest":
        return q.order_by(Complaint.created_at)
    if sort == "severity":
        rank = case({"critical": 0, "high": 1, "medium": 2, "low": 3}, value=Complaint.severity, else_=4)
        return q.order_by(rank, desc(Complaint.created_at))
    return q.order_by(desc(Complaint.created_at))


@router.get("/complaints")
def get_all_complaints(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    status: Optional[str] = None,
    category: Optional[str] = None,
    severity: Optional[str] = None,
    search: Optional[str] = Query(None, max_length=100),
    overdue: bool = False,
    open_only: bool = False,
    id: Optional[str] = None,
    sort: str = Query("newest", pattern="^(newest|oldest|severity)$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(admin_only)
):
    q = _filtered(db, status, category, severity, search, overdue)
    if id:
        q = q.filter(Complaint.id == id)
    if open_only:
        q = q.filter(Complaint.status.in_(["registered", "pending_review", "assigned", "in_progress", "reopened"]))
    total = q.count()
    rows = _ordered(q, sort).options(
        selectinload(Complaint.images), selectinload(Complaint.ai_analysis), selectinload(Complaint.sla_record),
        selectinload(Complaint.verifications), selectinload(Complaint.feedback),
        selectinload(Complaint.assignment).selectinload(Assignment.worker),
    ).offset(skip).limit(limit).all()

    from ai_engine.garbage_detection.inference import load_models
    import ai_engine.garbage_detection.inference as vision
    load_models()

    result = []
    for c in rows:
        ai, sla = c.ai_analysis, c.sla_record
        v = c.verifications[-1] if c.verifications else None
        before = latest_image(c, ImageType.original)
        after, reopen = latest_image(c, ImageType.after_cleaning), latest_image(c, ImageType.reopen_evidence)
        result.append({
            "id": str(c.id),
            "complaint_id": c.complaint_id,
            "title": c.title,
            "description": c.description,
            "waste_category": c.waste_category,
            "status": c.status,
            "severity": c.severity,
            "latitude": c.latitude,
            "longitude": c.longitude,
            "address": c.address,
            "created_at": c.created_at.isoformat() if c.created_at else None,
            "deadline_at": sla.deadline_at.isoformat() if sla and sla.deadline_at else None,
            "is_overdue": bool(sla and sla.is_overdue and c.status not in ("resolved", "rejected")),
            "ai_confidence": ai.confidence_score if ai else None,
            "ai_detected": ai.garbage_detected if ai else None,
            "ai_validation": ai.validation_status if ai else None,
            "ai_message": ai.ai_message if ai else None,
            "ai_model_name": vision._model_name if ai and ai.model_mode == "real" else None,
            "ai_model_mode": ai.model_mode if ai else None,
            "ai_classes": (ai.waste_classes or []) if ai else [],
            "ai_coverage": ai.coverage_percentage if ai else None,
            "ai_boxes": (ai.bounding_boxes or []) if ai else [],
            "ai_detection_count": len(ai.bounding_boxes or []) if ai else None,
            "assigned_worker": c.assignment.worker.full_name if c.assignment and c.assignment.worker else None,
            "original_image": before.file_path if before else None,
            "after_image": after.file_path if after else None,
            "reopen_image": reopen.file_path if reopen else None,
            "verification_status": v.verification_status if v else None,
            "improvement_score": v.improvement_score if v else None,
            "before_coverage": v.before_garbage_area if v else None,
            "after_coverage": v.after_garbage_area if v else None,
            "ai_recommendation": v.ai_recommendation if v else None,
            "rating": c.feedback[-1].rating if c.feedback else None,
            "feedback": c.feedback[-1].message if c.feedback else None,
        })
    return {"total": total, "items": result, "skip": skip, "limit": limit}


def _csv_safe(value):
    """Stops a spreadsheet from running text that starts like a formula."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


@router.get("/complaints/export")
def export_complaints(
    status: Optional[str] = None, category: Optional[str] = None, severity: Optional[str] = None,
    search: Optional[str] = Query(None, max_length=100), overdue: bool = False,
    db: Session = Depends(get_db), current_user: User = Depends(admin_only)
):
    """The current list as a CSV file for Excel."""
    rows = _ordered(_filtered(db, status, category, severity, search, overdue), "newest").options(
        selectinload(Complaint.sla_record), selectinload(Complaint.assignment).selectinload(Assignment.worker),
        selectinload(Complaint.feedback)).all()
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["Complaint ID", "Title", "Category", "Severity", "Status", "Address", "Latitude", "Longitude",
                "Submitted (UTC)", "Deadline (UTC)", "Resolved (UTC)", "Overdue", "Worker", "Rating"])
    stamp = lambda d: d.strftime("%Y-%m-%d %H:%M") if d else ""
    for c in rows:
        sla = c.sla_record
        w.writerow([c.complaint_id, _csv_safe(c.title), c.waste_category, c.severity, c.status, _csv_safe(c.address),
                    c.latitude, c.longitude, stamp(c.created_at), stamp(sla.deadline_at) if sla else "",
                    stamp(sla.resolved_at) if sla else "", "yes" if sla and sla.is_overdue else "no",
                    _csv_safe(c.assignment.worker.full_name) if c.assignment and c.assignment.worker else "",
                    c.feedback[-1].rating if c.feedback else ""])
    return Response("\ufeff" + out.getvalue(), media_type="text/csv; charset=utf-8", headers={
        "Content-Disposition": f'attachment; filename="civix-complaints-{utcnow():%Y-%m-%d}.csv"'})


@router.post("/complaints/{complaint_id}/review")
def review_complaint(
    complaint_id: str,
    action: str = Body(..., embed=True),
    notes: str = Body("", embed=True, max_length=1000),
    db: Session = Depends(get_db),
    current_user: User = Depends(admin_only)
):
    c = find_complaint(db, complaint_id)
    notes = notes.strip()
    if action == "approve":
        record_status_change(db, c, S.pending_review, current_user.id, notes or "Approved for cleaning")
        create_notification(db, c.citizen_id, "Complaint Approved",
                            f"Your complaint {c.complaint_id} was checked and is waiting for a worker.",
                            "complaint_approved", str(c.id))
    elif action == "reject":
        record_status_change(db, c, S.rejected, current_user.id, notes or "Rejected by administrator")
        assignment = db.query(Assignment).filter(Assignment.complaint_id == c.id).first()
        if assignment and assignment.status != "completed":
            create_notification(db, assignment.worker_id, "Task Cancelled",
                                f"{c.complaint_id} was rejected, so no cleaning is needed.", "task_cancelled", str(c.id))
            db.delete(assignment)
        create_notification(db, c.citizen_id, "Complaint Rejected",
                            f"Your complaint {c.complaint_id} was rejected." + (f" Reason: {notes}" if notes else ""),
                            "complaint_rejected", str(c.id))
    else:
        raise HTTPException(400, "Action must be 'approve' or 'reject'")
    db.commit()
    return {"message": "Complaint approved" if action == "approve" else "Complaint rejected"}


@router.post("/assign")
def assign_worker(
    complaint_id: str = Body(..., embed=True),
    worker_id: str = Body(..., embed=True),
    notes: str = Body("", embed=True, max_length=1000),
    db: Session = Depends(get_db),
    current_user: User = Depends(admin_only)
):
    c = find_complaint(db, complaint_id)
    worker = db.query(User).filter(User.id == worker_id, User.role == "worker", User.is_active.is_(True)).first()
    if not worker:
        raise HTTPException(404, "Worker not found")

    record_status_change(db, c, S.assigned, current_user.id, f"Assigned to {worker.full_name}")
    a = db.query(Assignment).filter(Assignment.complaint_id == c.id).first()
    if a and a.worker_id != worker.id and a.status != "completed":
        create_notification(db, a.worker_id, "Task Reassigned",
                            f"{c.complaint_id} has been given to another worker.", "task_reassigned", str(c.id))
    if not a:
        a = Assignment(id=str(uuid.uuid4()), complaint_id=c.id)
        db.add(a)
    a.worker_id, a.assigned_by, a.status = worker.id, str(current_user.id), "assigned"
    a.notes, a.assigned_at = notes.strip() or None, utcnow()
    a.accepted_at = a.started_at = a.completed_at = None

    create_notification(db, worker.id, "New Task Assigned",
                        f"You have been assigned {c.complaint_id}. Location: {c.address or 'see map'}.",
                        "task_assigned", str(c.id))
    create_notification(db, c.citizen_id, "Worker Assigned",
                        f"A worker has been assigned to your complaint {c.complaint_id}.", "worker_assigned", str(c.id))
    update_worker_metrics(db, worker.id)
    db.commit()
    return {"message": "Worker assigned successfully", "complaint_id": c.complaint_id}


def _decide(db: Session, c: Complaint, decision: str, notes: str):
    v = db.query(Verification).filter(Verification.complaint_id == c.id).order_by(desc(Verification.verified_at)).first()
    if v:
        v.admin_decision, v.admin_notes, v.admin_approved_at = decision, notes or None, utcnow()


@router.post("/approve-resolution")
def approve_resolution(
    complaint_id: str = Body(..., embed=True),
    notes: str = Body("", embed=True, max_length=1000),
    db: Session = Depends(get_db),
    current_user: User = Depends(admin_only)
):
    c = find_complaint(db, complaint_id)
    record_status_change(db, c, S.resolved, current_user.id, notes.strip() or "Cleanup approved")
    _decide(db, c, "approved", notes.strip())
    create_notification(db, c.citizen_id, "Complaint Resolved",
                        f"Your complaint {c.complaint_id} has been cleaned and verified. You can now rate it.",
                        "complaint_resolved", str(c.id))
    if c.assignment:
        create_notification(db, c.assignment.worker_id, "Cleanup Approved",
                            f"Your cleaning of {c.complaint_id} was approved.", "cleanup_approved", str(c.id))
        update_worker_metrics(db, c.assignment.worker_id)
    db.commit()
    return {"message": "Resolution approved, complaint marked as resolved"}


@router.post("/send-back")
def send_back(
    complaint_id: str = Body(..., embed=True),
    notes: str = Body("", embed=True, max_length=1000),
    db: Session = Depends(get_db),
    current_user: User = Depends(admin_only)
):
    """The cleaning photo is not good enough: return the task to the worker."""
    c = find_complaint(db, complaint_id)
    if c.status != S.verification_pending.value or not c.assignment:
        raise HTTPException(409, "Only a task waiting for verification can be sent back.")
    notes = notes.strip()
    record_status_change(db, c, S.in_progress, current_user.id, notes or "Sent back for re-cleaning")
    _decide(db, c, "rejected", notes)
    c.assignment.status, c.assignment.completed_at = "in_progress", None
    if notes:
        c.assignment.notes = notes
    create_notification(db, c.assignment.worker_id, "Re-cleaning Needed",
                        f"{c.complaint_id} needs more cleaning." + (f" Note: {notes}" if notes else ""),
                        "reclean_required", str(c.id))
    update_worker_metrics(db, c.assignment.worker_id)
    db.commit()
    return {"message": "Task sent back to the worker"}


@router.post("/reopen")
def admin_reopen(
    complaint_id: str = Body(..., embed=True),
    notes: str = Body("", embed=True, max_length=1000),
    db: Session = Depends(get_db),
    current_user: User = Depends(admin_only)
):
    c = find_complaint(db, complaint_id)
    target = S.pending_review if c.status == S.rejected.value else S.reopened
    record_status_change(db, c, target, current_user.id, notes.strip() or "Reopened by administrator")
    create_notification(db, c.citizen_id, "Complaint Reopened",
                        f"Your complaint {c.complaint_id} was reopened by the administrator.",
                        "complaint_reopened", str(c.id))
    db.commit()
    return {"message": "Complaint reopened"}


# ─────────────────────── STAFF ───────────────────────

@router.get("/workers")
def list_workers(include_inactive: bool = False, db: Session = Depends(get_db),
                 current_user: User = Depends(admin_only)):
    q = db.query(User).filter(User.role == "worker")
    if not include_inactive:
        q = q.filter(User.is_active.is_(True))
    return [{"id": str(w.id), "full_name": w.full_name, "email": w.email, "is_active": w.is_active,
             **compute_worker_stats(db, w.id)} for w in q.order_by(User.full_name)]


@router.post("/staff", response_model=UserResponse, status_code=201)
def create_staff(data: StaffCreate, db: Session = Depends(get_db), current_user: User = Depends(admin_only)):
    if find_user(db, data.email):
        raise HTTPException(400, "This email is already registered.")
    user = User(id=str(uuid.uuid4()), email=data.email.lower(), full_name=" ".join(data.full_name.split()),
                hashed_password=get_password_hash(data.password), role=data.role, is_active=True)
    db.add(user)
    db.commit()
    return user


@router.patch("/workers/{worker_id}/active")
def set_worker_active(worker_id: str, is_active: bool = Body(..., embed=True), db: Session = Depends(get_db),
                      current_user: User = Depends(admin_only)):
    worker = db.query(User).filter(User.id == worker_id, User.role == "worker").first()
    if not worker:
        raise HTTPException(404, "Worker not found")
    if not is_active:
        open_tasks = compute_worker_stats(db, worker.id)["active_tasks"]
        if open_tasks:
            raise HTTPException(409, f"{worker.full_name} still has {open_tasks} open task(s). Reassign them first.")
    worker.is_active = is_active
    db.commit()
    return {"message": f"{worker.full_name} is now {'active' if is_active else 'inactive'}"}


@router.get("/recommend-workers")
def recommend_workers(complaint_id: str = Query(...), db: Session = Depends(get_db),
                      current_user: User = Depends(admin_only)):
    from optimization.worker_assignment import rank_workers_for_complaint

    c = find_complaint(db, complaint_id)
    workers = []
    for w in db.query(User).filter(User.role == "worker", User.is_active.is_(True)):
        stats, loc = compute_worker_stats(db, w.id), last_known_location(db, w.id)
        workers.append({"id": str(w.id), "full_name": w.full_name, "active_tasks": stats["active_tasks"],
                        "verification_success_rate": stats["verification_success_rate"],
                        "latitude": loc["lat"] if loc else None, "longitude": loc["lon"] if loc else None})
    ranked = rank_workers_for_complaint(workers, c.latitude, c.longitude, c.severity or "medium")
    current = c.assignment.worker_id if c.assignment else None
    return [{**r, "is_current": r["worker_id"] == current} for r in ranked]


# ─────────────────────── ANOMALY ALERTS ───────────────────────

@router.get("/anomaly-alerts")
def get_anomaly_alerts(acknowledged: bool = False, db: Session = Depends(get_db),
                       current_user: User = Depends(admin_only)):
    return (db.query(AnomalyAlert).filter(AnomalyAlert.is_acknowledged.is_(acknowledged))
            .order_by(desc(AnomalyAlert.created_at)).limit(20).all())


@router.post("/anomaly-scan")
def scan_anomalies(db: Session = Depends(get_db), current_user: User = Depends(admin_only)):
    created = run_anomaly_scan(db)
    db.commit()
    return {"new_alerts": len(created)}


@router.post("/anomaly-alerts/{alert_id}/acknowledge")
def acknowledge_alert(alert_id: str, db: Session = Depends(get_db), current_user: User = Depends(admin_only)):
    alert = db.query(AnomalyAlert).filter(AnomalyAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(404, "Alert not found")
    alert.is_acknowledged = True
    db.commit()
    return {"message": "Alert acknowledged"}
