"""
CIVIX AI — Runtime Authenticity & Live API Verification Suite.
Tests the actual live running FastAPI server at http://127.0.0.1:8000.
"""
import io
import json
import requests
from PIL import Image, ImageDraw

BASE_URL = "http://127.0.0.1:8000"


def make_clean_road_bytes() -> bytes:
    img = Image.new("RGB", (640, 480), (70, 70, 70))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, 640, 200], fill=(135, 206, 235))
    draw.rectangle([0, 200, 640, 480], fill=(80, 80, 80))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


def run_runtime_authenticity_audit():
    print("=" * 70)
    print("  CIVIX AI — RUNTIME AUTHENTICITY AUDIT (LIVE API EXECUTION)")
    print("=" * 70)

    # 1. Health Endpoint Verification
    print("\n[CHECK 1: Health Endpoint]")
    r = requests.get(f"{BASE_URL}/health")
    assert r.status_code == 200, f"Health check failed: {r.status_code}"
    health_data = r.json()
    print(f"  Status: {health_data.get('status')}")
    print(f"  AI Mode: {health_data.get('ai_mode')}")
    print(f"  Models: {json.dumps(health_data.get('models', {}), indent=4)}")
    assert health_data.get("ai_mode") == "real", f"Expected ai_mode 'real', got '{health_data.get('ai_mode')}'"
    print("  ✓ Health endpoint successfully derived 'real' from live loaded models.")

    # 2. AI Status Endpoint
    print("\n[CHECK 2: AI Status & Component Details]")
    r = requests.get(f"{BASE_URL}/api/ai/status")
    assert r.status_code == 200
    ai_status_data = r.json()
    comp = ai_status_data.get("components", {})
    gd = comp.get("garbage_detection", {})
    print(f"  Garbage Detection Status: {gd.get('status')}")
    print(f"  Garbage Detection Model: {gd.get('model')}")
    print(f"  Fine-Tuned Classes ({len(gd.get('fine_tuned_classes', []))}): {gd.get('fine_tuned_classes')}")
    assert len(gd.get("fine_tuned_classes", [])) == 6, "Expected 6 fine-tuned classes"
    assert "biological" in gd.get("fine_tuned_classes", [])
    assert "plastic" in gd.get("fine_tuned_classes", [])
    print("  ✓ Confirmed fine-tuned domestic waste classes loaded into running server.")

    # 3. Authentication
    print("\n[CHECK 3: Authenticate Test Users]")
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": "citizen1@civix.demo", "password": "Citizen@123"})
    citizen_token = r.json()["access_token"]
    citizen_headers = {"Authorization": f"Bearer {citizen_token}"}

    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": "admin@civix.demo", "password": "Admin@123"})
    admin_token = r.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": "worker1@civix.demo", "password": "Worker@123"})
    worker_token = r.json()["access_token"]
    worker_headers = {"Authorization": f"Bearer {worker_token}"}
    print("  ✓ Authenticated citizen, admin, and worker.")

    # 4. Standalone Image Inference & Filename Determinism via Live API
    print("\n[CHECK 4: API Standalone Inference & Filename Independence]")
    with open("test_organic_waste.jpg", "rb") as f:
        garbage_bytes = f.read()

    # Submission 1: filename "dump_site_alpha.jpg"
    files_1 = {"image": ("dump_site_alpha.jpg", garbage_bytes, "image/jpeg")}
    r1 = requests.post(f"{BASE_URL}/api/ai/analyze-image", headers=citizen_headers, files=files_1)
    assert r1.status_code == 200, f"Analyze image failed: {r1.text}"
    res1 = r1.json()

    # Submission 2: filename "unrelated_filename_xyz.jpg"
    files_2 = {"image": ("unrelated_filename_xyz.jpg", garbage_bytes, "image/jpeg")}
    r2 = requests.post(f"{BASE_URL}/api/ai/analyze-image", headers=citizen_headers, files=files_2)
    assert r2.status_code == 200
    res2 = r2.json()

    print(f"  Filename 1 result: status={res1.get('validation_status')}, count={res1.get('detection_count')}, coverage={res1.get('coverage_percentage')}%, mode={res1.get('model_mode')}")
    print(f"  Filename 2 result: status={res2.get('validation_status')}, count={res2.get('detection_count')}, coverage={res2.get('coverage_percentage')}%, mode={res2.get('model_mode')}")
    assert res1.get("validation_status") == "valid"
    assert res1.get("garbage_detected") == True
    assert res1.get("model_mode") == "real"
    assert res1.get("coverage_percentage") == res2.get("coverage_percentage"), "Filename dependency detected!"
    assert res1.get("detection_count") == res2.get("detection_count"), "Filename dependency detected!"
    print("  ✓ Confirmed deterministic pixel-level inference across different filenames.")

    # 5. Clean Road Image via Live API
    print("\n[CHECK 5: Clean Road Image via Live API]")
    clean_bytes = make_clean_road_bytes()
    files_clean = {"image": ("clean_roadway.jpg", clean_bytes, "image/jpeg")}
    rc = requests.post(f"{BASE_URL}/api/ai/analyze-image", headers=citizen_headers, files=files_clean)
    assert rc.status_code == 200
    resc = rc.json()
    print(f"  Clean road result: status={resc.get('validation_status')}, garbage_detected={resc.get('garbage_detected')}, mode={resc.get('model_mode')}")
    assert resc.get("validation_status") == "invalid"
    assert resc.get("garbage_detected") == False
    print("  ✓ Clean road correctly classified as invalid by live API.")

    # 6. Citizen Submit Complaint with Live Model Execution
    print("\n[CHECK 6: Submit Genuine Complaint Through End-to-End API]")
    form_data = {
        "title": "Runtime Audit: Verified Garbage Pile on Bannerghatta Rd",
        "description": "Continuous dumping of domestic packaging and food waste requiring urgent municipal clearance.",
        "waste_category": "organic",
        "latitude": "12.9141",
        "longitude": "77.6000",
        "address": "Bannerghatta Main Road, Ward 174, Bengaluru"
    }
    files = {"image": ("active_garbage.jpg", garbage_bytes, "image/jpeg")}
    r_create = requests.post(f"{BASE_URL}/api/complaints/", headers=citizen_headers, data=form_data, files=files)
    assert r_create.status_code == 201, f"Complaint creation failed: {r_create.text}"
    comp = r_create.json()
    cid = comp["complaint_id"]
    cdb_id = comp["id"]
    print(f"  Created Complaint: {cid} (DB ID: {cdb_id})")
    print(f"  AI Analysis Mode: {comp.get('ai_analysis', {}).get('model_mode')}")
    print(f"  AI Validation Status: {comp.get('ai_analysis', {}).get('validation_status')}")
    print(f"  AI Severity: {comp.get('severity')}")
    assert comp.get("ai_analysis", {}).get("model_mode") == "real"
    assert comp.get("ai_analysis", {}).get("validation_status") == "valid"
    print("  ✓ End-to-end complaint submission executed genuine computer vision inference.")

    # 7. Admin Dashboard and Queue Verification
    print("\n[CHECK 7: Admin Queue Verification of Real Model Output]")
    r_admin = requests.get(f"{BASE_URL}/api/admin/complaints?limit=10", headers=admin_headers)
    assert r_admin.status_code == 200
    items = r_admin.json().get("items", [])
    found_item = next((it for it in items if it["complaint_id"] == cid), None)
    assert found_item is not None, "Created complaint not found in admin queue"
    print(f"  Admin View - Model Name: {found_item.get('ai_model_name')}")
    print(f"  Admin View - Model Mode: {found_item.get('ai_model_mode')}")
    print(f"  Admin View - Coverage: {found_item.get('ai_coverage')}%")
    print(f"  Admin View - Detected Classes: {found_item.get('ai_classes')}")
    assert found_item.get("ai_model_mode") == "real"
    print("  ✓ Admin interface receives genuine model metadata and class breakdown.")

    # 8. Worker Assignment and Cleanup Verification
    print("\n[CHECK 8: Worker Assignment and Cleanup Verification]")
    # Get worker1 id
    r_me = requests.get(f"{BASE_URL}/api/auth/me", headers=worker_headers)
    worker_id = r_me.json()["id"]

    r_assign = requests.post(f"{BASE_URL}/api/admin/assign", headers=admin_headers, json={
        "complaint_id": cdb_id,
        "worker_id": worker_id,
        "notes": "Runtime audit assignment"
    })
    assert r_assign.status_code == 200, f"Assign failed: {r_assign.text}"

    # Worker starts task
    r_start = requests.post(f"{BASE_URL}/api/worker/tasks/{cdb_id}/start", headers=worker_headers)
    assert r_start.status_code == 200

    # Worker uploads after-cleaning proof (clean road image)
    files_proof = {"image": ("site_cleaned_proof.jpg", clean_bytes, "image/jpeg")}
    r_proof = requests.post(f"{BASE_URL}/api/worker/tasks/{cdb_id}/upload-proof", headers=worker_headers, files=files_proof)
    assert r_proof.status_code == 200, f"Upload proof failed: {r_proof.text}"
    v_res = r_proof.json()
    print(f"  Verification Status: {v_res.get('verification_status')}")
    print(f"  Improvement Score: {v_res.get('improvement_score')}%")
    print(f"  Before Coverage -> After Coverage: {v_res.get('before_coverage')}% -> {v_res.get('after_coverage')}%")
    print(f"  Model Name: {v_res.get('model_name')}")
    print(f"  Model Mode: {v_res.get('model_mode')}")
    assert v_res.get("verification_status") == "passed"
    assert v_res.get("improvement_score") == 100.0
    assert v_res.get("model_mode") == "real"
    print("  ✓ Cleanup verification successfully compared before/after images using live vision models.")

    # 9. Admin Resolution Approval
    print("\n[CHECK 9: Admin Resolution Approval]")
    r_appr = requests.post(f"{BASE_URL}/api/admin/approve-resolution", headers=admin_headers, json={
        "complaint_id": cdb_id,
        "decision": "approved",
        "notes": "Verified clean site via dual-pipeline computer vision."
    })
    assert r_appr.status_code == 200
    print("  ✓ Admin approved resolution and closed complaint lifecycle.")

    print("\n" + "=" * 70)
    print("  RUNTIME AUTHENTICITY AUDIT COMPLETE: ALL CHECKS PASSED (100%)")
    print("  LIVE RUNTIME AI MODE: 'real'")
    print("=" * 70)


if __name__ == "__main__":
    run_runtime_authenticity_audit()
