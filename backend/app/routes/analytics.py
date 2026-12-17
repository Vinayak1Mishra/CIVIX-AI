from collections import Counter, defaultdict
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc
from sqlalchemy.orm import Session, selectinload

from app.authentication.auth import require_role
from app.config import CITY_UTC_OFFSET_MINUTES
from app.database.connection import get_db
from app.models.models import AnomalyAlert, Complaint, utcnow
from app.services.areas import area_for

router = APIRouter()
admin_only = require_role("admin")


CITY_OFFSET = timedelta(minutes=CITY_UTC_OFFSET_MINUTES)


def _today():
    return (utcnow() + CITY_OFFSET).date()


def _daily(rows, days: int):
    """One entry per day, including days with no complaints, so the chart never skips quiet days."""
    counts = Counter((c.created_at + CITY_OFFSET).date() for c in rows)
    today = _today()
    return [{"date": d.isoformat(), "count": counts.get(d, 0)}
            for d in (today - timedelta(days=i) for i in range(days - 1, -1, -1))]


def _since(days: int):
    first = _today() - timedelta(days=days - 1)
    return datetime.combine(first, datetime.min.time()) - CITY_OFFSET


@router.get("/overview")
def get_overview(days: int = Query(30, ge=7, le=365), db: Session = Depends(get_db),
                 current_user=Depends(admin_only)):
    rows = (db.query(Complaint).filter(Complaint.created_at >= _since(days))
            .options(selectinload(Complaint.sla_record), selectinload(Complaint.feedback)).all())

    areas = defaultdict(lambda: {"total": 0, "resolved": 0})
    hours, closed, on_time = [], 0, 0
    for c in rows:
        a = areas[area_for(c.latitude, c.longitude, c.address)]
        a["total"] += 1
        a["resolved"] += c.status == "resolved"
        s = c.sla_record
        if c.status == "resolved" and s and s.resolved_at:
            closed += 1
            on_time += not s.is_overdue
            hours.append((s.resolved_at - (s.assigned_at or c.created_at)).total_seconds() / 3600)
    ratings = [f.rating for c in rows for f in c.feedback[-1:]]
    decided = sum(c.status in ("resolved", "rejected") for c in rows)
    return {
        "period_days": days,
        "total": len(rows),
        "by_status": dict(Counter(c.status for c in rows)),
        "by_category": dict(Counter(c.waste_category or "unknown" for c in rows)),
        "by_severity": dict(Counter(c.severity or "medium" for c in rows)),
        "by_area": sorted(({"area": k, **v} for k, v in areas.items()), key=lambda x: -x["total"]),
        "daily_trend": _daily(rows, days),
        "resolution_rate": round(sum(c.status == "resolved" for c in rows) / len(rows), 3) if rows else None,
        "decided": decided,
        "sla_compliance": round(on_time / closed, 3) if closed else None,
        "avg_resolution_hours": round(sum(hours) / len(hours), 1) if hours else None,
        "avg_rating": round(sum(ratings) / len(ratings), 1) if ratings else None,
        "rating_count": len(ratings),
    }


@router.get("/trends")
def get_trends(days: int = Query(60, ge=7, le=365), db: Session = Depends(get_db),
               current_user=Depends(admin_only)):
    return _daily(db.query(Complaint).filter(Complaint.created_at >= _since(days)).all(), days)


@router.get("/forecast")
def get_forecast(days_ahead: int = Query(7, ge=1, le=14), current_user=Depends(admin_only)):
    """Daily forecast per ward. Returns an error, never invented numbers, if the model is missing."""
    from ai_engine.forecasting.predict import predict_next_days

    try:
        return predict_next_days(days=days_ahead, today=_today())
    except Exception:
        raise HTTPException(503, "The forecasting model is not available.")


@router.get("/forecast/model")
def get_forecast_model(current_user=Depends(admin_only)):
    """How accurate the forecast model was on days it had not seen."""
    from ai_engine.forecasting.predict import load_model
    _, meta = load_model()
    if not meta:
        raise HTTPException(503, "The forecasting model is not available.")
    return {k: meta[k] for k in ("mae", "rmse", "baseline_mae", "test_rows", "history_records",
                                 "history_start", "history_end", "residual_p10", "residual_p90")}


@router.get("/anomalies")
def get_anomalies(db: Session = Depends(get_db), current_user=Depends(admin_only)):
    return db.query(AnomalyAlert).order_by(desc(AnomalyAlert.created_at)).limit(20).all()
