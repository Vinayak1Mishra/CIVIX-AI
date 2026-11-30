import uuid
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models.models import SLARecord, Complaint, ComplaintStatus


SLA_HOURS = {
    "critical": 6,
    "high": 12,
    "medium": 24,
    "low": 48,
}


def create_sla_record(db: Session, complaint_id: str, severity: str = "medium"):
    """Create SLA tracking record for a complaint."""
    hours = SLA_HOURS.get(severity, 24)
    now = datetime.utcnow()
    sla = SLARecord(
        id=str(uuid.uuid4()),
        complaint_id=complaint_id,
        priority=severity,
        deadline_hours=hours,
        assigned_at=now,
        deadline_at=now + timedelta(hours=hours),
        is_overdue=False,
    )
    db.add(sla)
    return sla


def check_overdue(db: Session):
    """Mark overdue SLA records."""
    now = datetime.utcnow()
    overdue = db.query(SLARecord).filter(
        SLARecord.deadline_at < now,
        SLARecord.is_overdue == False,
        SLARecord.resolved_at.is_(None)
    ).all()

    for sla in overdue:
        sla.is_overdue = True
        sla.escalated_at = now

    if overdue:
        db.commit()

    return len(overdue)
