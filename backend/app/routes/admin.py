import uuid
import os
import shutil
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Body, UploadFile, File, Form
from sqlalchemy.orm import Session
from sqlalchemy import func, desc

from app.database.connection import get_db
from app.models.models import (
    Complaint, User, Assignment, Verification, Notification,
    ComplaintStatus, SeverityLevel, WorkerMetrics, AIAnalysis,
    AnomalyAlert, SLARecord, ComplaintImage, ImageType
)
from app.authentication.auth import get_current_user, require_role
from app.services.complaint_service import record_status_change
from app.services.notification_service import create_notification
from app.services.ai_service import verify_cleanup as ai_verify_cleanup
from app.services.worker_metrics_service import update_worker_metrics
from ai_engine.garbage_detection.inference import _model_name

router = APIRouter()
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "./storage/complaint_images")


@router.get("/dashboard")
def get_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    total = db.query(Complaint).count()
    registered = db.query(Complaint).filter(Complaint.status == ComplaintStatus.registered).count()
    pending = db.query(Complaint).filter(Complaint.status.in_([
        ComplaintStatus.registered, ComplaintStatus.pending_review, ComplaintStatus.assigned, ComplaintStatus.in_progress
    ])).count()
    resolved = db.query(Complaint).filter(Complaint.status == ComplaintStatus.resolved).count()
    rejected = db.query(Complaint).filter(Complaint.status == ComplaintStatus.rejected).count()
    active_workers = db.query(User).filter(User.role == "worker", User.is_active == True).count()
    overdue = db.query(SLARecord).filter(SLARecord.is_overdue == True).count()

    return {
        "total_complaints": total,
        "registered": registered,
        "pending": pending,
        "resolved": resolved,
        "rejected": rejected,
        "active_workers": active_workers,
        "overdue_complaints": overdue,
        "verification_pending": db.query(Complaint).filter(
            Complaint.status == ComplaintStatus.verification_pending
        ).count(),
    }


@router.get("/complaints")
def get_all_complaints(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    status: Optional[str] = None,
    category: Optional[str] = None,
    severity: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    q = db.query(Complaint)
    if status:
        q = q.filter(Complaint.status == status)
    if category:
        q = q.filter(Complaint.waste_category == category)
    if severity:
        q = q.filter(Complaint.severity == severity)
    total = q.count()
    complaints = q.order_by(desc(Complaint.created_at)).offset(skip).limit(limit).all()

    result = []
    for c in complaints:
        ai = db.query(AIAnalysis).filter(AIAnalysis.complaint_id == c.id).first()
        assignment = db.query(Assignment).filter(Assignment.complaint_id == c.id).first()
        verification = db.query(Verification).filter(Verification.complaint_id == c.id).first()
        worker = None
        if assignment:
            worker = db.query(User).filter(User.id == assignment.worker_id).first()

        orig_img = next((img.file_path for img in c.images if img.image_type == ImageType.original), None)
        if not orig_img and c.images:
            orig_img = c.images[0].file_path
        after_img = next((img.file_path for img in c.images if img.image_type == ImageType.after_cleaning), None)

        result.append({
            "id": str(c.id),
            "complaint_id": c.complaint_id,
            "title": c.title,
            "description": c.description,
            "waste_category": c.waste_category,
            "status": c.status.value if hasattr(c.status, "value") else (str(c.status) if c.status else None),
            "severity": c.severity.value if hasattr(c.severity, "value") else (str(c.severity) if c.severity else None),
            "latitude": c.latitude,
            "longitude": c.longitude,
            "address": c.address,
            "created_at": c.created_at.isoformat() if c.created_at else None,
            "ai_confidence": ai.confidence_score if ai else None,
            "ai_detected": ai.garbage_detected if ai else None,
            "ai_model_name": _model_name if (ai and ai.model_mode == "real") else "Dual-Pipeline (Fine-Tuned Waste YOLOv8 + COCO Auxiliary)",
            "ai_model_mode": ai.model_mode if ai else None,
            "ai_classes": ai.waste_classes if ai else [],
            "ai_coverage": ai.coverage_percentage if ai else 0.0,
            "ai_detection_count": (len(ai.bounding_boxes) if isinstance(ai.bounding_boxes, list) else 0) if ai else 0,
            "assigned_worker": worker.full_name if worker else None,
            "original_image": orig_img,
            "after_image": after_img,
            "verification_status": verification.verification_status if verification else None,
            "improvement_score": verification.improvement_score if verification else None,
            "before_coverage": verification.before_garbage_area if verification else None,
            "after_coverage": verification.after_garbage_area if verification else None,
            "ai_recommendation": verification.ai_recommendation if verification else None,
        })
    return {"total": total, "items": result}


@router.post("/complaints/{complaint_id}/review")
def review_complaint(
    complaint_id: str,
    action: str = Body(..., embed=True),
    notes: str = Body("", embed=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    complaint = db.query(Complaint).filter(
        (Complaint.id == complaint_id) | (Complaint.complaint_id == complaint_id)
    ).first()
    if not complaint:
        raise HTTPException(404, "Complaint not found")

    if action == "approve":
        record_status_change(db, complaint, ComplaintStatus.pending_review, str(current_user.id), notes or "Admin approved")
    elif action == "reject":
        record_status_change(db, complaint, ComplaintStatus.rejected, str(current_user.id), notes or "Admin rejected")
        create_notification(db, str(complaint.citizen_id), "Complaint Rejected",
            f"Your complaint {complaint.complaint_id} was rejected. Reason: {notes}",
            "complaint_rejected", str(complaint.id))
    else:
        raise HTTPException(400, "Action must be 'approve' or 'reject'")

    db.commit()
    return {"message": f"Complaint {action}d successfully"}


@router.post("/assign")
def assign_worker(
    complaint_id: str = Body(..., embed=True),
    worker_id: str = Body(..., embed=True),
    notes: str = Body("", embed=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    complaint = db.query(Complaint).filter(
        (Complaint.id == complaint_id) | (Complaint.complaint_id == complaint_id)
    ).first()
    if not complaint:
        raise HTTPException(404, "Complaint not found")

    worker = db.query(User).filter(User.id == worker_id, User.role == "worker").first()
    if not worker:
        raise HTTPException(404, "Worker not found")

    # Check existing assignment
    existing = db.query(Assignment).filter(Assignment.complaint_id == complaint.id).first()
    if existing:
        existing.worker_id = worker_id
        existing.assigned_by = str(current_user.id)
        existing.assigned_at = datetime.utcnow()
        existing.status = "assigned"
    else:
        assignment = Assignment(
            id=str(uuid.uuid4()),
            complaint_id=complaint.id,
            worker_id=worker_id,
            assigned_by=str(current_user.id),
            status="assigned",
            notes=notes,
        )
        db.add(assignment)

    record_status_change(db, complaint, ComplaintStatus.assigned, str(current_user.id), f"Assigned to {worker.full_name}")

    create_notification(db, worker_id, "New Task Assigned",
        f"You have been assigned complaint {complaint.complaint_id}. Location: {complaint.address}.",
        "task_assigned", str(complaint.id))

    create_notification(db, str(complaint.citizen_id), "Worker Assigned",
        f"A worker has been assigned to your complaint {complaint.complaint_id}.",
        "worker_assigned", str(complaint.id))

    db.commit()
    return {"message": "Worker assigned successfully", "complaint_id": complaint.complaint_id}


@router.post("/approve-resolution")
def approve_resolution(
    complaint_id: str = Body(..., embed=True),
    notes: str = Body("", embed=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    complaint = db.query(Complaint).filter(
        (Complaint.id == complaint_id) | (Complaint.complaint_id == complaint_id)
    ).first()
    if not complaint:
        raise HTTPException(404, "Complaint not found")

    verification = db.query(Verification).filter(Verification.complaint_id == complaint.id).first()
    if verification:
        verification.admin_decision = "approved"
        verification.admin_notes = notes
        verification.admin_approved_at = datetime.utcnow()

    record_status_change(db, complaint, ComplaintStatus.resolved, str(current_user.id), notes or "Admin approved cleanup")

    create_notification(db, str(complaint.citizen_id), "Complaint Resolved",
        f"Your complaint {complaint.complaint_id} has been resolved and verified. Thank you for reporting!",
        "complaint_resolved", str(complaint.id))

    # Update worker metrics
    assignment = db.query(Assignment).filter(Assignment.complaint_id == complaint.id).first()
    if assignment:
        update_worker_metrics(db, assignment.worker_id)

    db.commit()
    return {"message": "Resolution approved, complaint marked as resolved"}


@router.post("/reopen")
def admin_reopen(
    complaint_id: str = Body(..., embed=True),
    notes: str = Body("", embed=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    complaint = db.query(Complaint).filter(
        (Complaint.id == complaint_id) | (Complaint.complaint_id == complaint_id)
    ).first()
    if not complaint:
        raise HTTPException(404, "Complaint not found")

    record_status_change(db, complaint, ComplaintStatus.reopened, str(current_user.id), notes)
    db.commit()
    return {"message": "Complaint reopened"}


@router.get("/workers")
def list_workers(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    workers = db.query(User).filter(User.role == "worker", User.is_active == True).all()
    result = []
    for w in workers:
        metrics = db.query(WorkerMetrics).filter(WorkerMetrics.worker_id == str(w.id)).first()
        active_tasks = db.query(Assignment).filter(
            Assignment.worker_id == str(w.id),
            Assignment.status.in_(["assigned", "in_progress"])
        ).count()
        result.append({
            "id": str(w.id),
            "full_name": w.full_name,
            "email": w.email,
            "is_active": w.is_active,
            "active_tasks": active_tasks,
            "total_assigned": metrics.total_assigned if metrics else 0,
            "total_completed": metrics.total_completed if metrics else 0,
            "avg_resolution_hours": metrics.avg_resolution_hours if metrics else 0,
            "verification_success_rate": metrics.verification_success_rate if metrics else 0,
        })
    return result


@router.get("/anomaly-alerts")
def get_anomaly_alerts(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    alerts = db.query(AnomalyAlert).filter(
        AnomalyAlert.is_acknowledged == False
    ).order_by(desc(AnomalyAlert.created_at)).limit(20).all()
    return alerts


@router.post("/anomaly-alerts/{alert_id}/acknowledge")
def acknowledge_alert(
    alert_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    alert = db.query(AnomalyAlert).filter(AnomalyAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(404, "Alert not found")
    alert.is_acknowledged = True
    db.commit()
    return {"message": "Alert acknowledged"}


@router.get("/recommend-workers")
def recommend_workers(
    complaint_id: str = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    complaint = db.query(Complaint).filter(
        (Complaint.id == complaint_id) | (Complaint.complaint_id == complaint_id)
    ).first()
    if not complaint:
        raise HTTPException(404, "Complaint not found")

    workers = db.query(User).filter(User.role == "worker", User.is_active == True).all()
    worker_dicts = []
    for w in workers:
        active = db.query(Assignment).filter(
            Assignment.worker_id == str(w.id),
            Assignment.status.in_(["assigned", "in_progress"])
        ).count()
        metrics = db.query(WorkerMetrics).filter(WorkerMetrics.worker_id == str(w.id)).first()
        worker_dicts.append({
            "id": str(w.id),
            "full_name": w.full_name,
            "active_tasks": active,
            "verification_success_rate": metrics.verification_success_rate if metrics else 0.85,
            "latitude": complaint.latitude + 0.005,
            "longitude": complaint.longitude + 0.005
        })

    try:
        from optimization.worker_assignment import rank_workers_for_complaint
        ranked = rank_workers_for_complaint(
            worker_dicts,
            complaint.latitude,
            complaint.longitude,
            complaint.severity.value if hasattr(complaint.severity, "value") else str(complaint.severity)
        )
        return ranked[:5]
    except Exception as e:
        return worker_dicts[:5]
