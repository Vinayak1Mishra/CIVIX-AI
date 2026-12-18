"""The parts that make the project fit on Vercel: our own DBSCAN and the database checks."""
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]


def test_dbscan_gives_the_same_clusters_as_scikit_learn():
    from sklearn.cluster import DBSCAN
    from ai_engine.hotspot_detection.dbscan import dbscan_haversine
    rng = np.random.default_rng(3)
    for _ in range(40):
        centres = rng.uniform([12.8, 77.5], [13.1, 77.8], (6, 2))
        points = np.vstack([c + rng.normal(0, 0.0015, (rng.integers(2, 25), 2)) for c in centres]
                           + [rng.uniform([12.8, 77.5], [13.1, 77.8], (20, 2))])
        rad, eps = np.radians(points), 300 / 6371000.0
        ours = dbscan_haversine(rad, eps, 3)
        theirs = DBSCAN(eps=eps, min_samples=3, metric="haversine", algorithm="ball_tree").fit_predict(rad)
        assert (ours == theirs).all()


def _on_vercel(code: str, **env) -> str:
    clean = {k: v for k, v in os.environ.items() if k not in ("DATABASE_URL", "SECRET_KEY", "POSTGRES_URL", "ENVIRONMENT")}
    r = subprocess.run([sys.executable, "-c", "from fastapi.testclient import TestClient\nfrom api.index import app\n" + code],
                       cwd=ROOT, env={**clean, "VERCEL": "1", **env}, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-2000:]
    return r.stdout


def test_without_a_database_the_demo_works_and_the_rest_explains_itself():
    out = _on_vercel(
        "c = TestClient(app)\n"
        "print(c.get('/health').status_code, c.post('/api/demo/tests/lifecycle').json()['passed'])\n"
        "r = c.post('/api/auth/login', json={'email': 'admin@civix.demo', 'password': 'Admin@123'})\n"
        "print(r.status_code, r.json()['detail'])")
    assert out.startswith("200 True")
    assert "503 No database is connected yet" in out


def test_login_key_is_the_same_on_every_server():
    code = "from app import config; print(config.SECRET_KEY, config.DATABASE_URL.split(':')[0])"
    url = "postgres://u:secret@db.example/x"
    first, second = _on_vercel(code, DATABASE_URL=url), _on_vercel(code, POSTGRES_URL=url)
    assert first == second and "postgresql" in first
    assert _on_vercel(code, DATABASE_URL=url.replace("secret", "other")) != first


def test_own_route_solver_matches_or_tools():
    import random
    from optimization import route_optimizer as r
    rng = random.Random(5)
    for n in (2, 4, 8, 15, 25):
        stops = [{"lat": rng.uniform(12.8, 13.1), "lon": rng.uniform(77.5, 77.8)} for _ in range(n)]
        start = {"lat": 12.95, "lon": 77.6}
        ours, theirs = r._solve_local_search(start, stops), r._solve_ortools(start, stops, 1)
        assert sorted(map(id, ours)) == sorted(map(id, stops))
        assert r._path_km(start, ours) <= r._path_km(start, theirs) * 1.03
