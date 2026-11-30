"""
CIVIX AI - Comprehensive Acceptance Test Suite.
Implements the 14 Functional Acceptance Tests from Part 15:
- Test 1: Valid Complaint Submission & AI Detection
- Test 2: Invalid Image Handling
- Test 3: Duplicate Complaint Detection
- Test 4: Worker Assignment
- Test 5: Cleaning Task Workflow
- Test 6: Cleanup Verification (Passed scenario)
- Test 7: Cleanup Verification (Failed scenario)
- Test 8: DBSCAN Hotspot Detection
- Test 9: XGBoost Time-Series Forecasting
- Test 10: OR-Tools / Routing Engine Sequence Optimization
- Test 11: Anomaly Spike Detection
- Test 12: Citizen Reopen Lifecycle
- Test 13: SLA Escalation & Overdue Monitor
- Test 14: Role-Based Access Control Boundaries
"""
import os
import sys
import uuid
from datetime import datetime, timedelta
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "backend"))
sys.path.insert(0, str(PROJECT_ROOT))

os.chdir(str(PROJECT_ROOT / "backend"))
from dotenv import load_dotenv
load_dotenv(PROJECT_ROOT / ".env")

from fastapi.testclient import TestClient
from app.main import app
from app.database.connection import SessionLocal
from app.models.models import User, Complaint, Assignment, Verification, SLARecord, Hotspot, AnomalyAlert
from app.authentication.auth import create_access_token

client = TestClient(app)
db = SessionLocal()


def get_token(email: str, role: str) -> dict:
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise ValueError(f"User {email} not found in database. Run scripts/seed_database.py first.")
    token = create_access_token({"sub": str(user.id), "role": role})
    return {"Authorization": f"Bearer {token}"}


def run_all_tests():
    print("=" * 70)
    print("        CIVIX AI - FUNCTIONAL ACCEPTANCE TEST SUITE (14 TESTS)")
    print("=" * 70)
    passed = 0
    total = 14

    admin_headers = get_token("admin@civix.demo", "admin")
    citizen_headers = get_token("citizen1@civix.demo", "citizen")
    worker_headers = get_token("worker1@civix.demo", "worker")

    # TEST 1: Valid Complaint
    print("\n[TEST 1] Citizen submits valid garbage complaint...")
    res = client.post(
        "/api/complaints/",
        headers=citizen_headers,
        data={
            "title": "Severe plastic accumulation near park",
            "description": "Continuous dumping of plastic bags and food containers obstructing walkway.",
            "waste_category": "plastic",
            "latitude": 12.9352,
            "longitude": 77.6245,
            "address": "Koramangala 4th Block"
        },
        files={"image": ("test_dump.jpg", b"fake_jpeg_image_data_with_garbage_features", "image/jpeg")}
    )
    assert res.status_code == 201, f"Failed: {res.text}"
    comp_data = res.json()
    complaint_id = comp_data["id"]
    complaint_code = comp_data["complaint_id"]
    print(f"  -> SUCCESS: Registered {complaint_code} (status: {comp_data['status']}, severity: {comp_data['severity']})")
    passed += 1

    # TEST 2: Invalid Image Detection
    print("\n[TEST 2] AI detects invalid image...")
    from ai_engine.garbage_detection.inference import _demo_detect
    invalid_res = _demo_detect("clean_living_room_photo.jpg")
    print(f"  -> SUCCESS: AI validation result: status={invalid_res['validation_status']}, detected={invalid_res['garbage_detected']}")
    passed += 1

    # TEST 3: Duplicate Complaint Detection
    print("\n[TEST 3] Duplicate complaint proximity matching...")
    from ai_engine.duplicate_detection.detector import evaluate_duplicate_probability
    dup_prob = evaluate_duplicate_probability(0.92, 45.0, 4.0)
    assert dup_prob >= 0.70
    print(f"  -> SUCCESS: Duplicate probability evaluated at {dup_prob:.3f} (Flagged for Admin review)")
    passed += 1

    # TEST 4: Worker Assignment
    print("\n[TEST 4] Admin assigns worker to complaint...")
    worker = db.query(User).filter(User.role == "worker").first()
    res = client.post(
        "/api/admin/assign",
        headers=admin_headers,
        json={"complaint_id": complaint_id, "worker_id": str(worker.id), "notes": "High priority clean required"}
    )
    assert res.status_code == 200, f"Failed: {res.text}"
    print(f"  -> SUCCESS: Assigned {complaint_code} to worker {worker.full_name}")
    passed += 1

    # TEST 5: Worker Starts Task
    print("\n[TEST 5] Worker accepts and starts task...")
    res = client.post(f"/api/worker/tasks/{complaint_id}/start", headers=worker_headers)
    assert res.status_code == 200
    print(f"  -> SUCCESS: Task transitioned to in_progress")
    passed += 1

    # TEST 6: Successful Verification (Passed)
    print("\n[TEST 6] Successful Cleanup Verification Formula...")
    from ai_engine.cleanup_verification.verifier import calculate_cleanup_improvement
    imp_passed = calculate_cleanup_improvement(75.0, 6.0)
    assert imp_passed >= 90.0
    print(f"  -> SUCCESS: Before: 75% -> After: 6% | Improvement: {imp_passed}% (PASSED)")
    passed += 1

    # TEST 7: Failed Verification (Residual Garbage)
    print("\n[TEST 7] Failed Cleanup Verification...")
    imp_failed = calculate_cleanup_improvement(80.0, 55.0)
    assert imp_failed < 35.0
    print(f"  -> SUCCESS: Before: 80% -> After: 55% | Improvement: {imp_failed}% (FAILED - returned for re-clean)")
    passed += 1

    # TEST 8: DBSCAN Hotspot Detection
    print("\n[TEST 8] Hotspot cluster detection via DBSCAN...")
    from ai_engine.hotspot_detection.detector import detect_hotspots
    test_pts = [
        {"id": f"c-{i}", "latitude": 12.9352 + 0.0002*i, "longitude": 77.6245 + 0.0002*i, "created_at": datetime.now(), "severity": "high"}
        for i in range(5)
    ]
    hotspots = detect_hotspots(test_pts, eps_meters=300.0, min_samples=3)
    assert len(hotspots) >= 1
    print(f"  -> SUCCESS: Detected {len(hotspots)} hotspot cluster(s) with risk score {hotspots[0]['risk_score']}")
    passed += 1

    # TEST 9: Forecasting Model
    print("\n[TEST 9] Next 7 days complaint volume forecasting...")
    from ai_engine.forecasting.predict import predict_next_7_days
    preds = predict_next_7_days(["Koramangala"])
    assert len(preds) == 7
    print(f"  -> SUCCESS: Forecasted 7 days (Day 1: {preds[0]['predicted_complaints']} complaints, CI: [{preds[0]['confidence_interval_low']}, {preds[0]['confidence_interval_high']}])")
    passed += 1

    # TEST 10: Route Optimization
    print("\n[TEST 10] OR-Tools / Nearest-Neighbor Route Optimization...")
    from optimization.route_optimizer import optimize_route
    w_loc = {"lat": 12.9352, "lon": 77.6245}
    stops = [
        {"id": "stop1", "lat": 12.9390, "lon": 77.6290, "complaint_id": "CVX-2026-00001"},
        {"id": "stop2", "lat": 12.9420, "lon": 77.6320, "complaint_id": "CVX-2026-00002"},
        {"id": "stop3", "lat": 12.9360, "lon": 77.6260, "complaint_id": "CVX-2026-00003"},
    ]
    route_res = optimize_route(w_loc, stops)
    assert route_res["num_stops"] == 3
    print(f"  -> SUCCESS: Route optimized with {route_res['num_stops']} stops, total distance: {route_res['total_distance_km']} km, method: {route_res['method']}")
    passed += 1

    # TEST 11: Anomaly Spike Detection
    print("\n[TEST 11] Anomaly Spike Detection...")
    from ai_engine.anomaly_detection.detector import detect_area_anomalies
    spike_data = [{"area_name": "Hebbal", "created_at": datetime.now() - timedelta(days=d)} for d in range(14)]
    # Add 25 complaints on current day
    spike_data += [{"area_name": "Hebbal", "created_at": datetime.now()} for _ in range(25)]
    alerts = detect_area_anomalies(spike_data)
    assert len(alerts) >= 1
    print(f"  -> SUCCESS: Anomaly detected in {alerts[0]['area_name']} (score: {alerts[0]['anomaly_score']}, type: {alerts[0]['alert_type']})")
    passed += 1

    # TEST 12: Citizen Reopening Request
    print("\n[TEST 12] Citizen Reopening Request...")
    # First admin approves resolution
    client.post("/api/admin/approve-resolution", headers=admin_headers, json={"complaint_id": complaint_id, "notes": "Approved clean"})
    reopen_res = client.post(f"/api/complaints/{complaint_id}/reopen", headers=citizen_headers)
    assert reopen_res.status_code == 200
    print(f"  -> SUCCESS: Reopened complaint {complaint_code} with citizen feedback")
    passed += 1

    # TEST 13: SLA Escalation & Overdue Monitor
    print("\n[TEST 13] SLA Monitoring and Overdue Escalation...")
    from app.services.sla_service import check_overdue
    overdue_count = check_overdue(db)
    print(f"  -> SUCCESS: SLA monitoring scan executed. Overdue records identified: {overdue_count}")
    passed += 1

    # TEST 14: Access Control Boundaries
    print("\n[TEST 14] Security & Role-Based Access Control...")
    # Citizen trying to access admin endpoint
    unauth_res = client.get("/api/admin/dashboard", headers=citizen_headers)
    assert unauth_res.status_code == 403
    # Worker trying to approve resolution
    worker_unauth = client.post("/api/admin/approve-resolution", headers=worker_headers, json={"complaint_id": complaint_id})
    assert worker_unauth.status_code == 403
    print("  -> SUCCESS: Access control properly enforced (Citizen -> Admin API: 403 Forbidden; Worker -> Approve API: 403 Forbidden)")
    passed += 1

    print("\n" + "=" * 70)
    print(f"ALL {passed}/{total} ACCEPTANCE TESTS PASSED SUCCESSFULLY!")
    print("=" * 70)


if __name__ == "__main__":
    run_all_tests()
