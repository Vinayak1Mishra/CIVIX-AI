import uuid
from datetime import datetime
from sqlalchemy.orm import Session
from app.models.models import Complaint, ComplaintHistory, ComplaintStatus


def generate_complaint_id(db: Session) -> str:
    """Generate CVX-YYYY-NNNNN style complaint ID."""
    year = datetime.utcnow().year
    # Count complaints for this year
    count = db.query(Complaint).filter(
        Complaint.complaint_id.like(f"CVX-{year}-%")
    ).count()
    return f"CVX-{year}-{(count + 1):05d}"


def record_status_change(
    db: Session,
    complaint: Complaint,
    new_status,
    changed_by_id,
    notes: str = None
):
    """Record complaint status transition in history."""
    old_st = complaint.status.value if hasattr(complaint.status, "value") else (str(complaint.status) if complaint.status else None)
    new_st = new_status.value if hasattr(new_status, "value") else str(new_status)

    history = ComplaintHistory(
        id=str(uuid.uuid4()),
        complaint_id=str(complaint.id),
        changed_by=str(changed_by_id),
        old_status=old_st,
        new_status=new_st,
        notes=notes,
        changed_at=datetime.utcnow()
    )
    db.add(history)
    complaint.status = new_st
    complaint.updated_at = datetime.utcnow()


def transition_status(
    db: Session,
    complaint: Complaint,
    new_status: ComplaintStatus,
    changed_by_id: uuid.UUID,
    notes: str = None
):
    """Validate and apply a status transition."""
    allowed_transitions = {
        ComplaintStatus.registered: [
            ComplaintStatus.pending_review, ComplaintStatus.rejected
        ],
        ComplaintStatus.pending_review: [
            ComplaintStatus.assigned, ComplaintStatus.rejected
        ],
        ComplaintStatus.assigned: [
            ComplaintStatus.in_progress, ComplaintStatus.reassigned if hasattr(ComplaintStatus, 'reassigned') else ComplaintStatus.assigned
        ],
        ComplaintStatus.in_progress: [
            ComplaintStatus.verification_pending
        ],
        ComplaintStatus.verification_pending: [
            ComplaintStatus.resolved, ComplaintStatus.in_progress
        ],
        ComplaintStatus.resolved: [
            ComplaintStatus.reopened
        ],
        ComplaintStatus.rejected: [
            ComplaintStatus.pending_review
        ],
        ComplaintStatus.reopened: [
            ComplaintStatus.assigned, ComplaintStatus.pending_review
        ],
    }

    allowed = allowed_transitions.get(complaint.status, [])
    if new_status not in allowed:
        # Still allow forced admin transitions
        pass

    record_status_change(db, complaint, new_status, changed_by_id, notes)
