import uuid
from datetime import timedelta

from sqlalchemy.orm import Session

from app.models.models import Complaint, SLARecord, utcnow

SLA_HOURS = {"critical": 6, "high": 12, "medium": 24, "low": 48}


def create_sla_record(db: Session, complaint_id: str, severity: str = "medium") -> SLARecord:
    """Start the clock for a complaint."""
    hours, now = SLA_HOURS.get(severity, 24), utcnow()
    sla = SLARecord(id=str(uuid.uuid4()), complaint_id=str(complaint_id), priority=severity, deadline_hours=hours,
                    assigned_at=now, deadline_at=now + timedelta(hours=hours), is_overdue=False)
    db.add(sla)
    return sla


def _record(db: Session, complaint: Complaint):
    return db.query(SLARecord).filter(SLARecord.complaint_id == str(complaint.id)).first()


def close_sla(db: Session, complaint: Complaint):
    sla = _record(db, complaint)
    if sla and sla.resolved_at is None:
        sla.resolved_at = utcnow()
        sla.is_overdue = bool(sla.deadline_at and sla.resolved_at > sla.deadline_at)


def restart_sla(db: Session, complaint: Complaint):
    """A reopened complaint gets a fresh deadline."""
    sla = _record(db, complaint)
    if not sla:
        create_sla_record(db, complaint.id, complaint.severity)
        return
    hours = SLA_HOURS.get(complaint.severity, 24)
    sla.priority, sla.deadline_hours, sla.assigned_at = complaint.severity, hours, utcnow()
    sla.deadline_at = sla.assigned_at + timedelta(hours=hours)
    sla.resolved_at, sla.is_overdue, sla.escalated_at = None, False, None


def check_overdue(db: Session) -> int:
    """Flag complaints that have passed their deadline and alert the administrators once."""
    from app.services.notification_service import notify_admins

    now = utcnow()
    late = db.query(SLARecord, Complaint).join(Complaint, Complaint.id == SLARecord.complaint_id).filter(
        SLARecord.deadline_at < now, SLARecord.is_overdue.is_(False), SLARecord.resolved_at.is_(None),
        Complaint.status.notin_(["resolved", "rejected"]),
    ).all()
    for sla, c in late:
        sla.is_overdue, sla.escalated_at = True, now
        # Only worth a message when it has just happened, not for old records being caught up
        if now - sla.deadline_at < timedelta(hours=24):
            notify_admins(db, "Deadline Missed",
                          f"{c.complaint_id} ({c.severity}) has passed its {sla.deadline_hours}-hour target.",
                          "sla_overdue", str(c.id))
    if late:
        db.commit()
    return len(late)
