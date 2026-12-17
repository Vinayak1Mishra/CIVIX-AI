from sqlalchemy.orm import Session

from app.models.models import Assignment, ComplaintHistory, SLARecord, WorkerMetrics, utcnow


def compute_worker_stats(db: Session, worker_id: str) -> dict:
    """Performance figures counted from the actual records. None means there is no data yet."""
    rows = db.query(Assignment).filter(Assignment.worker_id == str(worker_id)).all()
    ids = [a.complaint_id for a in rows]
    completed = [a for a in rows if a.status == "completed"]
    hours = [(a.completed_at - a.assigned_at).total_seconds() / 3600
             for a in completed if a.completed_at and a.assigned_at and a.completed_at >= a.assigned_at]

    approved = sent_back = overdue = 0
    if ids:
        for old, new in db.query(ComplaintHistory.old_status, ComplaintHistory.new_status).filter(
                ComplaintHistory.complaint_id.in_(ids), ComplaintHistory.old_status == "verification_pending"):
            approved += new == "resolved"
            sent_back += new == "in_progress"
        overdue = db.query(SLARecord).filter(SLARecord.complaint_id.in_(ids), SLARecord.is_overdue.is_(True)).count()
    reviewed = approved + sent_back
    return {
        "total_assigned": len(rows),
        "total_completed": len(completed),
        "active_tasks": sum(a.status in ("assigned", "accepted", "in_progress") for a in rows),
        "in_progress": sum(a.status == "in_progress" for a in rows),
        "total_overdue": overdue,
        "avg_resolution_hours": round(sum(hours) / len(hours), 1) if hours else None,
        "reviewed": reviewed,
        "verification_success_rate": round(approved / reviewed, 2) if reviewed else None,
        "recleaning_rate": round(sent_back / reviewed, 2) if reviewed else None,
    }


def update_worker_metrics(db: Session, worker_id: str) -> dict:
    """Recalculate the figures and keep a copy in worker_metrics."""
    db.flush()
    stats = compute_worker_stats(db, worker_id)
    m = db.query(WorkerMetrics).filter(WorkerMetrics.worker_id == str(worker_id)).first()
    if not m:
        m = WorkerMetrics(worker_id=str(worker_id))
        db.add(m)
    for k in ("total_assigned", "total_completed", "total_overdue"):
        setattr(m, k, stats[k])
    for k in ("avg_resolution_hours", "verification_success_rate", "recleaning_rate"):
        setattr(m, k, stats[k] or 0.0)
    m.last_updated = utcnow()
    return stats


def last_known_location(db: Session, worker_id: str):
    """Where the worker was last sent: the site of their most recently started or finished task."""
    rows = db.query(Assignment).filter(Assignment.worker_id == str(worker_id)).all()
    rows = [a for a in rows if a.completed_at or a.started_at]
    if not rows:
        return None
    last = max(rows, key=lambda a: a.completed_at or a.started_at)
    return {"lat": last.complaint.latitude, "lon": last.complaint.longitude,
            "complaint_id": last.complaint.complaint_id}
