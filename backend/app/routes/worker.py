import uuid
import os
import shutil
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.database.connection import get_db
from app.models.models import (
    Complaint, Assignment, Verification, ComplaintImage, User,
    ComplaintStatus, ImageType, WorkerMetrics
)
from app.authentication.auth import get_current_user, require_role
from app.services.complaint_service import record_status_change
from app.services.notification_service import create_notification
from app.services.ai_service import verify_cleanup as ai_verify
from app.services.worker_metrics_service import update_worker_metrics

router = APIRouter()
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "./storage/complaint_images")


@router.get("/tasks")
def get_tasks(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("worker"))
):
    assignments = db.query(Assignment).filter(
        Assignment.worker_id == str(current_user.id)
    ).order_by(desc(Assignment.assigned_at)).all()

    result = []
    for a in assignments:
        complaint = db.query(Complaint).filter(Complaint.id == a.complaint_id).first()
        if not complaint:
            continue

        images = db.query(ComplaintImage).filter(
            ComplaintImage.complaint_id == complaint.id,
            ComplaintImage.image_type == ImageType.original
        ).first()

        result.append({
            "assignment_id": str(a.id),
            "complaint_id": complaint.complaint_id,
            "complaint_db_id": str(complaint.id),
            "title": complaint.title,
            "description": complaint.description,
            "waste_category": complaint.waste_category,
            "status": complaint.status.value if hasattr(complaint.status, "value") else (str(complaint.status) if complaint.status else None),
            "assignment_status": a.status,
            "severity": complaint.severity.value if hasattr(complaint.severity, "value") else (str(complaint.severity) if complaint.severity else None),
            "latitude": complaint.latitude,
            "longitude": complaint.longitude,
            "address": complaint.address,
            "assigned_at": a.assigned_at.isoformat() if a.assigned_at else None,
            "original_image": images.file_path if images else None,
        })
    return result


@router.post("/tasks/{complaint_id}/start")
def start_task(
    complaint_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("worker"))
):
    complaint = db.query(Complaint).filter(
        (Complaint.id == complaint_id) | (Complaint.complaint_id == complaint_id)
    ).first()
    if not complaint:
        raise HTTPException(404, "Complaint not found")

    assignment = db.query(Assignment).filter(
        Assignment.complaint_id == complaint.id,
        Assignment.worker_id == str(current_user.id)
    ).first()
    if not assignment:
        raise HTTPException(403, "This task is not assigned to you")

    assignment.status = "in_progress"
    assignment.started_at = datetime.utcnow()
    record_status_change(db, complaint, ComplaintStatus.in_progress, str(current_user.id), "Worker started task")

    admins = db.query(User).filter(User.role == "admin").all()
    for admin in admins:
        create_notification(db, str(admin.id), "Cleaning Started",
            f"Worker {current_user.full_name} started cleaning for {complaint.complaint_id}.",
            "cleaning_started", str(complaint.id))

    db.commit()
    return {"message": "Task started"}


@router.post("/tasks/{complaint_id}/upload-proof")
async def upload_proof(
    complaint_id: str,
    image: UploadFile = File(...),
    notes: str = Form(""),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("worker"))
):
    complaint = db.query(Complaint).filter(
        (Complaint.id == complaint_id) | (Complaint.complaint_id == complaint_id)
    ).first()
    if not complaint:
        raise HTTPException(404, "Complaint not found")

    assignment = db.query(Assignment).filter(
        Assignment.complaint_id == complaint.id,
        Assignment.worker_id == str(current_user.id)
    ).first()
    if not assignment:
        raise HTTPException(403, "This task is not assigned to you")

    # Save after-cleaning image
    ext = os.path.splitext(image.filename)[1].lower() or ".jpg"
    fname = f"{uuid.uuid4()}{ext}"
    path = os.path.join(UPLOAD_DIR, "after", fname)
    os.makedirs(os.path.join(UPLOAD_DIR, "after"), exist_ok=True)
    with open(path, "wb") as f:
        shutil.copyfileobj(image.file, f)
    file_url = f"/storage/complaint_images/after/{fname}"

    # Save image record
    after_img = ComplaintImage(
        id=str(uuid.uuid4()),
        complaint_id=complaint.id,
        image_type=ImageType.after_cleaning,
        file_path=file_url,
        file_name=image.filename,
        uploaded_by=str(current_user.id),
    )
    db.add(after_img)
    db.flush()

    # Get original image
    orig_img = db.query(ComplaintImage).filter(
        ComplaintImage.complaint_id == complaint.id,
        ComplaintImage.image_type == ImageType.original
    ).first()

    # Run AI verification
    verify_result = ai_verify(db, complaint.id)

    # Save verification record
    existing_v = db.query(Verification).filter(Verification.complaint_id == complaint.id).first()
    if existing_v:
        db.delete(existing_v)
        db.flush()

    verification = Verification(
        id=str(uuid.uuid4()),
        complaint_id=complaint.id,
        before_image_id=str(orig_img.id) if orig_img else None,
        after_image_id=str(after_img.id),
        before_garbage_area=verify_result.get("before_coverage", 0),
        after_garbage_area=verify_result.get("after_coverage", 0),
        improvement_score=verify_result.get("improvement_score", 0),
        verification_status=verify_result.get("verification_status", "manual_review"),
        ai_recommendation=verify_result.get("ai_recommendation", ""),
        verified_at=datetime.utcnow(),
    )
    db.add(verification)

    # Update complaint status
    record_status_change(db, complaint, ComplaintStatus.verification_pending,
                         str(current_user.id), f"Worker submitted evidence. AI: {verification.verification_status}")

    assignment.status = "completed"
    assignment.completed_at = datetime.utcnow()

    # Notify admins
    admins = db.query(User).filter(User.role == "admin").all()
    for admin in admins:
        create_notification(db, str(admin.id), "Evidence Submitted - Review Required",
            f"Worker {current_user.full_name} submitted cleanup evidence for {complaint.complaint_id}. "
            f"AI result: {verification.verification_status}. Improvement: {verification.improvement_score:.1f}%.",
            "verification_pending", str(complaint.id))

    # Notify worker of AI result
    create_notification(db, str(current_user.id), "Evidence Submitted",
        f"Your cleanup evidence for {complaint.complaint_id} has been submitted. "
        f"AI verification: {verification.verification_status}.",
        "evidence_submitted", str(complaint.id))

    db.commit()
    return {
        "message": "Evidence submitted successfully",
        "verification_status": verification.verification_status,
        "improvement_score": verification.improvement_score,
        "ai_recommendation": verification.ai_recommendation,
        "before_coverage": verification.before_garbage_area,
        "after_coverage": verification.after_garbage_area,
        "before_count": verify_result.get("before_count", 0),
        "after_count": verify_result.get("after_count", 0),
        "model_name": verify_result.get("model_name", "Dual-Pipeline (Fine-Tuned Waste YOLOv8 + COCO Auxiliary)"),
        "model_mode": verify_result.get("model_mode", "real"),
        "disclaimer": verify_result.get("disclaimer", "Estimated 2D bounding-box coverage reduction; administrative approval mandatory.")
    }


@router.get("/performance")
def get_performance(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("worker"))
):
    metrics = db.query(WorkerMetrics).filter(WorkerMetrics.worker_id == str(current_user.id)).first()
    assignments = db.query(Assignment).filter(Assignment.worker_id == str(current_user.id)).all()

    total = len(assignments)
    completed = len([a for a in assignments if a.status == "completed"])
    in_progress = len([a for a in assignments if a.status == "in_progress"])

    return {
        "worker_id": str(current_user.id),
        "worker_name": current_user.full_name,
        "total_assigned": total,
        "total_completed": completed,
        "in_progress": in_progress,
        "avg_resolution_hours": metrics.avg_resolution_hours if metrics else 0,
        "verification_success_rate": metrics.verification_success_rate if metrics else 0,
        "recleaning_rate": metrics.recleaning_rate if metrics else 0,
    }
