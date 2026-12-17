"""
AI Integration Service for CIVIX AI.
Interfaces FastAPI endpoints with ai_engine modules for:
- Garbage Detection and validation
- Duplicate complaint screening
- Cleanup verification
"""
import uuid
from datetime import timedelta

from sqlalchemy.orm import Session

from app.models.models import AIAnalysis, Complaint, ComplaintImage, DuplicateMatch, ImageType, utcnow
from app.services.storage_service import load_photo

MAX_PHOTO_COMPARISONS = 15


def latest_image(complaint: Complaint, kind: ImageType):
    """Newest photo of a kind (a complaint cleaned twice has two after-cleaning photos)."""
    photos = [i for i in complaint.images if i.image_type == kind.value]
    return max(photos, key=lambda i: i.created_at) if photos else None


def analyze_image(db: Session, complaint_id: str, image_bytes: bytes) -> AIAnalysis:
    """Run AI analysis on a complaint photograph and save the findings."""
    from ai_engine.garbage_detection.inference import detect_garbage

    db.query(AIAnalysis).filter(AIAnalysis.complaint_id == str(complaint_id)).delete()
    result = detect_garbage(image_bytes)
    analysis = AIAnalysis(
        id=str(uuid.uuid4()), complaint_id=str(complaint_id), created_at=utcnow(),
        **{k: result[k] for k in ("model_mode", "garbage_detected", "waste_classes", "confidence_score",
                                  "severity_estimate", "bounding_boxes", "coverage_percentage",
                                  "validation_status", "ai_message")})
    db.add(analysis)
    db.flush()
    return analysis


def verify_cleanup(db: Session, complaint: Complaint, after_bytes: bytes = None) -> dict:
    """Compare before and after photographic evidence."""
    from ai_engine.cleanup_verification.verifier import verify_cleanup_evidence

    before = latest_image(complaint, ImageType.reopen_evidence) or latest_image(complaint, ImageType.original)
    after = latest_image(complaint, ImageType.after_cleaning)
    before_bytes = load_photo(before.file_path) if before else b""
    if after_bytes is None:
        after_bytes = load_photo(after.file_path) if after else b""
    if not before_bytes or not after_bytes:
        missing = "original" if not before_bytes else "after-cleaning"
        return {
            "verification_status": "manual_review", "improvement_score": None, "before_coverage": None,
            "after_coverage": None, "before_count": None, "after_count": None, "model_mode": "unavailable",
            "ai_recommendation": f"The {missing} photo is not available, so the AI could not compare. "
                                 "Please check the evidence by eye.",
        }
    return verify_cleanup_evidence(before_bytes, after_bytes)


def run_duplicate_detection(db: Session, complaint: Complaint, image_bytes: bytes = None) -> list:
    """Look for open complaints nearby (500 m, 72 hours) that show the same garbage."""
    from ai_engine.duplicate_detection.detector import extract_image_embedding, find_duplicates, haversine_meters

    recent = db.query(Complaint).filter(
        Complaint.id != complaint.id, Complaint.status.notin_(["rejected", "resolved"]),
        Complaint.created_at >= complaint.created_at - timedelta(hours=72),
        Complaint.latitude.between(complaint.latitude - 0.006, complaint.latitude + 0.006),
        Complaint.longitude.between(complaint.longitude - 0.02, complaint.longitude + 0.02),
    ).all()
    recent.sort(key=lambda c: haversine_meters(complaint.latitude, complaint.longitude, c.latitude, c.longitude))
    if not recent:
        return []

    embedding = extract_image_embedding(image_bytes) if image_bytes else None
    candidates = []
    for i, c in enumerate(recent):
        photo = latest_image(c, ImageType.original) if embedding is not None and i < MAX_PHOTO_COMPARISONS else None
        data = load_photo(photo.file_path) if photo else b""
        candidates.append({"id": str(c.id), "latitude": c.latitude, "longitude": c.longitude,
                           "created_at": c.created_at,
                           "embedding": extract_image_embedding(data) if data else None})

    db.query(DuplicateMatch).filter(DuplicateMatch.complaint_id == str(complaint.id)).delete()
    saved = []
    for m in find_duplicates(embedding, complaint.latitude, complaint.longitude, complaint.created_at, candidates):
        row = DuplicateMatch(id=str(uuid.uuid4()), complaint_id=str(complaint.id), flagged_at=utcnow(), **m)
        db.add(row)
        saved.append(row)
    db.flush()
    return saved
