"""
Seed CIVIX AI database with demo data.
Run: python scripts/seed_database.py
"""
import sys
import os
import uuid
import random
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))
os.chdir(str(Path(__file__).parent.parent / "backend"))
from dotenv import load_dotenv
load_dotenv(Path(__file__).parent.parent / ".env")

from app.database.connection import SessionLocal, engine, Base
from app.models.models import (
    User, Complaint, ComplaintImage, AIAnalysis, Assignment,
    Verification, Notification, WorkerMetrics, SLARecord,
    ComplaintHistory, Hotspot, AnomalyAlert, Feedback
)
from app.authentication.auth import get_password_hash

random.seed(42)


AREAS = [
    {"name": "Koramangala", "lat": 12.9352, "lon": 77.6245},
    {"name": "Whitefield", "lat": 12.9698, "lon": 77.7499},
    {"name": "Jayanagar", "lat": 12.9299, "lon": 77.5833},
    {"name": "Marathahalli", "lat": 12.9591, "lon": 77.6971},
    {"name": "Electronic City", "lat": 12.8458, "lon": 77.6604},
    {"name": "Hebbal", "lat": 13.0352, "lon": 77.5970},
]

CATEGORIES = ["plastic", "paper", "organic", "metal", "construction", "mixed"]
SEVERITIES = ["low", "medium", "high", "critical"]
STATUSES_DEMO = ["registered", "assigned", "in_progress", "verification_pending",
                  "resolved", "resolved", "resolved", "rejected"]


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # Check if already seeded
        if db.query(User).filter(User.email == "admin@civix.demo").first():
            print("Database already seeded. Skipping.")
            db.close()
            return

        print("Seeding CIVIX AI demo database...")

        # ── Admin ──
        admin = User(id=str(uuid.uuid4()), email="admin@civix.demo",
                     hashed_password=get_password_hash("Admin@123"),
                     full_name="CIVIX Admin", role="admin", is_active=True)
        db.add(admin)

        # ── Citizens ──
        citizens = []
        for i in range(1, 4):
            c = User(id=str(uuid.uuid4()), email=f"citizen{i}@civix.demo",
                     hashed_password=get_password_hash("Citizen@123"),
                     full_name=f"Demo Citizen {i}", role="citizen", is_active=True)
            db.add(c)
            citizens.append(c)

        # ── Workers ──
        workers = []
        for i in range(1, 5):
            w = User(id=str(uuid.uuid4()), email=f"worker{i}@civix.demo",
                     hashed_password=get_password_hash("Worker@123"),
                     full_name=f"Demo Worker {i}", role="worker", is_active=True)
            db.add(w)
            workers.append(w)

        db.flush()

        # ── Worker Metrics ──
        for w in workers:
            m = WorkerMetrics(
                id=str(uuid.uuid4()), worker_id=str(w.id),
                total_assigned=random.randint(10, 30),
                total_completed=random.randint(8, 25),
                total_overdue=random.randint(0, 3),
                avg_resolution_hours=round(random.uniform(10, 36), 1),
                recleaning_rate=round(random.uniform(0.05, 0.2), 2),
                verification_success_rate=round(random.uniform(0.75, 0.95), 2),
                last_updated=datetime.utcnow())
            db.add(m)

        # ── Complaints (50 demo complaints) ──
        complaints = []
        for idx in range(1, 51):
            area = random.choice(AREAS)
            status = random.choice(STATUSES_DEMO)
            sev = random.choice(SEVERITIES)
            cat = random.choice(CATEGORIES)
            days_ago = random.randint(0, 90)
            created = datetime.utcnow() - timedelta(days=days_ago, hours=random.randint(0, 23))
            citizen = random.choice(citizens)

            c = Complaint(
                id=str(uuid.uuid4()),
                complaint_id=f"CVX-2026-{idx:05d}",
                citizen_id=str(citizen.id),
                title=f"Garbage dumping at {area['name']}",
                description=f"[DEMO] {cat.title()} waste found near {area['name']} area. Severity: {sev}.",
                waste_category=cat,
                status=status,
                severity=sev,
                latitude=area["lat"] + random.uniform(-0.005, 0.005),
                longitude=area["lon"] + random.uniform(-0.005, 0.005),
                address=f"{area['name']}, Bengaluru",
                created_at=created,
                updated_at=created,
            )
            db.add(c)
            complaints.append(c)
        db.flush()

        # ── AI Analysis for each complaint ──
        for c in complaints:
            detected = c.status != "rejected"
            conf = round(random.uniform(0.65, 0.97), 3) if detected else round(random.uniform(0.1, 0.3), 3)
            coverage = round(random.uniform(15, 70), 1) if detected else round(random.uniform(0, 5), 1)
            ai = AIAnalysis(
                id=str(uuid.uuid4()),
                complaint_id=str(c.id),
                model_mode="demo",
                garbage_detected=detected,
                waste_classes=[c.waste_category],
                confidence_score=conf,
                severity_estimate=c.severity if detected else "none",
                bounding_boxes=[],
                coverage_percentage=coverage,
                validation_status="valid" if detected else "invalid",
                ai_message=f"[DEMO] {'Garbage detected' if detected else 'No garbage detected'}. Conf: {conf}",
                created_at=c.created_at)
            db.add(ai)

        # ── Assignments for assigned/in_progress/verification_pending/resolved ──
        for c in complaints:
            if c.status in ("assigned", "in_progress", "verification_pending", "resolved"):
                w = random.choice(workers)
                a = Assignment(
                    id=str(uuid.uuid4()),
                    complaint_id=str(c.id),
                    worker_id=str(w.id),
                    assigned_by=str(admin.id),
                    status="completed" if c.status in ("verification_pending", "resolved") else c.status,
                    assigned_at=c.created_at + timedelta(hours=random.randint(1, 12)),
                    started_at=(c.created_at + timedelta(hours=random.randint(2, 14))
                                if c.status != "assigned" else None),
                    completed_at=(c.created_at + timedelta(hours=random.randint(6, 48))
                                  if c.status in ("verification_pending", "resolved") else None),
                )
                db.add(a)

        # ── Verifications for verification_pending/resolved ──
        for c in complaints:
            if c.status in ("verification_pending", "resolved"):
                before_cov = round(random.uniform(25, 70), 1)
                after_cov = round(random.uniform(0, 12), 1) if c.status == "resolved" else round(
                    random.uniform(15, 45), 1)
                imp = max(0, (before_cov - after_cov) / before_cov * 100)
                v = Verification(
                    id=str(uuid.uuid4()),
                    complaint_id=str(c.id),
                    before_garbage_area=before_cov,
                    after_garbage_area=after_cov,
                    improvement_score=round(imp, 1),
                    verification_status="passed" if c.status == "resolved" else "manual_review",
                    ai_recommendation=f"Improvement: {imp:.1f}%.",
                    admin_decision="approved" if c.status == "resolved" else None,
                    verified_at=c.updated_at,
                    admin_approved_at=c.updated_at if c.status == "resolved" else None)
                db.add(v)

        # ── SLA Records ──
        sla_hours = {"critical": 6, "high": 12, "medium": 24, "low": 48}
        for c in complaints:
            h = sla_hours.get(c.severity, 24)
            sla = SLARecord(
                id=str(uuid.uuid4()),
                complaint_id=str(c.id),
                priority=c.severity,
                deadline_hours=h,
                assigned_at=c.created_at,
                deadline_at=c.created_at + timedelta(hours=h),
                is_overdue=random.random() < 0.15,
            )
            db.add(sla)

        # ── Hotspots ──
        for i, area in enumerate(AREAS[:4]):
            h = Hotspot(
                id=str(uuid.uuid4()),
                hotspot_code=f"HS-{i + 1:03d}",
                area_name=area["name"],
                center_latitude=area["lat"],
                center_longitude=area["lon"],
                radius_meters=round(random.uniform(100, 400), 0),
                complaint_count=random.randint(5, 25),
                recurrence_frequency=round(random.uniform(1.5, 8), 2),
                avg_severity=round(random.uniform(1.5, 3.5), 2),
                risk_score=round(random.uniform(3, 9), 2),
                waste_categories={"plastic": 4, "organic": 3, "mixed": 2},
                last_reported_at=datetime.utcnow() - timedelta(days=random.randint(0, 7)),
                detected_at=datetime.utcnow() - timedelta(days=30),
                is_active=True)
            db.add(h)

        # ── Anomaly Alerts ──
        for area in AREAS[:2]:
            a = AnomalyAlert(
                id=str(uuid.uuid4()),
                area_name=area["name"],
                alert_type="spike",
                historical_avg=round(random.uniform(2, 5), 2),
                current_count=random.randint(15, 30),
                anomaly_score=round(random.uniform(3, 8), 2),
                alert_message=f"[DEMO] Unusual spike in {area['name']}.",
                recommended_action="Dispatch additional cleaning teams.",
                is_acknowledged=False,
                created_at=datetime.utcnow() - timedelta(hours=random.randint(1, 48)))
            db.add(a)

        # ── Feedback on some resolved complaints ──
        for c in complaints:
            if c.status == "resolved" and random.random() > 0.5:
                fb = Feedback(
                    id=str(uuid.uuid4()),
                    complaint_id=str(c.id),
                    citizen_id=str(c.citizen_id),
                    rating=random.randint(3, 5),
                    message="Area looks clean now. Thank you!" if random.random() > 0.3 else "Partially cleaned.",
                    cleanliness_confirmed=random.random() > 0.3,
                    reopen_requested=False,
                    created_at=c.updated_at + timedelta(hours=random.randint(1, 24)))
                db.add(fb)

        # ── Notifications ──
        for c in complaints[:10]:
            n = Notification(
                id=str(uuid.uuid4()),
                user_id=str(c.citizen_id),
                title="Complaint Update",
                message=f"Your complaint {c.complaint_id} is now {c.status}.",
                notification_type="status_update",
                complaint_id=str(c.id),
                is_read=random.random() > 0.5,
                created_at=c.updated_at)
            db.add(n)

        db.commit()
        print("\n╔════════════════════════════════════════╗")
        print("║   CIVIX AI — DEMO CREDENTIALS          ║")
        print("║   [SIMULATED DATA — DEMO ONLY]         ║")
        print("╠════════════════════════════════════════╣")
        print("║ Admin:     admin@civix.demo / Admin@123 ║")
        print("║ Citizen 1: citizen1@civix.demo / Citizen@123 ║")
        print("║ Citizen 2: citizen2@civix.demo / Citizen@123 ║")
        print("║ Citizen 3: citizen3@civix.demo / Citizen@123 ║")
        print("║ Worker 1:  worker1@civix.demo / Worker@123 ║")
        print("║ Worker 2:  worker2@civix.demo / Worker@123 ║")
        print("║ Worker 3:  worker3@civix.demo / Worker@123 ║")
        print("║ Worker 4:  worker4@civix.demo / Worker@123 ║")
        print("╚════════════════════════════════════════╝")
        print(f"\nSeeded: {len(complaints)} complaints, {len(citizens)} citizens,")
        print(f"        {len(workers)} workers, hotspots, alerts, feedback.")

    except Exception as e:
        db.rollback()
        print(f"Seed error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()


if __name__ == "__main__":
    seed()
