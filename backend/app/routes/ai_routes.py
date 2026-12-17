from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.authentication.auth import get_current_user, require_role
from app.database.connection import get_db
from app.models.models import Complaint, DuplicateMatch
from app.services.ai_service import verify_cleanup
from app.services.complaint_service import find_complaint
from app.services.storage_service import read_photo

router = APIRouter()


@router.post("/analyze-image")
def analyze_image_endpoint(image: UploadFile = File(...), current_user=Depends(get_current_user)):
    """Check a photo before submitting it."""
    from ai_engine.garbage_detection.inference import detect_garbage
    return detect_garbage(read_photo(image))


@router.get("/duplicates/{complaint_id}")
def get_duplicates(complaint_id: str, db: Session = Depends(get_db),
                   current_user=Depends(require_role("admin"))):
    """Nearby complaints that may be the same garbage."""
    complaint = find_complaint(db, complaint_id)
    rows = (db.query(DuplicateMatch, Complaint).join(Complaint, Complaint.id == DuplicateMatch.matched_complaint_id)
            .filter(DuplicateMatch.complaint_id == complaint.id)
            .order_by(DuplicateMatch.duplicate_probability.desc()).all())
    return [{
        "matched_complaint_id": str(m.matched_complaint_id),
        "matched_code": c.complaint_id,
        "matched_title": c.title,
        "matched_status": c.status,
        "similarity_score": m.similarity_score,
        "distance_meters": m.distance_meters,
        "time_diff_hours": m.time_diff_hours,
        "duplicate_probability": m.duplicate_probability,
        "flagged_at": m.flagged_at.isoformat() if m.flagged_at else None,
    } for m, c in rows]


@router.post("/verify-cleanup")
def verify_cleanup_endpoint(complaint_id: str, db: Session = Depends(get_db),
                            current_user=Depends(require_role("admin"))):
    return verify_cleanup(db, find_complaint(db, complaint_id))
