import uuid
from typing import Optional

from fastapi import HTTPException
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.models.models import Complaint, ComplaintHistory, ComplaintStatus as S, utcnow
from app.services.sla_service import close_sla, restart_sla

VALID_CATEGORIES = {"plastic", "paper", "organic", "metal", "construction", "mixed",
                    "household", "commercial", "hazardous", "electronic", "recyclable"}

# What each status may change to. Anything else is refused.
TRANSITIONS = {
    S.registered: {S.pending_review, S.assigned, S.rejected},
    S.pending_review: {S.assigned, S.rejected},
    S.assigned: {S.assigned, S.in_progress, S.rejected},
    S.in_progress: {S.verification_pending, S.assigned},
    S.verification_pending: {S.resolved, S.in_progress, S.verification_pending},
    S.resolved: {S.reopened},
    S.rejected: {S.pending_review},
    S.reopened: {S.pending_review, S.assigned, S.rejected},
}


def label(status) -> str:
    return S(status).value.replace("_", " ")


def find_complaint(db: Session, ref: str) -> Complaint:
    """Look up by database id or by tracking code such as CVX-2026-00012."""
    c = db.query(Complaint).filter(or_(Complaint.id == ref, Complaint.complaint_id == ref.upper())).first()
    if not c:
        raise HTTPException(404, "Complaint not found")
    return c


def generate_complaint_id(db: Session) -> str:
    """Next CVX-YYYY-NNNNN code. Based on the highest existing one, so deleted rows never cause repeats."""
    prefix = f"CVX-{utcnow().year}-"
    last = db.query(func.max(Complaint.complaint_id)).filter(Complaint.complaint_id.like(prefix + "%")).scalar()
    return f"{prefix}{(int(last[len(prefix):]) if last else 0) + 1:05d}"


def record_status_change(db: Session, complaint: Complaint, new_status, changed_by_id, notes: Optional[str] = None):
    """Move a complaint to a new status, refusing changes that make no sense, and log it."""
    old, new = S(complaint.status), S(new_status)
    if new not in TRANSITIONS[old]:
        raise HTTPException(409, f"This complaint is {label(old)}, so it cannot be marked as {label(new)}.")
    now = utcnow()
    db.add(ComplaintHistory(
        id=str(uuid.uuid4()), complaint_id=str(complaint.id), changed_by=str(changed_by_id),
        old_status=old.value, new_status=new.value, notes=notes or None, changed_at=now,
    ))
    complaint.status = new.value
    complaint.updated_at = now
    if new in (S.resolved, S.rejected):
        close_sla(db, complaint)
    elif old in (S.resolved, S.rejected):
        restart_sla(db, complaint)
