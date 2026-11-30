"""
AI Integration Service for CIVIX AI.
Interfaces FastAPI endpoints with ai_engine modules for:
- Garbage Detection and validation
- Duplicate complaint screening
- Cleanup verification
"""
import os
import sys
import uuid
from datetime import datetime
from pathlib import Path
from sqlalchemy.orm import Session

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app.models.models import AIAnalysis, DuplicateMatch, Complaint, ComplaintImage, ImageType

AI_MODE = os.getenv("AI_MODE", "demo")


def _read_image_bytes(file_path: str) -> bytes:
    """Read binary image bytes robustly across different working directories."""
    if not file_path:
        return b""
    rel = file_path.lstrip("/").replace("storage/", "", 1)
    candidates = [
        file_path,
        os.path.join(".", "storage", rel),
        os.path.join(str(PROJECT_ROOT), "backend", "storage", rel),
        os.path.join(str(PROJECT_ROOT), "storage", rel),
    ]
    for c in candidates:
        if os.path.exists(c) and os.path.isfile(c):
            try:
                with open(c, "rb") as f:
                    return f.read()
            except Exception:
                continue
    return b""


def analyze_image(db: Session, complaint_id: str, image_path: str = None) -> AIAnalysis:
    """Run AI analysis on complaint photograph and persist findings."""
    existing = db.query(AIAnalysis).filter(AIAnalysis.complaint_id == complaint_id).first()
    if existing:
        db.delete(existing)
        db.flush()

    # Read image bytes if available
    img_bytes = _read_image_bytes(image_path)

    from ai_engine.garbage_detection.inference import detect_garbage
    result = detect_garbage(img_bytes, filename=image_path or "complaint.jpg")

    analysis = AIAnalysis(
        id=str(uuid.uuid4()),
        complaint_id=str(complaint_id),
        model_mode=result.get("model_mode", "real"),
        garbage_detected=result.get("garbage_detected", True),
        waste_classes=result.get("waste_classes", []),
        confidence_score=result.get("confidence_score", 0.0),
        severity_estimate=result.get("severity_estimate", "medium"),
        bounding_boxes=result.get("bounding_boxes", []),
        coverage_percentage=result.get("coverage_percentage", 0.0),
        validation_status=result.get("validation_status", "valid"),
        ai_message=result.get("ai_message", "AI processing completed."),
        created_at=datetime.utcnow()
    )
    db.add(analysis)
    db.flush()
    return analysis


def verify_cleanup(db: Session, complaint_id: str) -> dict:
    """Compare before and after photographic evidence."""
    orig_img = db.query(ComplaintImage).filter(
        ComplaintImage.complaint_id == complaint_id,
        ComplaintImage.image_type == ImageType.original
    ).first()

    after_img = db.query(ComplaintImage).filter(
        ComplaintImage.complaint_id == complaint_id,
        ComplaintImage.image_type == ImageType.after_cleaning
    ).first()

    before_bytes = _read_image_bytes(orig_img.file_path if orig_img else None)
    after_bytes = _read_image_bytes(after_img.file_path if after_img else None)

    from ai_engine.cleanup_verification.verifier import verify_cleanup_evidence
    res = verify_cleanup_evidence(before_bytes, after_bytes, "before.jpg", "after.jpg")
    return res


def run_duplicate_detection(db: Session, complaint_id: str) -> list:
    """Check for duplicate complaints near the newly submitted report."""
    new_c = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not new_c or not new_c.latitude or not new_c.longitude:
        return []

    # Get unresolved recent complaints
    recent = db.query(Complaint).filter(
        Complaint.id != complaint_id,
        Complaint.status.notin_(["rejected", "resolved"])
    ).limit(50).all()

    candidates = [{
        "id": str(c.id),
        "latitude": c.latitude,
        "longitude": c.longitude,
        "created_at": c.created_at,
        "waste_category": c.waste_category
    } for c in recent]

    from ai_engine.duplicate_detection.detector import find_duplicates, extract_image_embedding
    dummy_emb = extract_image_embedding(b"civix_dummy_hash")
    matches = find_duplicates(dummy_emb, new_c.latitude, new_c.longitude, new_c.created_at, candidates)

    persisted = []
    for m in matches:
        match_record = DuplicateMatch(
            id=str(uuid.uuid4()),
            complaint_id=str(complaint_id),
            matched_complaint_id=m["matched_complaint_id"],
            similarity_score=m["similarity_score"],
            distance_meters=m["distance_meters"],
            time_diff_hours=m["time_diff_hours"],
            duplicate_probability=m["duplicate_probability"],
            flagged_at=datetime.utcnow()
        )
        db.add(match_record)
        persisted.append(match_record)

    db.flush()
    return persisted
