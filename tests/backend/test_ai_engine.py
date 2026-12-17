"""AI engine checks on sample photos and simple numbers."""
from datetime import date
from pathlib import Path

import pytest

from ai_engine.common.utils import calculate_bbox_coverage
from ai_engine.garbage_detection.inference import detect_garbage
from optimization.route_optimizer import optimize_route

ROOT = Path(__file__).resolve().parents[2]
PHOTOS = ROOT / "datasets" / "sample_evidence"


@pytest.mark.parametrize("name,found", [("can_before", "metal"), ("bottle_before", "plastic"),
                                        ("cardboard_before", "paper"), ("glass_bottle_before", "bottle")])
def test_waste_is_detected(name, found):
    r = detect_garbage((PHOTOS / f"{name}.jpg").read_bytes())
    assert r["validation_status"] == "valid" and found in r["waste_classes"]


def test_clean_scene_has_no_waste():
    assert detect_garbage((PHOTOS / "can_after.jpg").read_bytes())["garbage_detected"] is False


def test_overlapping_boxes_count_once():
    box = [0, 0, 50, 100]
    assert calculate_bbox_coverage([box], 100, 100) == 50
    assert calculate_bbox_coverage([box, box], 100, 100) == 50
    assert calculate_bbox_coverage([], 100, 100) == 0


def test_forecast_changes_by_ward_and_day():
    from ai_engine.forecasting.predict import predict_next_days
    f = predict_next_days(["Hebbal", "Marathahalli", "Atlantis"], today=date(2026, 12, 10))
    assert len(f) == 14 and f[0]["forecast_date"] == "2026-12-11"
    assert len({x["predicted_complaints"] for x in f}) > 5


def test_route_is_shortest_on_a_line():
    stops = [{"complaint_id": str(i), "lat": 12.9 + i / 100, "lon": 77.6} for i in (3, 1, 4, 2)]
    r = optimize_route({"lat": 12.9, "lon": 77.6}, stops)
    assert [s["complaint_id"] for s in r["route"]] == ["1", "2", "3", "4"]
    assert r["efficiency_score"] > 0
    assert optimize_route(None, stops[:1])["num_stops"] == 1
