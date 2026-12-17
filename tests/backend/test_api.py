"""End-to-end API tests. Run from the project root:  python -m pytest"""
import io
import time
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

PHOTOS = Path(__file__).resolve().parents[2] / "datasets" / "sample_evidence"


def photo(name):
    return {"image": (f"{name}.jpg", (PHOTOS / f"{name}.jpg").read_bytes(), "image/jpeg")}


def submit(client, headers, pic="can_before", **over):
    data = {"title": "Garbage near the gate", "description": "Cans thrown in the bushes for days",
            "waste_category": "plastic", "latitude": 12.90, "longitude": 77.70, "address": "Test Road, Bengaluru"}
    return client.post("/api/complaints/", headers=headers, data={**data, **over}, files=photo(pic))


def worker_id(client, admin, email="worker1@civix.demo"):
    return next(w["id"] for w in client.get("/api/admin/workers", headers=admin).json() if w["email"] == email)


def assign(client, admin, cid):
    return client.post("/api/admin/assign", headers=admin,
                       json={"complaint_id": cid, "worker_id": worker_id(client, admin), "notes": "Bring gloves"})


# ───────── accounts ─────────

def test_staff_signup_needs_code(client):
    body = {"email": "sneaky@example.com", "password": "secret1", "full_name": "Sneaky Person", "role": "admin"}
    assert client.post("/api/auth/register", json=body).status_code == 403
    assert client.post("/api/auth/register", json={**body, "staff_code": "wrong"}).status_code == 403
    assert client.post("/api/auth/register", json={**body, "staff_code": "squad-2026"}).status_code == 201


def test_citizen_signup_and_duplicate_email(client):
    body = {"email": "New.Person@example.com", "password": "secret1", "full_name": "New Person"}
    assert client.post("/api/auth/register", json=body).json()["user"]["role"] == "citizen"
    assert client.post("/api/auth/register", json={**body, "email": "new.person@example.com"}).status_code == 400


def test_login_errors_and_lockout(client):
    bad = {"email": "nobody@example.com", "password": "nope"}
    codes = [client.post("/api/auth/login", json=bad).status_code for _ in range(10)]
    assert codes[0] == 401 and codes[-1] == 429


def test_roles_are_enforced(client, admin, citizen, worker):
    assert client.get("/api/admin/dashboard").status_code in (401, 403)
    assert client.get("/api/admin/dashboard", headers=citizen).status_code == 403
    assert client.post("/api/admin/approve-resolution", headers=worker, json={"complaint_id": "x"}).status_code == 403
    assert client.get("/api/admin/dashboard", headers={"Authorization": "Bearer junk"}).status_code == 401


# ───────── submitting ─────────

@pytest.mark.parametrize("category", ["plastic", "organic", "paper", "metal", "construction", "mixed"])
def test_every_category_in_the_form_is_accepted(client, citizen, category):
    r = submit(client, citizen, waste_category=category, latitude=12.70 + len(category) / 50)
    assert r.status_code == 201, r.text
    assert r.json()["ai_analysis"]["model_mode"] == "real"


@pytest.mark.parametrize("over", [{"latitude": 999}, {"title": "a"}, {"description": "x"}, {"waste_category": "gold"}])
def test_bad_input_is_refused(client, citizen, over):
    assert submit(client, citizen, **over).status_code == 422


def test_only_real_photos_are_accepted(client, citizen):
    data = {"title": "Garbage", "description": "Long enough text", "waste_category": "mixed",
            "latitude": 12.9, "longitude": 77.6}
    fake = {"image": ("photo.jpg", b"<script>alert(1)</script>", "image/jpeg")}
    assert client.post("/api/complaints/", headers=citizen, data=data, files=fake).status_code == 400


def test_large_photo_is_shrunk_and_location_data_removed(client, citizen):
    exif = Image.Exif()
    exif[0x010E] = "secret"
    buf = io.BytesIO()
    noise = np.random.default_rng(0).integers(0, 255, (300, 400, 3), dtype="uint8")
    Image.fromarray(noise).resize((4000, 3000)).save(buf, "JPEG", exif=exif)
    r = client.post("/api/complaints/", headers=citizen, files={"image": ("big.jpg", buf.getvalue(), "image/jpeg")},
                    data={"title": "Garbage", "description": "Long enough text", "waste_category": "mixed",
                          "latitude": 12.6, "longitude": 77.5})
    stored = Image.open(io.BytesIO(client.get(r.json()["images"][0]["file_path"]).content))
    assert max(stored.size) == 1600 and not dict(stored.getexif())


def test_same_photo_nearby_is_flagged_and_different_one_scores_low(client, admin, citizen):
    place = {"latitude": 12.60, "longitude": 77.40}
    first = submit(client, citizen, "can_before", **place).json()
    again = submit(client, citizen, "can_before", **place).json()
    other = submit(client, citizen, "glass_bottle_before", **place).json()
    m = client.get(f"/api/ai/duplicates/{again['id']}", headers=admin).json()
    assert m[0]["matched_code"] == first["complaint_id"] and m[0]["similarity_score"] > 0.95
    assert all(x["similarity_score"] < 0.3 for x in client.get(f"/api/ai/duplicates/{other['id']}", headers=admin).json())


# ───────── full lifecycle ─────────

def test_full_lifecycle(client, admin, citizen, worker, login):
    c = submit(client, citizen, "can_before").json()
    cid = c["id"]
    # cannot be resolved before anyone cleans it
    assert client.post("/api/admin/approve-resolution", headers=admin, json={"complaint_id": cid}).status_code == 409
    assert client.get(f"/api/complaints/{cid}", headers=worker).status_code == 403
    assert client.get(f"/api/complaints/{cid}", headers=login("citizen2@civix.demo", "Citizen@123")).status_code == 403

    assert client.post(f"/api/admin/complaints/{cid}/review", headers=admin, json={"action": "approve"}).status_code == 200
    assert assign(client, admin, cid).status_code == 200
    assert client.post(f"/api/worker/tasks/{cid}/start", headers=worker).status_code == 200
    r = client.post(f"/api/worker/tasks/{cid}/upload-proof", headers=worker, files=photo("can_before")).json()
    assert r["verification_status"] == "failed" and r["improvement_score"] == 0

    assert client.post("/api/admin/send-back", headers=admin,
                       json={"complaint_id": cid, "notes": "The can is still there"}).status_code == 200
    r = client.post(f"/api/worker/tasks/{cid}/upload-proof", headers=worker, files=photo("can_after")).json()
    assert r["verification_status"] == "passed" and r["improvement_score"] == 100
    assert client.post(f"/api/complaints/{cid}/feedback", headers=citizen, json={"rating": 5}).status_code == 409
    assert client.post("/api/admin/approve-resolution", headers=admin, json={"complaint_id": cid}).status_code == 200

    d = client.get(f"/api/complaints/{cid}", headers=citizen).json()
    assert [h["new_status"] for h in d["history"]] == ["pending_review", "assigned", "in_progress",
        "verification_pending", "in_progress", "verification_pending", "resolved"]
    assert d["sla"]["resolved_at"] and not d["sla"]["is_overdue"]
    assert d["verification"]["verification_status"] == "passed"
    assert "Demo Worker" not in str([h["by"] for h in d["history"]])

    assert client.post(f"/api/complaints/{cid}/feedback", headers=citizen, json={"rating": 5}).status_code == 201
    assert client.post(f"/api/complaints/{cid}/feedback", headers=citizen, json={"rating": 2}).status_code == 201
    assert client.get(f"/api/complaints/{cid}", headers=citizen).json()["feedback"]["rating"] == 2

    # closed task: no more photos; citizen can reopen with a reason and a photo; it can be assigned again
    assert client.post(f"/api/worker/tasks/{cid}/upload-proof", headers=worker, files=photo("can_after")).status_code == 409
    assert client.post(f"/api/complaints/{cid}/reopen", headers=citizen, data={"reason": "Garbage is back"},
                       files=photo("bottle_before")).status_code == 200
    d = client.get(f"/api/complaints/{cid}", headers=citizen).json()
    assert d["status"] == "reopened" and d["sla"]["resolved_at"] is None
    assert any(i["image_type"] == "reopen_evidence" for i in d["images"])
    assert assign(client, admin, cid).status_code == 200


def test_reject_and_restore(client, admin, citizen):
    cid = submit(client, citizen, latitude=12.5).json()["id"]
    url = f"/api/admin/complaints/{cid}/review"
    assert client.post(url, headers=admin, json={"action": "reject", "notes": "Not garbage"}).status_code == 200
    assert client.post(url, headers=admin, json={"action": "reject"}).status_code == 409
    assert client.post("/api/admin/reopen", headers=admin, json={"complaint_id": cid}).status_code == 200
    assert client.get(f"/api/complaints/{cid}", headers=citizen).json()["status"] == "pending_review"


# ───────── notifications ─────────

def test_live_notification_and_mark_read(client, admin, citizen):
    token = citizen["Authorization"].split()[1]
    with client.websocket_connect("/ws/notifications") as ws:
        ws.send_json({"token": token})
        assert ws.receive_json()["type"] == "ready"
        cid = submit(client, citizen, latitude=12.4).json()["complaint_id"]
        msg = ws.receive_json()
        assert msg["type"] == "notification" and cid in msg["message"]
    before = client.get("/api/notifications/", headers=citizen).json()["unread"]
    assert before > 0
    client.patch("/api/notifications/read-all", headers=citizen)
    assert client.get("/api/notifications/", headers=citizen).json()["unread"] == 0


def test_live_notifications_need_login(client):
    from starlette.websockets import WebSocketDisconnect
    with client.websocket_connect("/ws/notifications") as ws:
        ws.send_json({"token": "fake"})
        with pytest.raises(WebSocketDisconnect):
            ws.receive_json()


# ───────── admin tools ─────────

def test_queue_search_filter_sort_export(client, admin):
    get = lambda q: client.get(f"/api/admin/complaints?{q}", headers=admin).json()
    page1, page2 = get("limit=5"), get("limit=5&skip=5")
    assert not {i["id"] for i in page1["items"]} & {i["id"] for i in page2["items"]}
    code = page2["items"][0]["complaint_id"]
    assert [i["complaint_id"] for i in get(f"search={code}")["items"]] == [code]
    assert get("search=%25")["total"] == 0  # % is searched as text
    rank = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    sev = [rank[i["severity"]] for i in get("sort=severity&limit=100")["items"]]
    assert sev == sorted(sev)
    assert all(i["is_overdue"] for i in get("overdue=true")["items"])
    csv = client.get("/api/admin/complaints/export?status=resolved", headers=admin)
    assert csv.headers["content-type"].startswith("text/csv")
    assert len(csv.text.strip().splitlines()) == get("status=resolved")["total"] + 1


def test_dashboard_matches_the_list(client, admin):
    d = client.get("/api/admin/dashboard", headers=admin).json()
    total = client.get("/api/admin/complaints?limit=1", headers=admin).json()["total"]
    assert d["total_complaints"] == total == d["pending"] + d["verification_pending"] + d["resolved"] + d["rejected"]


def test_staff_management(client, admin, login):
    body = {"email": "newworker@example.com", "password": "longpass1", "full_name": "New Worker", "role": "worker"}
    w = client.post("/api/admin/staff", headers=admin, json=body)
    assert w.status_code == 201
    login("newworker@example.com", "longpass1")
    row = next(x for x in client.get("/api/admin/workers", headers=admin).json() if x["email"] == body["email"])
    assert row["verification_success_rate"] is None and row["avg_resolution_hours"] is None
    url = f"/api/admin/workers/{w.json()['id']}/active"
    assert client.patch(url, headers=admin, json={"is_active": False}).status_code == 200
    assert client.post("/api/auth/login", json={"email": body["email"], "password": body["password"]}).status_code == 403
    busy = worker_id(client, admin)
    assert client.patch(f"/api/admin/workers/{busy}/active", headers=admin, json={"is_active": False}).status_code == 409


def test_route_plan_reaches_the_worker(client, admin, worker):
    ids = [c["id"] for c in client.get("/api/admin/complaints?open_only=true&limit=6", headers=admin).json()["items"]]
    t = time.time()
    r = client.post("/api/routes/optimize", headers=admin,
                    json={"worker_id": worker_id(client, admin), "complaint_ids": ids, "assign": True})
    assert r.status_code == 200, r.text
    r = r.json()
    assert time.time() - t < 6 and r["num_stops"] == len(ids)
    assert r["total_distance_km"] <= r["unoptimized_distance_km"]
    mine = client.get("/api/worker/route", headers=worker).json()
    assert [s["stop_order"] for s in mine["stops"]] == list(range(1, len(ids) + 1))


def test_recommendation_uses_real_distances(client, admin):
    cid = client.get("/api/admin/complaints?open_only=true&limit=1", headers=admin).json()["items"][0]["id"]
    r = client.get(f"/api/admin/recommend-workers?complaint_id={cid}", headers=admin).json()
    assert len({w["distance_km"] for w in r}) > 1


def test_hotspots_heatmap_alerts(client, admin, citizen):
    assert client.post("/api/map/hotspots/refresh", headers=citizen).status_code == 403
    spots = client.post("/api/map/hotspots/refresh", headers=admin).json()
    assert spots and all(h["complaint_count"] >= 3 for h in spots)
    assert len(client.post("/api/map/hotspots/refresh", headers=admin).json()) == len(spots)
    assert client.get("/api/map/heatmap", headers=admin).json()
    alerts = client.get("/api/admin/anomaly-alerts", headers=admin).json()
    assert any(a["area_name"] == "Marathahalli" for a in alerts)
    n = len(alerts)
    client.post("/api/admin/anomaly-scan", headers=admin)
    assert len(client.get("/api/admin/anomaly-alerts", headers=admin).json()) == n  # no repeats


def test_forecast(client, admin):
    f = client.get("/api/analytics/forecast?days_ahead=7", headers=admin).json()
    assert len(f) == 8 * 7
    assert all(0 <= x["confidence_interval_low"] <= x["predicted_complaints"] <= x["confidence_interval_high"] for x in f)
    assert len({x["predicted_complaints"] for x in f}) > 10
    o = client.get("/api/analytics/overview?days=30", headers=admin).json()
    assert len(o["daily_trend"]) == 30 and sum(d["count"] for d in o["daily_trend"]) == o["total"]


def test_chatbot(client, citizen, admin):
    ask = lambda m, h=citizen: client.post("/api/chatbot/message", headers=h, json={"message": m}).json()
    assert ask("what is this")["intent"] == "general"
    assert ask("track my complaints")["response"].count("CVX-") >= 5
    mine = client.get("/api/complaints/my?limit=100", headers=citizen).json()["items"]
    assert "Status" in ask(f"status of {mine[0]['complaint_id']}")["response"]
    ids = {c["complaint_id"] for c in mine}
    other = next(c["complaint_id"] for c in client.get("/api/admin/complaints?limit=100", headers=admin).json()["items"]
                 if c["complaint_id"] not in ids)
    assert "couldn't find" in ask(f"track {other}")["response"]
    assert client.get("/api/chatbot/history", headers=citizen).json()[0]["role"] == "user"
    client.delete("/api/chatbot/history", headers=citizen)
    assert client.get("/api/chatbot/history", headers=citizen).json() == []


def test_missed_deadline_is_flagged(client, admin, citizen):
    from datetime import timedelta
    from app.database.connection import SessionLocal
    from app.models.models import SLARecord, utcnow
    cid = submit(client, citizen, latitude=12.3).json()["id"]
    with SessionLocal() as db:
        db.query(SLARecord).filter(SLARecord.complaint_id == cid).update({"deadline_at": utcnow() - timedelta(hours=1)})
        db.commit()
    client.get("/api/admin/dashboard", headers=admin)
    late = client.get("/api/admin/complaints?overdue=true&limit=100", headers=admin).json()["items"]
    assert cid in [c["id"] for c in late]
    assert client.get("/api/notifications/", headers=admin).json()["items"][0]["title"] == "Deadline Missed"


def test_status_page(client):
    s = client.get("/api/ai/status").json()
    assert s["ai_mode"] == "real" and s["database"] == "SQLite"
