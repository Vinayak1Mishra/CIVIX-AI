import uuid
from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from typing import List

from app.database.connection import get_db
from app.models.models import User, Route, RouteStop, utcnow
from app.authentication.auth import require_role
from app.routes.admin import assign_worker
from app.services.complaint_service import find_complaint
from app.services.notification_service import create_notification
from app.services.worker_metrics_service import last_known_location
from optimization.route_optimizer import optimize_route as do_optimize

router = APIRouter()
MAX_STOPS = 25


@router.post("/optimize")
def optimize_route(
    worker_id: str = Body(..., embed=True),
    complaint_ids: List[str] = Body(..., embed=True),
    assign: bool = Body(False, embed=True),
    db: Session = Depends(get_db),
    current_user=Depends(require_role("admin"))
):
    worker = db.query(User).filter(User.id == worker_id, User.role == "worker", User.is_active.is_(True)).first()
    if not worker:
        raise HTTPException(404, "Worker not found")

    rows, seen = [], set()
    for cid in complaint_ids[:MAX_STOPS + 1]:
        c = find_complaint(db, cid)
        if c.id not in seen:
            seen.add(c.id)
            rows.append(c)
    if not rows:
        raise HTTPException(400, "Choose at least one complaint.")
    if len(rows) > MAX_STOPS:
        raise HTTPException(400, f"Choose at most {MAX_STOPS} stops for one route.")
    closed = [c.complaint_id for c in rows if c.status in ("resolved", "rejected", "verification_pending")]
    if closed:
        raise HTTPException(409, f"These complaints no longer need cleaning: {', '.join(closed)}.")

    start = last_known_location(db, worker.id)
    result = do_optimize({"lat": start["lat"], "lon": start["lon"]} if start else None, [{
        "id": str(c.id), "complaint_id": c.complaint_id, "lat": c.latitude, "lon": c.longitude,
        "priority": c.severity or "medium", "address": c.address} for c in rows])
    if start:
        result["start_from"] = start["complaint_id"]

    route = Route(
        id=str(uuid.uuid4()), worker_id=worker_id, created_by=str(current_user.id), created_at=utcnow(),
        total_distance_km=result["total_distance_km"], estimated_minutes=result["estimated_minutes"],
        num_stops=result["num_stops"], efficiency_score=result["efficiency_score"],
        status="planned", route_data=result,
    )
    db.add(route)
    db.flush()
    by_code = {c.complaint_id: c for c in rows}
    for stop in result["route"]:
        db.add(RouteStop(id=str(uuid.uuid4()), route_id=route.id, complaint_id=by_code[stop["complaint_id"]].id,
                         stop_order=stop["stop_order"], latitude=stop["lat"], longitude=stop["lon"],
                         status="pending"))

    assigned = []
    if assign:
        for c in rows:
            mine = c.assignment and c.assignment.worker_id == worker.id
            if c.status == "in_progress" or (mine and c.status == "assigned"):
                continue  # already being cleaned, or already this worker's
            assign_worker(complaint_id=c.id, worker_id=worker.id, notes="Part of a planned route", db=db,
                          current_user=current_user)
            assigned.append(c.complaint_id)
    create_notification(db, worker.id, "New Route Planned",
                        f"A route with {result['num_stops']} stops ({result['total_distance_km']} km) is ready for you.",
                        "route_planned")
    db.commit()
    return {
        "route_id": str(route.id),
        "assigned": assigned,
        **result
    }


@router.get("/{route_id}")
def get_route(
    route_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(require_role("admin"))
):
    route = db.query(Route).filter(Route.id == route_id).first()
    if not route:
        raise HTTPException(404, "Route not found")
    stops = db.query(RouteStop).filter(RouteStop.route_id == route_id).order_by(RouteStop.stop_order).all()
    return {
        "id": str(route.id),
        "worker_id": str(route.worker_id),
        "total_distance_km": route.total_distance_km,
        "estimated_minutes": route.estimated_minutes,
        "num_stops": route.num_stops,
        "efficiency_score": route.efficiency_score,
        "status": route.status,
        "created_at": route.created_at.isoformat() if route.created_at else None,
        "stops": [{
            "stop_order": s.stop_order,
            "complaint_id": str(s.complaint_id) if s.complaint_id else None,
            "lat": s.latitude,
            "lon": s.longitude,
            "status": s.status,
        } for s in stops]
    }
