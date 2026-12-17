import uuid
from collections import Counter
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from ai_engine.duplicate_detection.detector import haversine_meters
from app.models.models import AnomalyAlert, Complaint, Hotspot, utcnow
from app.services.areas import area_for

EPS_METERS, MIN_SAMPLES, WINDOW_DAYS = 300.0, 3, 45


def run_hotspot_detection(db: Session):
    """Re-cluster the last 45 days of complaints (DBSCAN) and bring the stored hotspots up to date."""
    from ai_engine.hotspot_detection.detector import detect_hotspots

    rows = db.query(Complaint).filter(Complaint.status != "rejected",
                                      Complaint.created_at >= utcnow() - timedelta(days=WINDOW_DAYS)).all()
    by_id = {str(c.id): c for c in rows}
    clusters = detect_hotspots([{
        "id": str(c.id), "latitude": c.latitude, "longitude": c.longitude, "created_at": c.created_at,
        "severity": c.severity or "medium", "waste_category": c.waste_category,
        "area_name": area_for(c.latitude, c.longitude, c.address),
    } for c in rows], eps_meters=EPS_METERS, min_samples=MIN_SAMPLES, time_window_days=WINDOW_DAYS)

    old = db.query(Hotspot).all()
    numbers = [int(h.hotspot_code.rsplit("-", 1)[1]) for h in old if h.hotspot_code.rsplit("-", 1)[-1].isdigit()]
    next_no = max(numbers, default=0) + 1
    unused, result = list(old), []
    for cl in clusters:
        members = [by_id[i] for i in cl["complaint_ids"]]
        lat, lon = cl["center_latitude"], cl["center_longitude"]
        near = [h for h in unused if h.center_latitude is not None
                and haversine_meters(lat, lon, h.center_latitude, h.center_longitude) < EPS_METERS]
        if near:
            h = min(near, key=lambda x: haversine_meters(lat, lon, x.center_latitude, x.center_longitude))
            unused.remove(h)
        else:
            h = Hotspot(id=str(uuid.uuid4()), hotspot_code=f"HS-{next_no:03d}", detected_at=utcnow())
            next_no += 1
            db.add(h)
        h.area_name = Counter(area_for(c.latitude, c.longitude, c.address) for c in members).most_common(1)[0][0]
        h.center_latitude, h.center_longitude = lat, lon
        h.radius_meters = round(max(60.0, max(haversine_meters(lat, lon, c.latitude, c.longitude) for c in members)), 1)
        h.complaint_count, h.recurrence_frequency = cl["complaint_count"], cl["recurrence_frequency"]
        h.avg_severity, h.risk_score, h.waste_categories = cl["avg_severity"], cl["risk_score"], cl["waste_categories"]
        h.last_reported_at, h.is_active = max(c.created_at for c in members), True
        result.append(h)
    for h in unused:  # no longer a cluster
        h.is_active = False
    db.flush()
    return result


def run_anomaly_scan(db: Session):
    """Compare each ward's last 2 days with its 14-day average and store any new surge alert."""
    from ai_engine.anomaly_detection.detector import detect_area_anomalies

    rows = db.query(Complaint).filter(Complaint.created_at >= utcnow() - timedelta(days=17)).all()
    found = detect_area_anomalies([{"area_name": area_for(c.latitude, c.longitude, c.address),
                                    "created_at": c.created_at} for c in rows])
    since = datetime.combine(utcnow().date(), datetime.min.time())
    created = []
    for a in found:
        today = db.query(AnomalyAlert).filter(AnomalyAlert.area_name == a["area_name"],
                                              AnomalyAlert.created_at >= since).first()
        if today:  # one alert per ward per day; refresh its numbers if nobody has handled it yet
            if not today.is_acknowledged:
                today.current_count, today.anomaly_score = a["current_count"], a["anomaly_score"]
                today.historical_avg, today.alert_message = a["historical_avg"], a["alert_message"]
            continue
        alert = AnomalyAlert(id=str(uuid.uuid4()), created_at=utcnow(), is_acknowledged=False,
                             **{k: a[k] for k in ("area_name", "alert_type", "historical_avg", "current_count",
                                                  "anomaly_score", "alert_message", "recommended_action")})
        db.add(alert)
        created.append(alert)
    db.flush()
    return created
