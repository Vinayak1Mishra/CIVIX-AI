"""Every test run uses its own temporary database and photo folder, never your real ones."""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TMP = tempfile.mkdtemp(prefix="civix-test-")
os.environ.update(
    DATABASE_URL=f"sqlite:///{Path(TMP, 'test.db').as_posix()}", UPLOAD_DIR=str(Path(TMP, "uploads")),
    SEED_DEMO_DATA="true", ENVIRONMENT="development", STAFF_ACCESS_CODE="squad-2026",
    SECRET_KEY="test-only-key-that-is-long-enough-for-hs256",
)
sys.path[:0] = [str(ROOT / "backend"), str(ROOT)]
collect_ignore = ["audit_test_suite.py", "deep_ai_model_audit.py", "test_final_ai_validation.py",
                  "test_real_vision.py", "test_runtime_authenticity_audit.py", "backend/test_all_scenarios.py"]

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture(scope="session")
def client():
    from app.main import app
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session")
def login(client):
    def _login(email, password):
        r = client.post("/api/auth/login", json={"email": email, "password": password})
        assert r.status_code == 200, r.text
        return {"Authorization": f"Bearer {r.json()['access_token']}"}
    return _login


@pytest.fixture(scope="session")
def admin(login):
    return login("admin@civix.demo", "Admin@123")


@pytest.fixture(scope="session")
def citizen(login):
    return login("citizen1@civix.demo", "Citizen@123")


@pytest.fixture(scope="session")
def worker(login):
    return login("worker1@civix.demo", "Worker@123")
