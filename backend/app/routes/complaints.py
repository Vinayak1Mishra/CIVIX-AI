import uuid
import os
import shutil
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.models import (
    Complaint, ComplaintImage, AIAnalysis, DuplicateMatch,
    Notification, Feedback, ComplaintStatus, SeverityLevel, ImageType, User
)
from app.schemas.schemas import (
    ComplaintResponse, ComplaintListResponse, FeedbackCreate, FeedbackResponse
)
from app.authentication.auth import get_current_user, require_role
from app.services.complaint_service import generate_complaint_id, record_status_change
from app.services.ai_service import analyze_image, run_duplicate_detection
from app.services.notification_service import create_notification
from app.services.sla_service import create_sla_record

router = APIRouter()
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "./storage/complaint_images")


def save_upload(file: UploadFile, subfolder: str = "") -> str:
    os.makedirs(os.path.join(UPLOAD_DIR, subfolder), exist_ok=True)
    ext = os.path.splitext(file.filename)[1].lower() or ".jpg"
    fname = f"{uuid.uuid4()}{ext}"
    path = os.path.join(UPLOAD_DIR, subfolder, fname)
    with open(path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    return f"/storage/complaint_images/{subfolder}/{fname}".replace("//", "/")


@router.post("/", response_model=ComplaintResponse, status_code=201)
async def create_complaint(
    title: str = Form(...),
    description: str = Form(...),
    waste_category: str = Form(...),
    latitude: float = Form(...),
    longitude: float = Form(...),
    address: str = Form(""),
    image: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("citizen"))
):
    # Validate waste category
    valid_categories = {"household", "commercial", "construction", "hazardous", "electronic", "organic", "recyclable", "mixed"}
    if waste_category not in valid_categories:
        raise HTTPException(422, f"Invalid waste_category '{waste_category}'. Allowed: {valid_categories}")

    # Validate file type
    allowed = {".jpg", ".jpeg", ".png", ".webp"}
    ext = os.path.splitext(image.filename)[1].lower()
    if ext not in allowed:
        raise HTTPException(400, f"Invalid file type {ext}. Allowed: {allowed}")

    # Save image
    image_path = save_upload(image, "original")

    # Generate complaint ID
    complaint_id_str = generate_complaint_id(db)

    # Create complaint
    complaint = Complaint(
        id=str(uuid.uuid4()),
        complaint_id=complaint_id_str,
        citizen_id=str(current_user.id),
        title=title,
        description=description,
        waste_category=waste_category,
        status=ComplaintStatus.registered,
        severity=SeverityLevel.medium,
        latitude=latitude,
        longitude=longitude,
        address=address,
    )
    db.add(complaint)
    db.flush()

    # Save image record
    img_record = ComplaintImage(
        id=str(uuid.uuid4()),
        complaint_id=complaint.id,
        image_type=ImageType.original,
        file_path=image_path,
        file_name=image.filename,
        uploaded_by=str(current_user.id),
    )
    db.add(img_record)
    db.flush()

    # Run AI analysis
    ai_result = analyze_image(db, complaint.id, image_path)

    # Update severity from AI
    sev_map = {"low": SeverityLevel.low, "medium": SeverityLevel.medium,
               "high": SeverityLevel.high, "critical": SeverityLevel.critical}
    complaint.severity = sev_map.get(ai_result.severity_estimate, SeverityLevel.medium)

    # Run duplicate detection
    run_duplicate_detection(db, complaint.id)

    # Create SLA record
    sev_str = complaint.severity.value if hasattr(complaint.severity, "value") else str(complaint.severity)
    create_sla_record(db, complaint.id, sev_str)

    # Notify admin(s)
    admins = db.query(User).filter(User.role == "admin").all()
    for admin in admins:
        create_notification(
            db, str(admin.id),
            "New Complaint Received",
            f"New complaint {complaint_id_str} submitted by {current_user.full_name}. AI validation: {ai_result.validation_status}.",
            "complaint_received",
            str(complaint.id)
        )

    # Notify citizen
    create_notification(
        db, str(current_user.id),
        "Complaint Submitted",
        f"Your complaint {complaint_id_str} has been received and is being processed.",
        "complaint_submitted",
        str(complaint.id)
    )

    db.commit()
    db.refresh(complaint)
    return complaint


@router.get("/my", response_model=ComplaintListResponse)
def get_my_complaints(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    status: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("citizen"))
):
    q = db.query(Complaint).filter(Complaint.citizen_id == str(current_user.id))
    if status:
        q = q.filter(Complaint.status == status)
    total = q.count()
    complaints = q.order_by(Complaint.created_at.desc()).offset(skip).limit(limit).all()
    return ComplaintListResponse(total=total, items=complaints)


@router.get("/{complaint_id}", response_model=ComplaintResponse)
def get_complaint(
    complaint_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    complaint = db.query(Complaint).filter(
        (Complaint.id == complaint_id) | (Complaint.complaint_id == complaint_id)
    ).first()
    if not complaint:
        raise HTTPException(404, "Complaint not found")
    # Citizens can only see their own
    if current_user.role == "citizen" and complaint.citizen_id != str(current_user.id):
        raise HTTPException(403, "Access denied")
    return complaint


@router.post("/{complaint_id}/feedback", response_model=FeedbackResponse, status_code=201)
def submit_feedback(
    complaint_id: str,
    feedback: FeedbackCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("citizen"))
):
    complaint = db.query(Complaint).filter(
        (Complaint.id == complaint_id) | (Complaint.complaint_id == complaint_id),
        Complaint.citizen_id == str(current_user.id)
    ).first()
    if not complaint:
        raise HTTPException(404, "Complaint not found")

    fb = Feedback(
        id=str(uuid.uuid4()),
        complaint_id=complaint.id,
        citizen_id=str(current_user.id),
        rating=feedback.rating,
        message=feedback.message,
        cleanliness_confirmed=feedback.cleanliness_confirmed,
        reopen_requested=feedback.reopen_requested,
    )
    db.add(fb)
    db.commit()
    db.refresh(fb)
    return fb


@router.post("/{complaint_id}/reopen")
def request_reopen(
    complaint_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("citizen"))
):
    complaint = db.query(Complaint).filter(
        (Complaint.id == complaint_id) | (Complaint.complaint_id == complaint_id),
        Complaint.citizen_id == str(current_user.id)
    ).first()
    if not complaint:
        raise HTTPException(404, "Complaint not found")
    if complaint.status != ComplaintStatus.resolved:
        raise HTTPException(400, "Only resolved complaints can be reopened")

    record_status_change(db, complaint, ComplaintStatus.reopened, str(current_user.id), "Citizen reopen request")

    admins = db.query(User).filter(User.role == "admin").all()
    for admin in admins:
        create_notification(
            db, str(admin.id),
            "Reopen Request",
            f"Citizen requested reopen of {complaint.complaint_id}.",
            "reopen_requested",
            str(complaint.id)
        )

    db.commit()
    return {"message": "Reopen request submitted", "complaint_id": complaint.complaint_id}
