"""
Sample data for trying out CIVIX AI. Every record is fictional.

Numbers shown in the app (hotspots, alerts, deadlines, worker performance, AI results) are not
invented here: the same code that handles real complaints calculates them from these records.
"""
import logging
import random
import uuid
from datetime import timedelta

from app.authentication.auth import get_password_hash
from app.config import PROJECT_ROOT
from app.database.connection import SessionLocal
from app.models.models import (
    AIAnalysis, Assignment, Complaint, ComplaintHistory, ComplaintImage, Feedback, Notification, SLARecord,
    User, Verification, utcnow
)
from app.services.sla_service import SLA_HOURS
from app.services.storage_service import store_photo

logger = logging.getLogger(__name__)
PHOTOS = PROJECT_ROOT / "datasets" / "sample_evidence"

# Places where dumping keeps coming back, so DBSCAN has real clusters to find
SPOTS = [
    ("Koramangala", "80 Feet Road, Koramangala", 12.9362, 77.6252),
    ("Koramangala", "Sony World Junction, Koramangala", 12.9391, 77.6260),
    ("Whitefield", "Whitefield Main Road, Whitefield", 12.9701, 77.7491),
    ("Jayanagar", "4th Block Market, Jayanagar", 12.9293, 77.5829),
    ("Marathahalli", "Marathahalli Bridge, Marathahalli", 12.9587, 77.6975),
    ("Marathahalli", "Varthur Road, Marathahalli", 12.9563, 77.7010),
    ("Electronic City", "Phase 1 Service Road, Electronic City", 12.8462, 77.6609),
    ("Hebbal", "Hebbal Flyover, Hebbal", 13.0356, 77.5966),
    ("Bannerghatta Road", "Arekere Gate, Bannerghatta Road", 12.8930, 77.5981),
    ("Rajajinagar", "Dr Rajkumar Road, Rajajinagar", 12.9965, 77.5528),
]
REPORTS = {
    "plastic": ["Plastic bags and bottles dumped on the footpath", "Packaging waste blocking the drain"],
    "organic": ["Food waste left beside the road", "Vegetable market waste not collected"],
    "paper": ["Cardboard boxes piled outside shops", "Loose paper scattered near the bus stop"],
    "metal": ["Cans and scrap metal thrown in the bushes", "Rusted metal pieces on the footpath"],
    "construction": ["Construction debris dumped at night", "Broken tiles and bricks on the roadside"],
    "mixed": ["Mixed garbage heap near the junction", "Overflowing bin with garbage all around"],
}
DETAILS = ["It has been here for two days and it smells.", "People have to walk on the road to avoid it.",
           "Stray dogs are spreading it around.", "It comes back every week at the same spot.",
           "Please clear it before the rain starts."]
WEIGHTS = {"plastic": 30, "organic": 25, "paper": 14, "mixed": 15, "construction": 10, "metal": 6}


def seed_if_empty() -> bool:
    from app.startup import lock_for_setup
    with SessionLocal() as db:
        lock_for_setup(db)
        if db.query(User.id).first():
            return False
        try:
            _seed(db)
            db.commit()
        except Exception:
            db.rollback()
            logger.exception("Sample data could not be created")
            return False
    logger.info("Sample data created.")
    return True


def _seed(db):
    rng = random.Random(42)
    now = utcnow()

    def person(email, password, name, role):
        u = User(id=str(uuid.uuid4()), email=email, full_name=name, role=role, is_active=True,
                 hashed_password=get_password_hash(password), created_at=now - timedelta(days=90))
        db.add(u)
        return u

    admin = person("admin@civix.demo", "Admin@123", "CIVIX Admin", "admin")
    citizens = [person(f"citizen{i}@civix.demo", "Citizen@123", f"Demo Citizen {i}", "citizen") for i in (1, 2, 3)]
    workers = [person(f"worker{i}@civix.demo", "Worker@123", f"Demo Worker {i}", "worker") for i in (1, 2, 3, 4)]
    db.flush()

    photo_cache = {}

    def photo(name):
        """(stored path, JPEG bytes) of a sample photo."""
        if name not in photo_cache:
            data = (PHOTOS / f"{name}.jpg").read_bytes()
            photo_cache[name] = (store_photo(data, "original" if name.endswith("before") else "after"), data)
        return photo_cache[name]

    ai_cache = {}

    def detect(name):
        from ai_engine.garbage_detection.inference import detect_garbage
        if name not in ai_cache:
            ai_cache[name] = detect_garbage(photo(name)[1])
        return ai_cache[name]

    # (age in hours, spot, category, severity, status, citizen, worker, photo)
    plan = []
    for _ in range(78):
        age = rng.uniform(80, 58 * 24)
        status = rng.choices(["resolved", "rejected"], [90, 10])[0]
        plan.append((age, rng.choice(SPOTS), None, None, status, None, None, None))
    for age, status in ((70, "verification_pending"), (46, "in_progress"), (30, "assigned"), (27, "reopened"),
                        (22, "in_progress"), (15, "pending_review"), (9, "assigned"), (6, "registered")):
        plan.append((age, rng.choice(SPOTS[:4] + SPOTS[6:]), None, None, status, None, None, None))
    # A sudden surge in one ward during the last two days
    for i in range(9):
        plan.append((rng.uniform(1, 22), SPOTS[4 + i % 2], None, None,
                     rng.choice(["registered", "registered", "assigned", "pending_review"]), None, None, None))
    # Walk-through records with real photos, owned by the first demo citizen and worker
    plan += [
        (52, SPOTS[0], "metal", "low", "resolved", 0, 0, "can"),
        (20, SPOTS[1], "plastic", "low", "verification_pending", 0, 0, "bottle"),
        (7, SPOTS[3], "paper", "high", "registered", 0, None, "cardboard"),
        (4, SPOTS[0], "plastic", "medium", "assigned", 0, 0, "bottle"),
        (2.5, SPOTS[0], "mixed", "medium", "in_progress", 0, 0, "glass_bottle"),
    ]
    plan.sort(key=lambda p: -p[0])

    numbers = {}
    for age, spot, cat, sev, status, citizen, worker, pic in plan:
        created = now - timedelta(hours=age)
        numbers[created.year] = numbers.get(created.year, 0) + 1
        cat = cat or rng.choices(list(WEIGHTS), WEIGHTS.values())[0]
        ai = detect(f"{pic}_before") if pic else None
        if ai and ai["severity_estimate"] in SLA_HOURS:
            sev = ai["severity_estimate"]
        sev = sev or rng.choices(["low", "medium", "high", "critical"], [25, 42, 25, 8])[0]
        owner = citizens[citizen] if citizen is not None else rng.choice(citizens)
        squad = workers[worker] if worker is not None else rng.choice(workers)
        c = Complaint(
            id=str(uuid.uuid4()), complaint_id=f"CVX-{created.year}-{numbers[created.year]:05d}",
            citizen_id=owner.id, title=rng.choice(REPORTS[cat]), waste_category=cat, status=status, severity=sev,
            description=f"{rng.choice(DETAILS)} (Sample record)",
            latitude=round(spot[2] + rng.gauss(0, 0.0006), 6), longitude=round(spot[3] + rng.gauss(0, 0.0006), 6),
            address=f"{spot[1]}, Bengaluru", created_at=created, updated_at=created,
        )
        db.add(c)

        target = SLA_HOURS[sev]
        clock, last, steps = created, "registered", []

        def step(new, hours, who, note):
            nonlocal clock, last
            clock = min(clock + timedelta(hours=hours), now - timedelta(minutes=5))
            steps.append((last, new, clock, who, note))
            last = new

        done = min(target * rng.lognormvariate(-0.55, 0.45), max(age - 1, 0.5))
        flow = {"registered": 0, "pending_review": 1, "assigned": 2, "in_progress": 3,
                "verification_pending": 4, "resolved": 5, "reopened": 6}
        stage = flow.get(status, 0)
        assignment = None
        if status == "rejected":
            step("rejected", min(rng.uniform(1, 10), age / 2), admin, "The photo does not show garbage")
        if stage >= 1:
            step("pending_review", done * 0.12, admin, "Approved for cleaning")
        if stage >= 2:
            step("assigned", done * 0.13, admin, f"Assigned to {squad.full_name}")
            assignment = Assignment(id=str(uuid.uuid4()), complaint_id=c.id, worker_id=squad.id, assigned_by=admin.id,
                                    status="assigned", assigned_at=clock)
            db.add(assignment)
        if stage >= 3:
            step("in_progress", done * 0.25, squad, "Cleaning started")
            assignment.status, assignment.started_at = "in_progress", clock
        if stage >= 4:
            step("verification_pending", done * 0.3, squad, "Cleaning photo submitted")
            if stage >= 5 and not pic and rng.random() < 0.14:
                step("in_progress", done * 0.05, admin, "Some garbage is still there, please clean again")
                step("verification_pending", done * 0.3, squad, "Cleaned again, new photo submitted")
            assignment.status, assignment.completed_at = "completed", clock
        if stage >= 5:
            step("resolved", done * 0.2, admin, "Cleanup approved")
        resolved_at = clock if status in ("resolved", "rejected") else None
        if status == "reopened":
            step("reopened", max(0.5, (now - clock).total_seconds() / 3600 - 3), owner, "Garbage is back at the same place")
        for old, new, at, who, note in steps:
            db.add(ComplaintHistory(id=str(uuid.uuid4()), complaint_id=c.id, changed_by=who.id, old_status=old,
                                    new_status=new, notes=note, changed_at=at))
        c.updated_at = clock

        start = clock if status == "reopened" else created
        deadline = start + timedelta(hours=target)
        late = (resolved_at or now) > deadline
        db.add(SLARecord(id=str(uuid.uuid4()), complaint_id=c.id, priority=sev, deadline_hours=target,
                         assigned_at=start, deadline_at=deadline, resolved_at=resolved_at, is_overdue=late,
                         escalated_at=deadline if late and not resolved_at else None))

        before = after = None
        if pic:
            before = ComplaintImage(id=str(uuid.uuid4()), complaint_id=c.id, image_type="original", uploaded_by=owner.id,
                                    file_path=photo(f"{pic}_before")[0], file_name=f"{pic}_before.jpg", created_at=created)
            db.add(before)
            db.add(AIAnalysis(id=str(uuid.uuid4()), complaint_id=c.id, created_at=created, **{k: ai[k] for k in (
                "model_mode", "garbage_detected", "waste_classes", "confidence_score", "severity_estimate",
                "bounding_boxes", "coverage_percentage", "validation_status", "ai_message")}))
            if stage >= 4:
                after = ComplaintImage(id=str(uuid.uuid4()), complaint_id=c.id, image_type="after_cleaning",
                                       uploaded_by=squad.id, file_path=photo(f"{pic}_after")[0],
                                       file_name=f"{pic}_after.jpg", created_at=assignment.completed_at)
                db.add(after)
        db.flush()
        if stage >= 4:
            v = Verification(id=str(uuid.uuid4()), complaint_id=c.id, verification_status="manual_review",
                             verified_at=assignment.completed_at,
                             ai_recommendation="Sample record without photos, so there was nothing for the AI to compare.")
            if after:
                from ai_engine.cleanup_verification.verifier import verify_cleanup_evidence
                r = verify_cleanup_evidence(photo(f"{pic}_before")[1], photo(f"{pic}_after")[1])
                v.before_image_id, v.after_image_id = before.id, after.id
                v.before_garbage_area, v.after_garbage_area = r["before_coverage"], r["after_coverage"]
                v.improvement_score, v.verification_status = r["improvement_score"], r["verification_status"]
                v.ai_recommendation = r["ai_recommendation"]
            if stage >= 5:
                v.admin_decision, v.admin_approved_at = "approved", resolved_at or clock
            db.add(v)
        if status == "resolved" and not pic and rng.random() < 0.55:
            rating = rng.choices([5, 4, 3, 2], [45, 35, 14, 6])[0]
            db.add(Feedback(id=str(uuid.uuid4()), complaint_id=c.id, citizen_id=owner.id, rating=rating,
                            message="The area is clean now, thank you." if rating >= 4 else "Only partly cleaned.",
                            cleanliness_confirmed=rating >= 4, created_at=clock + timedelta(hours=rng.uniform(1, 20))))
        if age < 72:
            db.add(Notification(id=str(uuid.uuid4()), user_id=owner.id, title="Complaint Update",
                                message=f"Your complaint {c.complaint_id} is now {status.replace('_', ' ')}.",
                                notification_type="status_update", complaint_id=c.id, is_read=age > 24, created_at=clock))
            if status in ("registered", "verification_pending", "reopened"):
                text = {"registered": "is waiting for review", "verification_pending": "has a cleaning photo to check",
                        "reopened": "was reopened by the citizen"}[status]
                db.add(Notification(id=str(uuid.uuid4()), user_id=admin.id, title="Action Needed",
                                    message=f"{c.complaint_id} {text}.", notification_type="action_needed",
                                    complaint_id=c.id, is_read=age > 24, created_at=clock))
            if status == "assigned":
                db.add(Notification(id=str(uuid.uuid4()), user_id=squad.id, title="New Task Assigned",
                                    message=f"You have been assigned {c.complaint_id}. Location: {c.address}.",
                                    notification_type="task_assigned", complaint_id=c.id, is_read=False, created_at=clock))
    db.flush()

    from app.services.hotspot_service import run_anomaly_scan, run_hotspot_detection
    from app.services.worker_metrics_service import update_worker_metrics
    run_hotspot_detection(db)
    run_anomaly_scan(db)
    for w in workers:
        update_worker_metrics(db, w.id)
