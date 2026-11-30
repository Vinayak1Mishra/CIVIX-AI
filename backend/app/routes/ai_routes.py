import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.models import AIAnalysis, Complaint, DuplicateMatch
from app.authentication.auth import get_current_user, require_role
from app.services.ai_service import analyze_image, verify_cleanup, run_duplicate_detection

router = APIRouter()


@router.post("/analyze-image")
async def analyze_image_endpoint(
    image: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """Standalone image analysis endpoint (pre-submission check)."""
    content = await image.read()
    import os
    import hashlib

    # Basic validation
    allowed = {".jpg", ".jpeg", ".png", ".webp"}
    ext = os.path.splitext(image.filename)[1].lower()
    if ext not in allowed:
        raise HTTPException(400, f"Invalid file type {ext}")

    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(400, "File too large (max 10MB)")

    # Run genuine computer vision inference
    from ai_engine.garbage_detection.inference import detect_garbage
    return detect_garbage(content, filename=image.filename)


@router.get("/duplicates/{complaint_id}")
def get_duplicates(
    complaint_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(require_role("admin"))
):
    complaint = db.query(Complaint).filter(
        (Complaint.id == complaint_id) | (Complaint.complaint_id == complaint_id)
    ).first()
    if not complaint:
        raise HTTPException(404, "Complaint not found")

    matches = db.query(DuplicateMatch).filter(
        DuplicateMatch.complaint_id == complaint.id
    ).all()

    return [{
        "matched_complaint_id": str(m.matched_complaint_id),
        "similarity_score": m.similarity_score,
        "distance_meters": m.distance_meters,
        "time_diff_hours": m.time_diff_hours,
        "duplicate_probability": m.duplicate_probability,
        "flagged_at": m.flagged_at.isoformat() if m.flagged_at else None,
    } for m in matches]


@router.post("/verify-cleanup")
def verify_cleanup_endpoint(
    complaint_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(require_role("admin"))
):
    complaint = db.query(Complaint).filter(
        (Complaint.id == complaint_id) | (Complaint.complaint_id == complaint_id)
    ).first()
    if not complaint:
        raise HTTPException(404, "Complaint not found")
    result = verify_cleanup(db, complaint.id)
    return result
