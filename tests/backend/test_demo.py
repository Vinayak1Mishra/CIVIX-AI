"""The public demo and its mock test must work without login and must not touch real data."""


def test_every_mock_check_passes(client):
    tests = client.get("/api/demo/tests").json()
    assert len(tests) == 15
    results = [client.post(f"/api/demo/tests/{t['id']}").json() for t in tests]
    assert all(r["passed"] for r in results), [r for r in results if not r["passed"]]


def test_a_broken_feature_is_reported_as_failed(client, monkeypatch):
    import chatbot.assistant
    monkeypatch.setattr(chatbot.assistant, "classify_intent", lambda m: "general")
    assert client.post("/api/demo/tests/chatbot").json()["passed"] is False


def test_demo_does_not_change_real_data(client, admin):
    count = lambda: (client.get("/api/admin/dashboard", headers=admin).json(),
                     client.get("/api/notifications/", headers=admin).json()["total"])
    before = count()
    for t in ("lifecycle", "deadline", "hotspot", "surge"):
        client.post(f"/api/demo/tests/{t}")
    assert count() == before


def test_guided_demo(client):
    scenes = client.get("/api/demo/scenes").json()
    assert {s["id"] for s in scenes} == {"can", "bottle"}
    assert all(client.get(s[k]).headers["content-type"] == "image/jpeg" for s in scenes for k in ("before", "after"))
    assert client.get("/api/demo/photo/..%2Fsecret").status_code == 404
    assert client.post("/api/demo/detect", json={"scene": "can"}).json()["bounding_boxes"]
    assert client.post("/api/demo/workers", json={"scene": "can", "severity": "low"}).json()[0]["worker_id"] == "ravi"
    assert client.post("/api/demo/workers", json={"scene": "bottle", "severity": "low"}).json()[0]["worker_id"] == "meena"
    v = lambda scene, ok: client.post("/api/demo/verify", json={"scene": scene, "cleaned": ok}).json()["verification_status"]
    assert (v("can", False), v("can", True), v("bottle", True)) == ("failed", "passed", "manual_review")
    assert client.post("/api/demo/detect", json={"scene": "x"}).status_code == 404
