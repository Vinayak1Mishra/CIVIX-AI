from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import Optional

from app.database.connection import get_db
from app.models.models import Complaint, ComplaintStatus, Hotspot
from app.authentication.auth import get_current_user, require_role
from app.services.hotspot_service import run_hotspot_detection

router = APIRouter()


@router.get("/complaints")
def get_map_complaints(
    status: Optional[str] = None,
    category: Optional[str] = None,
    severity: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """Return complaint coordinates and status for map markers."""
    q = db.query(Complaint).filter(Complaint.latitude.isnot(None))
    if status:
        q = q.filter(Complaint.status == status)
    if category:
        q = q.filter(Complaint.waste_category == category)
    if severity:
        q = q.filter(Complaint.severity == severity)

    complaints = q.order_by(desc(Complaint.created_at)).limit(500).all()

    # Red = waiting, orange = being cleaned or checked, green = done, gray = rejected
    def status_color(s):
        s = s.value if hasattr(s, 'value') else str(s)
        if s == "resolved":
            return "green"
        elif s in ("in_progress", "verification_pending"):
            return "orange"
        elif s in ("rejected",):
            return "gray"
        return "red"

    return [{
        "id": str(c.id),
        "complaint_id": c.complaint_id,
        "lat": c.latitude,
        "lon": c.longitude,
        "status": c.status.value if hasattr(c.status, "value") else (str(c.status) if c.status else "unknown"),
        "color": status_color(c.status),
        "severity": c.severity.value if hasattr(c.severity, "value") else (str(c.severity) if c.severity else "medium"),
        "waste_category": c.waste_category,
        "title": c.title,
        "address": c.address,
        "created_at": c.created_at.isoformat() if c.created_at else None,
    } for c in complaints]


def _hotspot_list(hotspots):
    return [{
        "id": str(h.id),
        "hotspot_code": h.hotspot_code,
        "area_name": h.area_name,
        "lat": h.center_latitude,
        "lon": h.center_longitude,
        "radius_meters": h.radius_meters,
        "complaint_count": h.complaint_count,
        "risk_score": h.risk_score,
        "avg_severity": h.avg_severity,
        "waste_categories": h.waste_categories,
        "recurrence_frequency": h.recurrence_frequency,
        "last_reported": h.last_reported_at.isoformat() if h.last_reported_at else None,
    } for h in hotspots]


@router.get("/hotspots")
def get_hotspots(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    """Return hotspot cluster data for map visualization."""
    return _hotspot_list(db.query(Hotspot).filter(Hotspot.is_active.is_(True))
                         .order_by(desc(Hotspot.risk_score)).all())


@router.post("/hotspots/refresh")
def refresh_hotspots(db: Session = Depends(get_db), current_user=Depends(require_role("admin"))):
    """Run DBSCAN again on the last 45 days of complaints."""
    hotspots = run_hotspot_detection(db)
    db.commit()
    return _hotspot_list(sorted(hotspots, key=lambda h: -(h.risk_score or 0)))


@router.get("/heatmap")
def get_heatmap(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """Return complaint density data for Leaflet heatmap."""
    complaints = db.query(
        Complaint.latitude, Complaint.longitude, Complaint.severity
    ).filter(
        Complaint.latitude.isnot(None),
        Complaint.status.notin_([ComplaintStatus.rejected])
    ).limit(1000).all()

    sev_weight = {"low": 0.3, "medium": 0.6, "high": 0.85, "critical": 1.0}
    return [{
        "lat": lat,
        "lng": lon,
        "intensity": sev_weight.get(sev.value if hasattr(sev, 'value') else str(sev), 0.5)
    } for lat, lon, sev in complaints if lat and lon]
