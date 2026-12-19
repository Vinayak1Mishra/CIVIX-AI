"""
Public demo: a guided walk-through and a mock test that visitors can run without an account.

Both use the same AI engine and business rules as the real portals. Nothing is written to the real
database: steps that need one run in a temporary database in memory that is thrown away afterwards.
"""
import io
import threading
import time
from collections import defaultdict, deque
from contextlib import contextmanager
from datetime import timedelta
from functools import lru_cache

from fastapi import APIRouter, Body, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.authentication.auth import create_access_token, get_current_user, require_role
from app.config import PROJECT_ROOT
from app.database.connection import Base
from app.models.models import Assignment, Complaint, SLARecord, User, Verification, utcnow
from app.routes.admin import approve_resolution, assign_worker, review_complaint, send_back
from app.routes.worker import start_task
from app.services.areas import WARDS
from app.services.complaint_service import record_status_change
from app.services.hotspot_service import run_anomaly_scan, run_hotspot_detection
from app.services.sla_service import check_overdue, create_sla_record
from app.services.storage_service import read_photo
from app.services.worker_metrics_service import compute_worker_stats

router = APIRouter()
PHOTOS = PROJECT_ROOT / "datasets" / "sample_evidence"

SCENES = {
    "can": {"title": "Cans thrown in the bushes", "category": "metal", "address": "80 Feet Road, Koramangala, Bengaluru",
            "latitude": 12.9362, "longitude": 77.6252},
    "bottle": {"title": "Plastic bottle left on the footpath", "category": "plastic",
               "address": "4th Block Market, Jayanagar, Bengaluru", "latitude": 12.9293, "longitude": 77.5829},
}
# Example workers. Their scores are calculated by the real scoring code.
WORKERS = [
    {"id": "ravi", "full_name": "Ravi (example)", "latitude": 12.9391, "longitude": 77.6260, "active_tasks": 1, "verification_success_rate": 0.92},
    {"id": "meena", "full_name": "Meena (example)", "latitude": 12.9230, "longitude": 77.5870, "active_tasks": 2, "verification_success_rate": 0.88},
    {"id": "arjun", "full_name": "Arjun (example)", "latitude": 12.9701, "longitude": 77.7491, "active_tasks": 0, "verification_success_rate": 0.81},
]

# ───────── protection: these calls are public and use a lot of processing power ─────────
MAX_CALLS, WINDOW_SECONDS = 80, 300
_calls = defaultdict(deque)
_one_at_a_time = threading.Lock()


def _limit(request: Request):
    key = request.client.host if request.client else ""
    q, now = _calls[key], time.monotonic()
    while q and q[0] < now - WINDOW_SECONDS:
        q.popleft()
    if len(q) >= MAX_CALLS:
        raise HTTPException(429, "Too many demo runs. Please wait a few minutes and try again.")
    q.append(now)
    if len(_calls) > 5000:
        _calls.clear()


def _bytes(name: str) -> bytes:
    return (PHOTOS / f"{name}.jpg").read_bytes()


def _scene(key: str) -> dict:
    if key not in SCENES:
        raise HTTPException(404, "Unknown demo photo")
    return SCENES[key]


def _photo_url(name: str) -> str:
    return f"/api/demo/photo/{name}"


# ───────── guided demo ─────────

@lru_cache(maxsize=8)
def _detect(name: str) -> dict:
    from ai_engine.garbage_detection.inference import detect_garbage
    with _one_at_a_time:
        return detect_garbage(_bytes(name))


@lru_cache(maxsize=8)
def _compare(before: str, after: str) -> dict:
    from ai_engine.cleanup_verification.verifier import verify_cleanup_evidence
    with _one_at_a_time:
        r = verify_cleanup_evidence(_bytes(before), _bytes(after))
    return {k: r[k] for k in ("verification_status", "improvement_score", "before_coverage", "after_coverage",
                              "ai_recommendation")}


@router.get("/photo/{name}")
def demo_photo(name: str):
    if name not in {f"{k}_{w}" for k in SCENES for w in ("before", "after")}:
        raise HTTPException(404, "Unknown demo photo")
    return FileResponse(PHOTOS / f"{name}.jpg", headers={"Cache-Control": "public, max-age=86400"})


@router.get("/scenes")
def demo_scenes():
    return [{"id": k, **v, "before": _photo_url(f"{k}_before"), "after": _photo_url(f"{k}_after")}
            for k, v in SCENES.items()]


@router.post("/detect")
def demo_detect(request: Request, scene: str = Body(..., embed=True)):
    """Step 1: the AI checks the citizen's photo."""
    _scene(scene)
    _limit(request)
    return _detect(f"{scene}_before")


@router.post("/workers")
def demo_workers(request: Request, scene: str = Body(..., embed=True), severity: str = Body("medium", embed=True)):
    """Step 2: workers are ranked for this place."""
    from optimization.worker_assignment import rank_workers_for_complaint
    s = _scene(scene)
    _limit(request)
    return rank_workers_for_complaint(WORKERS, s["latitude"], s["longitude"], severity)


@router.post("/verify")
def demo_verify(request: Request, scene: str = Body(..., embed=True), cleaned: bool = Body(..., embed=True)):
    """Step 3: the AI compares the photos before and after cleaning."""
    _scene(scene)
    _limit(request)
    return _compare(f"{scene}_before", f"{scene}_after" if cleaned else f"{scene}_before")


# ───────── mock test ─────────

@contextmanager
def _temporary_database():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    db = sessionmaker(bind=engine, autoflush=False)()
    try:
        yield db
    finally:
        db.close()
        engine.dispose()


def _people(db):
    users = {r: User(id=f"demo-{r}", email=f"{r}@example.com", hashed_password="-", full_name=f"Test {r}", role=r,
                     is_active=True) for r in ("citizen", "admin", "worker")}
    db.add_all(users.values())
    db.flush()
    return users


def _complaint(db, citizen, n=1, lat=12.9362, lon=77.6252, age=timedelta(0), severity="high") -> Complaint:
    c = Complaint(id=f"demo-c{n}", complaint_id=f"CVX-TEST-{n:05d}", citizen_id=citizen.id, title="Mock complaint",
                  description="Mock complaint for the live test", waste_category="plastic", status="registered",
                  severity=severity, latitude=lat, longitude=lon, address="Koramangala, Bengaluru",
                  created_at=utcnow() - age, updated_at=utcnow() - age)
    db.add(c)
    db.flush()
    return c


def _refused(call, code: int) -> bool:
    try:
        call()
    except HTTPException as e:
        return e.status_code == code
    return False


def _t_detect():
    from ai_engine.garbage_detection.inference import detect_garbage
    r = detect_garbage(_bytes("can_before"))
    return r["garbage_detected"] and "metal" in r["waste_classes"], \
        f"Found {', '.join(r['waste_classes']) or 'nothing'} with {r['confidence_score']:.0%} confidence"


def _t_clean():
    from ai_engine.garbage_detection.inference import detect_garbage
    n = detect_garbage(_bytes("can_after"))["detection_count"]
    return n == 0, f"{n} garbage objects found in the clean photo"


def _t_fake_photo():
    ok = _refused(lambda: read_photo(UploadFile(io.BytesIO(b"this is only text"), filename="photo.jpg")), 400)
    return ok, "A text file renamed to photo.jpg was refused" if ok else "The fake photo was accepted"


def _t_duplicate():
    from ai_engine.duplicate_detection.detector import extract_image_embedding, find_duplicates
    now = utcnow()
    same, other = extract_image_embedding(_bytes("can_before")), extract_image_embedding(_bytes("bottle_before"))
    near = {"latitude": 12.9363, "longitude": 77.6253, "created_at": now - timedelta(hours=2)}
    found = {m["matched_complaint_id"]: m for m in find_duplicates(same, 12.9362, 77.6252, now, [
        {"id": "same", "embedding": same, **near}, {"id": "other", "embedding": other, **near}])}
    score = lambda k: found[k]["similarity_score"] if k in found else 0.0
    return score("same") > 0.9 and score("other") < 0.5, \
        f"Same photo {score('same'):.0%} alike, different photo {score('other'):.0%} alike"


def _t_access():
    with _temporary_database() as db:
        users = _people(db)
        db.commit()

        def user_for(role):
            token = create_access_token({"sub": users[role].id, "role": role})
            return get_current_user(HTTPAuthorizationCredentials(scheme="Bearer", credentials=token), db)

        admin_only = require_role("admin")
        blocked = all(_refused(lambda r=r: admin_only(user_for(r)), 403) for r in ("citizen", "worker"))
        allowed = admin_only(user_for("admin")).role == "admin"
        fake = _refused(lambda: get_current_user(HTTPAuthorizationCredentials(scheme="Bearer", credentials="fake"), db), 401)
        ok = blocked and allowed and fake
        return ok, "Citizen and worker blocked from admin pages, fake login refused" if ok else "Access rules failed"


def _t_workers():
    from optimization.worker_assignment import rank_workers_for_complaint
    ranked = rank_workers_for_complaint(WORKERS, 12.9362, 77.6252, "high")
    best = ranked[0]
    return best["worker_id"] == "ravi", f"Chose {best['full_name']}, {best['distance_km']} km away with {best['active_tasks']} open task"


def _t_lifecycle():
    with _temporary_database() as db:
        u = _people(db)
        c = _complaint(db, u["citizen"])
        create_sla_record(db, c.id, c.severity)
        db.commit()
        early = _refused(lambda: approve_resolution(complaint_id=c.id, notes="", db=db, current_user=u["admin"]), 409)
        db.rollback()

        def submit_photo():
            a = db.query(Assignment).filter(Assignment.complaint_id == c.id).first()
            record_status_change(db, c, "verification_pending", u["worker"].id, "Photo submitted")
            a.status, a.completed_at = "completed", utcnow()
            db.add(Verification(complaint_id=c.id, verification_status="passed", verified_at=utcnow()))
            db.commit()

        review_complaint(complaint_id=c.id, action="approve", notes="", db=db, current_user=u["admin"])
        assign_worker(complaint_id=c.id, worker_id=u["worker"].id, notes="", db=db, current_user=u["admin"])
        start_task(complaint_id=c.id, db=db, current_user=u["worker"])
        submit_photo()
        send_back(complaint_id=c.id, notes="Please clean again", db=db, current_user=u["admin"])
        submit_photo()
        approve_resolution(complaint_id=c.id, notes="", db=db, current_user=u["admin"])
        db.refresh(c)
        stats = compute_worker_stats(db, u["worker"].id)
        ok = early and c.status == "resolved" and len(c.history) == 7 and stats["verification_success_rate"] == 0.5
        return ok, f"{len(c.history)} steps completed and the complaint ended as {c.status}. Approving it before cleaning was " \
                   f"{'refused' if early else 'wrongly allowed'}"


def _t_verify(cleaned: bool):
    from ai_engine.cleanup_verification.verifier import verify_cleanup_evidence
    r = verify_cleanup_evidence(_bytes("can_before"), _bytes("can_after" if cleaned else "can_before"))
    want = "passed" if cleaned else "failed"
    return r["verification_status"] == want, f"AI result: {r['verification_status']}, {r['improvement_score']:.0f}% less garbage"


def _t_deadline():
    with _temporary_database() as db:
        u = _people(db)
        late = _complaint(db, u["citizen"], 1, age=timedelta(hours=13))
        new = _complaint(db, u["citizen"], 2)
        for c in (late, new):
            sla = create_sla_record(db, c.id, "high")
            sla.assigned_at, sla.deadline_at = c.created_at, c.created_at + timedelta(hours=12)
        db.commit()
        found = check_overdue(db)
        flagged = [s.complaint_id for s in db.query(SLARecord).filter(SLARecord.is_overdue.is_(True))]
        return found == 1 and flagged == [late.id], f"{found} of 2 complaints marked as late (12-hour target)"


def _spread(db, citizen):
    """Five complaints at one spot, far from two single ones."""
    for i in range(5):
        _complaint(db, citizen, i, 12.9362 + i * 0.0002, 77.6252, timedelta(hours=1 + i))
    _complaint(db, citizen, 10, 13.0356, 77.5966, timedelta(days=4))
    _complaint(db, citizen, 11, 12.8462, 77.6609, timedelta(days=6))


def _t_hotspot():
    with _temporary_database() as db:
        _spread(db, _people(db)["citizen"])
        spots = run_hotspot_detection(db)
        ok = len(spots) == 1 and spots[0].complaint_count == 5
        return ok, f"{len(spots)} hotspot found" + (f" in {spots[0].area_name} with {spots[0].complaint_count} complaints" if spots else "")


def _t_surge():
    with _temporary_database() as db:
        citizen = _people(db)["citizen"]
        for i in range(12):
            _complaint(db, citizen, i, age=timedelta(minutes=5 * i))
        for d in range(4, 16, 4):
            _complaint(db, citizen, 100 + d, age=timedelta(days=d))
        alerts = run_anomaly_scan(db)
        return len(alerts) == 1, f"{len(alerts)} alert raised" + (f" for {alerts[0].area_name}" if alerts else "")


def _t_route():
    from optimization.route_optimizer import optimize_route
    stops = [{"complaint_id": n, "lat": p[0], "lon": p[1]} for n, p in list(WARDS.items())[:6]]
    r = optimize_route(None, stops, 1)
    return r["num_stops"] == 6 and r["total_distance_km"] <= r["unoptimized_distance_km"], \
        f"6 stops in {r['total_distance_km']} km instead of {r['unoptimized_distance_km']} km"


def _t_forecast():
    from ai_engine.forecasting.predict import load_model, predict_next_days
    rows = predict_next_days(days=7)
    _, meta = load_model()
    ok = len(rows) == 7 * len(meta["areas"]) and all(
        x["confidence_interval_low"] <= x["predicted_complaints"] <= x["confidence_interval_high"] for x in rows)
    return ok, f"{len(rows)} daily values for {len(meta['areas'])} wards (simulated history)"


def _t_chatbot():
    from chatbot.assistant import classify_intent
    cases = {"track my complaint": "track_complaint", "How do I report garbage?": "submit_complaint",
             "The garbage is still not cleaned": "reopen_complaint", "What does verification pending mean?": "explain_status",
             "what is this": "general"}
    right = sum(classify_intent(q) == a for q, a in cases.items())
    return right == len(cases), f"{right} of {len(cases)} questions understood correctly"


TESTS = {
    "detect": ("Citizen", "AI finds garbage in a photo", _t_detect),
    "clean": ("Citizen", "AI finds nothing in a clean photo", _t_clean),
    "fake_photo": ("Citizen", "Fake photo is refused", _t_fake_photo),
    "duplicate": ("Citizen", "Duplicate report is recognised", _t_duplicate),
    "chatbot": ("Citizen", "Assistant understands questions", _t_chatbot),
    "access": ("Admin", "Only admins can open admin pages", _t_access),
    "workers": ("Admin", "Best worker is suggested", _t_workers),
    "lifecycle": ("Admin", "Complaint goes from report to resolved", _t_lifecycle),
    "deadline": ("Admin", "Late complaint is flagged", _t_deadline),
    "hotspot": ("Admin", "Repeated dumping place is found", _t_hotspot),
    "surge": ("Admin", "Sudden rise in complaints raises an alert", _t_surge),
    "forecast": ("Admin", "Next 7 days are forecast", _t_forecast),
    "not_cleaned": ("Worker", "Uncleaned place is caught", lambda: _t_verify(False)),
    "cleaned": ("Worker", "Good cleaning passes", lambda: _t_verify(True)),
    "route": ("Worker", "Shortest route is planned", _t_route),
}


@router.get("/tests")
def list_tests():
    return [{"id": k, "group": g, "title": t} for k, (g, t, _) in TESTS.items()]


@router.post("/tests/{test_id}")
def run_test(test_id: str, request: Request):
    """Run one check now, on this server, with mock data."""
    if test_id not in TESTS:
        raise HTTPException(404, "Unknown test")
    _limit(request)
    with _one_at_a_time:
        start = time.perf_counter()
        try:
            passed, detail = TESTS[test_id][2]()
        except Exception as e:
            passed, detail = False, f"Stopped with an error ({type(e).__name__})"
        return {"id": test_id, "passed": bool(passed), "detail": detail,
                "milliseconds": round((time.perf_counter() - start) * 1000)}
