import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.authentication.auth import get_current_user, require_role
from app.database.connection import get_db
from app.models.models import (
    Assignment, Complaint, ComplaintImage, ComplaintStatus, Feedback, ImageType, SeverityLevel, User, utcnow
)
from app.schemas.schemas import (
    ComplaintDetailResponse, ComplaintListResponse, ComplaintResponse, FeedbackCreate, FeedbackResponse,
    FeedbackInfo, HistoryItem, SLAInfo, VerificationInfo
)
from app.services.ai_service import analyze_image, run_duplicate_detection
from app.services.complaint_service import (
    VALID_CATEGORIES, find_complaint, generate_complaint_id, record_status_change
)
from app.services.hotspot_service import run_anomaly_scan
from app.services.notification_service import create_notification, notify_admins
from app.services.sla_service import create_sla_record
from app.services.storage_service import read_photo, store_photo

router = APIRouter()


def add_image(db: Session, complaint: Complaint, kind: ImageType, jpeg: bytes, name: str, user: User) -> ComplaintImage:
    folder = {"original": "original", "after_cleaning": "after"}.get(kind.value, "reopen")
    row = ComplaintImage(id=str(uuid.uuid4()), complaint_id=complaint.id, image_type=kind.value,
                         file_path=store_photo(jpeg, folder), file_name=(name or "photo.jpg")[-255:],
                         uploaded_by=str(user.id), created_at=utcnow())
    db.add(row)
    return row


@router.post("/", response_model=ComplaintResponse, status_code=201)
def create_complaint(
    title: str = Form(..., min_length=5, max_length=200),
    description: str = Form(..., min_length=10, max_length=3000),
    waste_category: str = Form(...),
    latitude: float = Form(..., ge=-90, le=90),
    longitude: float = Form(..., ge=-180, le=180),
    address: str = Form("", max_length=500),
    image: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("citizen"))
):
    if waste_category not in VALID_CATEGORIES:
        raise HTTPException(422, f"'{waste_category}' is not a waste category. Choose one of: "
                                 f"{', '.join(sorted(VALID_CATEGORIES))}.")
    photo = read_photo(image)

    complaint = None
    for attempt in range(5):  # two people submitting at the same moment could pick the same number
        complaint = Complaint(
            id=str(uuid.uuid4()), complaint_id=generate_complaint_id(db), citizen_id=str(current_user.id),
            title=title.strip(), description=description.strip(), waste_category=waste_category,
            status=ComplaintStatus.registered.value, severity=SeverityLevel.medium.value,
            latitude=latitude, longitude=longitude, address=address.strip(),
            created_at=utcnow(), updated_at=utcnow(),
        )
        db.add(complaint)
        try:
            db.commit()
            break
        except IntegrityError:
            db.rollback()
            if attempt == 4:
                raise HTTPException(503, "The system is busy. Please submit again.")

    add_image(db, complaint, ImageType.original, photo, image.filename, current_user)
    ai = analyze_image(db, complaint.id, photo)
    if ai.severity_estimate in SeverityLevel.__members__:
        complaint.severity = ai.severity_estimate
    duplicates = run_duplicate_detection(db, complaint, photo)
    create_sla_record(db, complaint.id, complaint.severity)
    run_anomaly_scan(db)

    extra = f" Looks similar to {len(duplicates)} nearby report(s)." if duplicates else ""
    notify_admins(db, "New Complaint Received",
                  f"{complaint.complaint_id} was submitted by {current_user.full_name}. "
                  f"AI check: {ai.validation_status.replace('_', ' ')}.{extra}",
                  "complaint_received", str(complaint.id))
    create_notification(db, str(current_user.id), "Complaint Submitted",
                        f"Your complaint {complaint.complaint_id} has been received and is in the review queue.",
                        "complaint_submitted", str(complaint.id))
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
    mine = db.query(Complaint).filter(Complaint.citizen_id == str(current_user.id))
    counts = dict(mine.with_entities(Complaint.status, func.count()).group_by(Complaint.status).all())
    q = mine.filter(Complaint.status == status) if status else mine
    items = (q.options(selectinload(Complaint.images), selectinload(Complaint.ai_analysis),
                       selectinload(Complaint.citizen))
             .order_by(Complaint.created_at.desc()).offset(skip).limit(limit).all())
    return ComplaintListResponse(total=q.count(), items=items, counts=counts, skip=skip, limit=limit)


@router.get("/{complaint_id}", response_model=ComplaintDetailResponse)
def get_complaint(
    complaint_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    c = find_complaint(db, complaint_id)
    is_staff = current_user.role in ("admin", "worker")
    if current_user.role == "citizen" and c.citizen_id != str(current_user.id):
        raise HTTPException(403, "This complaint belongs to another account.")
    if current_user.role == "worker" and not (c.assignment and c.assignment.worker_id == str(current_user.id)):
        raise HTTPException(403, "This task is not assigned to you.")

    data = ComplaintResponse.model_validate(c).model_dump()
    if current_user.role == "worker" and data.get("citizen"):
        data["citizen"]["email"] = ""  # workers do not need the citizen's email
    roles = {"citizen": "Citizen", "worker": "Cleaning worker", "admin": "Administrator"}
    history = [HistoryItem(old_status=h.old_status, new_status=h.new_status, notes=h.notes, changed_at=h.changed_at,
                           by=h.changer.full_name if is_staff and h.changer
                           else roles.get(h.changer.role, "CIVIX AI") if h.changer else "CIVIX AI")
               for h in c.history]
    sla = c.sla_record
    return ComplaintDetailResponse(
        **data, history=history,
        sla=SLAInfo(priority=sla.priority, deadline_hours=sla.deadline_hours, deadline_at=sla.deadline_at,
                    resolved_at=sla.resolved_at, is_overdue=bool(
                        sla.is_overdue or (not sla.resolved_at and sla.deadline_at and sla.deadline_at < utcnow()
                                           and c.status not in ("resolved", "rejected")))) if sla else None,
        assigned_worker=c.assignment.worker.full_name if c.assignment and c.assignment.worker else None,
        assignment_notes=c.assignment.notes if is_staff and c.assignment else None,
        verification=VerificationInfo.model_validate(c.verifications[-1]) if c.verifications else None,
        feedback=FeedbackInfo.model_validate(c.feedback[-1]) if c.feedback else None,
    )


def _own_resolved(db: Session, ref: str, user: User) -> Complaint:
    c = find_complaint(db, ref)
    if c.citizen_id != str(user.id):
        raise HTTPException(404, "Complaint not found")
    return c


@router.post("/{complaint_id}/feedback", response_model=FeedbackResponse, status_code=201)
def submit_feedback(
    complaint_id: str,
    feedback: FeedbackCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("citizen"))
):
    c = _own_resolved(db, complaint_id, current_user)
    if c.status != ComplaintStatus.resolved.value:
        raise HTTPException(409, "You can rate the cleaning once the complaint is resolved.")
    # One rating per person: sending it again changes the earlier one
    fb = c.feedback[-1] if c.feedback else Feedback(id=str(uuid.uuid4()), complaint_id=c.id,
                                                    citizen_id=str(current_user.id))
    fb.rating, fb.message = feedback.rating, (feedback.message or "").strip()[:1000] or None
    fb.cleanliness_confirmed, fb.reopen_requested = feedback.cleanliness_confirmed, feedback.reopen_requested
    fb.created_at = utcnow()
    db.add(fb)
    db.commit()
    return fb


@router.post("/{complaint_id}/reopen")
def request_reopen(
    complaint_id: str,
    reason: str = Form("", max_length=1000),
    image: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("citizen"))
):
    """Reopen a resolved complaint, with an optional reason and new photo."""
    c = _own_resolved(db, complaint_id, current_user)
    if c.status != ComplaintStatus.resolved.value:
        raise HTTPException(409, "Only resolved complaints can be reopened.")
    photo = read_photo(image) if image and image.filename else None
    record_status_change(db, c, ComplaintStatus.reopened, current_user.id, reason.strip() or "Reopened by citizen")
    if photo:
        add_image(db, c, ImageType.reopen_evidence, photo, image.filename, current_user)
    note = f" Reason: {reason.strip()}" if reason.strip() else ""
    notify_admins(db, "Reopen Request", f"{c.complaint_id} was reopened by the citizen.{note}",
                  "reopen_requested", str(c.id))
    previous = db.query(Assignment).filter(Assignment.complaint_id == c.id).first()
    if previous:
        create_notification(db, previous.worker_id, "Complaint Reopened",
                            f"{c.complaint_id}, which you cleaned, was reopened.", "reopen_requested", str(c.id))
    db.commit()
    return {"message": "Complaint reopened", "complaint_id": c.complaint_id}
