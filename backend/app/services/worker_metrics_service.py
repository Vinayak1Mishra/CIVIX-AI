from datetime import datetime
from sqlalchemy.orm import Session
from app.models.models import WorkerMetrics, Assignment


def update_worker_metrics(db: Session, worker_id: str):
    """Recalculate and update worker performance metrics."""
    assignments = db.query(Assignment).filter(
        Assignment.worker_id == worker_id
    ).all()

    total = len(assignments)
    completed = [a for a in assignments if a.status == "completed"]
    n_completed = len(completed)

    # Average resolution time
    res_times = []
    for a in completed:
        if a.assigned_at and a.completed_at:
            hours = (a.completed_at - a.assigned_at).total_seconds() / 3600
            res_times.append(hours)
    avg_res = sum(res_times) / len(res_times) if res_times else 0

    metrics = db.query(WorkerMetrics).filter(WorkerMetrics.worker_id == worker_id).first()
    if metrics:
        metrics.total_assigned = total
        metrics.total_completed = n_completed
        metrics.avg_resolution_hours = round(avg_res, 2)
        metrics.last_updated = datetime.utcnow()
    else:
        metrics = WorkerMetrics(
            worker_id=worker_id,
            total_assigned=total,
            total_completed=n_completed,
            avg_resolution_hours=round(avg_res, 2),
            verification_success_rate=0.85,
            recleaning_rate=0.1,
            last_updated=datetime.utcnow()
        )
        db.add(metrics)
