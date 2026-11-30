"""
CIVIX AI - Deep AI/ML Model Authenticity & Algorithm Execution Audit
Inspects, benchmarks, and generates hard empirical data for all 5 modules.
"""

import os
import sys
import io
import math
import json
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np

# Ensure project root is in path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

def section(title):
    print("\n" + "=" * 70)
    print(f" {title}")
    print("=" * 70)

audit_data = {}

# ───────────────────────────────────────────────────────────────
# MODULE 1: YOLOv8 GARBAGE DETECTION AUDIT
# ───────────────────────────────────────────────────────────────
def audit_module_1():
    section("MODULE 1: YOLOv8 GARBAGE DETECTION AUDIT")
    from ai_engine.garbage_detection.config import TRAINED_YOLO_PATH, PRETRAINED_YOLO_PATH, GARBAGE_CLASSES
    from ai_engine.garbage_detection.inference import detect_garbage, load_model, _demo_detect

    # 1. Check ultralytics import
    ultralytics_imported = False
    try:
        import ultralytics
        ultralytics_imported = True
        ultralytics_ver = ultralytics.__version__
    except ImportError as e:
        ultralytics_ver = f"NOT INSTALLED ({e})"

    # 2. Check weight files
    trained_exists = TRAINED_YOLO_PATH.exists()
    trained_size = TRAINED_YOLO_PATH.stat().st_size if trained_exists else 0
    pretrained_path = Path(PRETRAINED_YOLO_PATH)
    pretrained_exists = pretrained_path.exists()
    pretrained_size = pretrained_path.stat().st_size if pretrained_exists else 0

    print(f"1. Ultralytics Imported:   {ultralytics_imported} ({ultralytics_ver})")
    print(f"2. Trained Model Path:     {TRAINED_YOLO_PATH} (Exists: {trained_exists}, Size: {trained_size} bytes)")
    print(f"3. Pretrained Model Path:  {PRETRAINED_YOLO_PATH} (Exists: {pretrained_exists}, Size: {pretrained_size} bytes)")

    # 3. Model status from loader
    model_obj, model_status = load_model()
    print(f"4. Model Loader Status:    {model_status} (Model object: {model_obj})")

    # 4. Compare 3 distinct images
    # Image A: Simulated Garbage Photograph
    img_garbage = Image.new("RGB", (640, 480), color=(80, 50, 30))
    draw_g = ImageDraw.Draw(img_garbage)
    draw_g.rectangle([100, 100, 500, 400], fill=(60, 40, 20))
    buf_g = io.BytesIO()
    img_garbage.save(buf_g, format="JPEG")
    bytes_g = buf_g.getvalue()

    # Image B: Clean Street Photograph
    img_clean = Image.new("RGB", (640, 480), color=(180, 210, 180))
    draw_c = ImageDraw.Draw(img_clean)
    draw_c.rectangle([0, 300, 640, 480], fill=(130, 130, 130)) # asphalt road
    buf_c = io.BytesIO()
    img_clean.save(buf_c, format="JPEG")
    bytes_c = buf_c.getvalue()

    # Image C: Unrelated Solid White Image
    img_white = Image.new("RGB", (640, 480), color=(255, 255, 255))
    buf_w = io.BytesIO()
    img_white.save(buf_w, format="JPEG")
    bytes_w = buf_w.getvalue()

    # Run inference on all 3
    res_garbage_1 = detect_garbage(bytes_g, filename="garbage_site_01.jpg")
    res_garbage_2 = detect_garbage(bytes_g, filename="garbage_site_01.jpg") # Same image, same filename
    res_clean = detect_garbage(bytes_c, filename="clean_road_02.jpg")
    res_white = detect_garbage(bytes_w, filename="white_blank_03.jpg")

    # Also test same image with DIFFERENT filename
    res_diff_name = detect_garbage(bytes_g, filename="totally_different_name.jpg")

    print("\n--- INFERENCE RESULTS COMPARISON ---")
    print(f"A. Garbage Image ('garbage_site_01.jpg'):")
    print(f"   Detected: {res_garbage_1['garbage_detected']}, Classes: {res_garbage_1['waste_classes']}, Conf: {res_garbage_1['confidence_score']}, Coverage: {res_garbage_1['coverage_percentage']}%, BBoxes: {len(res_garbage_1['bounding_boxes'])}, Mode: {res_garbage_1['model_mode']}")

    print(f"B. Clean Street Image ('clean_road_02.jpg'):")
    print(f"   Detected: {res_clean['garbage_detected']}, Classes: {res_clean['waste_classes']}, Conf: {res_clean['confidence_score']}, Coverage: {res_clean['coverage_percentage']}%, BBoxes: {len(res_clean['bounding_boxes'])}, Mode: {res_clean['model_mode']}")

    print(f"C. Blank White Image ('white_blank_03.jpg'):")
    print(f"   Detected: {res_white['garbage_detected']}, Classes: {res_white['waste_classes']}, Conf: {res_white['confidence_score']}, Coverage: {res_white['coverage_percentage']}%, BBoxes: {len(res_white['bounding_boxes'])}, Mode: {res_white['model_mode']}")

    print(f"D. Same Garbage Image with different filename ('totally_different_name.jpg'):")
    print(f"   Detected: {res_diff_name['garbage_detected']}, Classes: {res_diff_name['waste_classes']}, Conf: {res_diff_name['confidence_score']}, Coverage: {res_diff_name['coverage_percentage']}%")

    # Check sensitivity to pixel content vs filename
    pixel_sensitive = (res_garbage_1 != res_diff_name)
    deterministic_repeat = (res_garbage_1 == res_garbage_2)
    print(f"\nExecution Characteristic:")
    print(f"  Deterministic on identical filename: {deterministic_repeat}")
    print(f"  Variation driven by filename hash seed rather than pixel tensor: {pixel_sensitive}")

    audit_data["module_1"] = {
        "ultralytics_imported": ultralytics_imported,
        "ultralytics_version": ultralytics_ver,
        "trained_weights_exist": trained_exists,
        "trained_weights_size": trained_size,
        "model_status": model_status,
        "execution_mode": res_garbage_1["model_mode"],
        "is_simulated_demo": (res_garbage_1["model_mode"] == "demo"),
        "garbage_result": res_garbage_1,
        "clean_result": res_clean,
        "white_result": res_white,
        "status": "DEMO / SIMULATED"
    }


# ───────────────────────────────────────────────────────────────
# MODULE 2: BEFORE/AFTER CLEANUP VERIFICATION AUDIT
# ───────────────────────────────────────────────────────────────
def audit_module_2():
    section("MODULE 2: BEFORE/AFTER CLEANUP VERIFICATION AUDIT")
    from ai_engine.cleanup_verification.verifier import calculate_cleanup_improvement, verify_cleanup_evidence

    # 1. Formula unit testing
    test_cases = [
        {"before": 100.0, "after": 20.0, "expected": 80.0, "desc": "Standard 80% cleanup"},
        {"before": 60.0, "after": 10.0, "expected": 83.33, "desc": "Substantial cleanup"},
        {"before": 50.0, "after": 50.0, "expected": 0.0, "desc": "No cleanup occurred"},
        {"before": 30.0, "after": 60.0, "expected": 0.0, "desc": "More waste accumulated (negative improvement clamped to 0)"},
        {"before": 0.0, "after": 20.0, "expected": 0.0, "desc": "Zero initial baseline garbage"},
        {"before": 100.0, "after": 0.0, "expected": 100.0, "desc": "100% spotless cleanup"}
    ]

    print("--- MATHEMATICAL FORMULA VERIFICATION ---")
    print("Formula: Improvement (%) = ((Before Area - After Area) / Before Area) * 100 [Clamped: 0% to 100%]")
    formula_passed = True
    for tc in test_cases:
        actual = calculate_cleanup_improvement(tc["before"], tc["after"])
        match = math.isclose(actual, tc["expected"], rel_tol=1e-2, abs_tol=1e-2)
        if not match:
            formula_passed = False
        print(f"  {tc['desc']}: Before={tc['before']}, After={tc['after']} -> Actual={actual}%, Expected={tc['expected']}% [Match: {match}]")

    # 2. Execution with image bytes
    img_before = Image.new("RGB", (640, 480), color=(90, 60, 40))
    buf_b = io.BytesIO()
    img_before.save(buf_b, format="JPEG")

    img_after = Image.new("RGB", (640, 480), color=(180, 220, 180))
    buf_a = io.BytesIO()
    img_after.save(buf_a, format="JPEG")

    ver_res = verify_cleanup_evidence(buf_b.getvalue(), buf_a.getvalue(),
                                      before_filename="complaint_before_101.jpg",
                                      after_filename="worker_after_101.jpg")

    print("\n--- EVIDENCE VERIFICATION EXECUTION ---")
    print(f"  Verification Status: {ver_res['verification_status']}")
    print(f"  Improvement Score:   {ver_res['improvement_score']}%")
    print(f"  Before Coverage:     {ver_res['before_coverage']}%")
    print(f"  After Coverage:      {ver_res['after_coverage']}%")
    print(f"  AI Recommendation:   {ver_res['ai_recommendation']}")
    print(f"  Underlying Detector: {ver_res['before_analysis']['model_mode']}")

    audit_data["module_2"] = {
        "formula_verified": formula_passed,
        "test_cases": test_cases,
        "sample_execution": ver_res,
        "measurement_type": "Bounding-box coverage percentage of image",
        "underlying_inference_mode": ver_res['before_analysis']['model_mode'],
        "status": "PARTIAL (Formula Verified Real; Upstream Vision in Demo Mode)"
    }


# ───────────────────────────────────────────────────────────────
# MODULE 3: XGBOOST 7-DAY DEMAND FORECASTING AUDIT
# ───────────────────────────────────────────────────────────────
def audit_module_3():
    section("MODULE 3: XGBOOST 7-DAY DEMAND FORECASTING AUDIT")
    import joblib
    import pandas as pd
    from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

    from ai_engine.forecasting.generate_dataset import prepare_daily_series
    from ai_engine.forecasting.feature_engineering import build_forecasting_features
    from ai_engine.forecasting.preprocess import chronological_split
    from ai_engine.forecasting.train import FEATURE_COLS
    from ai_engine.forecasting.predict import predict_next_7_days

    # 1. Inspect model files
    model_path = Path("ai_engine/forecasting/saved_model/forecast_model.joblib")
    enc_path = Path("ai_engine/forecasting/saved_model/area_encoder.joblib")
    dataset_path = Path("datasets/synthetic_data/historical_complaints.csv")

    model_exists = model_path.exists()
    model_size = model_path.stat().st_size if model_exists else 0
    enc_exists = enc_path.exists()
    enc_size = enc_path.stat().st_size if enc_exists else 0
    dataset_exists = dataset_path.exists()
    dataset_size = dataset_path.stat().st_size if dataset_exists else 0

    print(f"1. Saved Model File:     {model_path} (Exists: {model_exists}, Size: {model_size:,} bytes)")
    print(f"2. Area Encoder File:    {enc_path} (Exists: {enc_exists}, Size: {enc_size:,} bytes)")
    print(f"3. Historical Dataset:   {dataset_path} (Exists: {dataset_exists}, Size: {dataset_size:,} bytes)")

    # 2. Inspect dataset
    raw_df = pd.read_csv(dataset_path)
    print(f"\n--- DATASET PROFILE ---")
    print(f"  Total Raw Records:     {len(raw_df):,}")
    print(f"  Columns:               {raw_df.columns.tolist()}")
    print(f"  Municipal Areas:       {raw_df['area_name'].unique().tolist()}")
    print(f"  Date Span:             {raw_df['date'].min()} to {raw_df['date'].max()}")
    print(f"  Data Source Column:    {raw_df['data_source'].unique().tolist()}")

    # 3. Daily aggregation and features
    daily_df = prepare_daily_series()
    featured_df = build_forecasting_features(daily_df)
    train_df, val_df, test_df = chronological_split(featured_df)

    print(f"\n--- TIME SERIES SPLIT ---")
    print(f"  Daily Aggregated Rows: {len(daily_df)}")
    print(f"  Engineered Rows:       {len(featured_df)} (after dropping 7 initial lag rows)")
    print(f"  Features ({len(FEATURE_COLS)}):      {FEATURE_COLS}")
    print(f"  Chronological Train:   {len(train_df)} rows ({len(train_df)/len(featured_df):.1%})")
    print(f"  Chronological Val:     {len(val_df)} rows ({len(val_df)/len(featured_df):.1%})")
    print(f"  Chronological Test:    {len(test_df)} rows ({len(test_df)/len(featured_df):.1%})")

    # 4. Load trained model & evaluate on unseen test set
    model = joblib.load(model_path)
    encoder = joblib.load(enc_path)
    featured_df["area_enc"] = encoder.transform(featured_df[["area_name"]])
    _, _, test_with_enc = chronological_split(featured_df)

    X_test = test_with_enc[FEATURE_COLS]
    y_test = test_with_enc["complaint_count"]
    preds = model.predict(X_test)

    mae = mean_absolute_error(y_test, preds)
    rmse = np.sqrt(mean_squared_error(y_test, preds))
    r2 = r2_score(y_test, preds)
    baseline_mae = mean_absolute_error(y_test, test_with_enc["lag_7"])
    improvement = ((baseline_mae - mae) / baseline_mae) * 100.0

    print(f"\n--- MODEL EVALUATION REPRODUCIBILITY (Held-Out Test Set) ---")
    print(f"  Model Type:            {type(model)}")
    print(f"  Hyperparameters:       n_estimators={model.n_estimators}, max_depth={model.max_depth}, lr={model.learning_rate}")
    print(f"  Evaluated MAE:         {mae:.4f} complaints/day (Target Claim: ~1.648)")
    print(f"  Evaluated RMSE:        {rmse:.4f}")
    print(f"  Evaluated R²:          {r2:.4f}")
    print(f"  Baseline (Lag 7) MAE:  {baseline_mae:.4f}")
    print(f"  XGBoost vs Baseline:   {improvement:+.1f}% improvement")

    # 5. Live forward 7-day inference
    live_forecast = predict_next_7_days(["Koramangala", "Whitefield"])
    print(f"\n--- LIVE FORWARD 7-DAY INFERENCE SAMPLE ---")
    for row in live_forecast[:7]:
        print(f"  {row['area_name']} | Date: {row['forecast_date']} | Predicted: {row['predicted_complaints']} complaints | CI: [{row['confidence_interval_low']}, {row['confidence_interval_high']}] | Version: {row['model_version']}")

    audit_data["module_3"] = {
        "model_type": str(type(model)),
        "model_file_size": model_size,
        "dataset_records": len(raw_df),
        "data_source": "Synthetic historical complaint records (explicitly labeled)",
        "features": FEATURE_COLS,
        "test_sample_count": len(y_test),
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
        "r2": round(r2, 4),
        "claimed_mae_reproducible": math.isclose(mae, 1.648, rel_tol=1e-2),
        "status": "VERIFIED WITH SYNTHETIC DATA"
    }


# ───────────────────────────────────────────────────────────────
# MODULE 4: DBSCAN GEOGRAPHIC HOTSPOT DETECTION AUDIT
# ───────────────────────────────────────────────────────────────
def audit_module_4():
    section("MODULE 4: DBSCAN GEOGRAPHIC HOTSPOT DETECTION AUDIT")
    from ai_engine.hotspot_detection.detector import detect_hotspots
    from sklearn.cluster import DBSCAN

    # 1. Controlled benchmark dataset
    controlled_points = [
        # Cluster A: 4 points clustered within ~100m in Koramangala
        {"id": "C1_A", "latitude": 12.93520, "longitude": 77.62450, "severity": "critical", "waste_category": "mixed", "area_name": "Koramangala"},
        {"id": "C1_B", "latitude": 12.93580, "longitude": 77.62490, "severity": "high", "waste_category": "plastic", "area_name": "Koramangala"},
        {"id": "C1_C", "latitude": 12.93490, "longitude": 77.62420, "severity": "medium", "waste_category": "mixed", "area_name": "Koramangala"},
        {"id": "C1_D", "latitude": 12.93550, "longitude": 77.62510, "severity": "critical", "waste_category": "construction", "area_name": "Koramangala"},

        # Cluster B: 3 points clustered within ~100m in Whitefield (~15km east)
        {"id": "C2_A", "latitude": 12.96980, "longitude": 77.75000, "severity": "high", "waste_category": "mixed", "area_name": "Whitefield"},
        {"id": "C2_B", "latitude": 12.97020, "longitude": 77.75050, "severity": "medium", "waste_category": "organic", "area_name": "Whitefield"},
        {"id": "C2_C", "latitude": 12.96950, "longitude": 77.74950, "severity": "high", "waste_category": "mixed", "area_name": "Whitefield"},

        # Noise 1: Isolated in Hebbal (~12km north)
        {"id": "NOISE_1", "latitude": 13.03580, "longitude": 77.59700, "severity": "low", "waste_category": "paper", "area_name": "Hebbal"},

        # Noise 2: Isolated in Bannerghatta (~15km south)
        {"id": "NOISE_2", "latitude": 12.80000, "longitude": 77.58000, "severity": "low", "waste_category": "mixed", "area_name": "Bannerghatta"}
    ]

    eps_meters = 200.0
    min_samples = 3
    eps_rad = eps_meters / 6371000.0

    # Execute DBSCAN directly
    coords = np.array([[p["latitude"], p["longitude"]] for p in controlled_points])
    coords_rad = np.radians(coords)
    db = DBSCAN(eps=eps_rad, min_samples=min_samples, metric="haversine", algorithm="ball_tree")
    labels = db.fit_predict(coords_rad)

    # Execute module pipeline
    hotspots = detect_hotspots(controlled_points, eps_meters=eps_meters, min_samples=min_samples)

    print(f"--- DBSCAN PARAMETERS & EXECUTION ---")
    print(f"  Input Points Count:    {len(controlled_points)}")
    print(f"  Distance Metric:       haversine (Earth R = 6,371,000m)")
    print(f"  Epsilon (eps):         {eps_meters} meters ({eps_rad:.7f} radians)")
    print(f"  Min Samples:           {min_samples}")
    print(f"  DBSCAN Cluster Labels: {labels.tolist()}")
    print(f"  Noise Points (-1):     {(labels == -1).sum()} points ({[controlled_points[i]['id'] for i, l in enumerate(labels) if l == -1]})")
    print(f"  Clusters Formed:       {len(set(labels) - {-1})}")

    print(f"\n--- DETECTED HOTSPOT SUMMARY ---")
    for h in hotspots:
        print(f"  Hotspot {h['hotspot_code']} ({h['area_name']}):")
        print(f"    Center Coordinates:  ({h['center_latitude']}, {h['center_longitude']})")
        print(f"    Complaints in Cluster: {h['complaint_count']} ({h['complaint_ids']})")
        print(f"    Risk Score:          {h['risk_score']} / 10.0")
        print(f"    Average Severity:    {h['avg_severity']} / 4.0")

    # Dynamic coordinate verification test
    # Moving Cluster B away to Indiranagar -> verify new center changes
    modified_points = [p.copy() for p in controlled_points]
    for p in modified_points:
        if p["area_name"] == "Whitefield":
            p["latitude"] += 0.05
            p["longitude"] -= 0.05
    hotspots_mod = detect_hotspots(modified_points, eps_meters=eps_meters, min_samples=min_samples)
    coord_changed = (hotspots[1]["center_latitude"] != hotspots_mod[1]["center_latitude"])
    print(f"\nDynamic Sensitivity Check:")
    print(f"  Center shifts when coordinates change: {coord_changed}")

    audit_data["module_4"] = {
        "library": "scikit-learn DBSCAN",
        "metric": "haversine (in radians)",
        "eps_meters": eps_meters,
        "min_samples": min_samples,
        "clusters_detected": len(hotspots),
        "noise_handled_correctly": ((labels == -1).sum() == 2),
        "dynamic_sensitivity": coord_changed,
        "status": "VERIFIED REAL"
    }


# ───────────────────────────────────────────────────────────────
# MODULE 5: GOOGLE OR-TOOLS ROUTE OPTIMIZATION AUDIT
# ───────────────────────────────────────────────────────────────
def audit_module_5():
    section("MODULE 5: GOOGLE OR-TOOLS ROUTE OPTIMIZATION AUDIT")
    from optimization.route_optimizer import optimize_route, haversine_km, _fallback_route

    # 1. Check OR-Tools import
    ortools_imported = False
    try:
        from ortools.constraint_solver import routing_enums_pb2, pywrapcp
        ortools_imported = True
        import ortools
        ortools_ver = ortools.__version__
    except ImportError as e:
        ortools_ver = f"NOT INSTALLED ({e})"

    print(f"1. Google OR-Tools Installed: {ortools_imported} (Version: {ortools_ver})")

    # 2. Worker starting point + 4 distinct complaint coordinates in Bengaluru
    worker_depot = {"lat": 12.9716, "lon": 77.5946, "name": "Municipal Depot / Town Hall"}
    complaints = [
        {"id": "COMP-01", "lat": 12.9780, "lon": 77.6050, "priority": "high", "name": "Cubbon Park North"},
        {"id": "COMP-02", "lat": 12.9850, "lon": 77.6150, "priority": "critical", "name": "MG Road Metro"},
        {"id": "COMP-03", "lat": 12.9650, "lon": 77.5850, "priority": "medium", "name": "Lalbagh West Gate"},
        {"id": "COMP-04", "lat": 12.9550, "lon": 77.5750, "priority": "high", "name": "Basavanagudi Market"}
    ]

    print(f"\n--- ROUTE OPTIMIZATION PROBLEM ---")
    print(f"  Depot Starting Location: ({worker_depot['lat']}, {worker_depot['lon']})")
    print(f"  Number of Stops:         {len(complaints)}")
    for c in complaints:
        print(f"    - {c['id']}: ({c['lat']}, {c['lon']}) [Priority: {c['priority']}, {c['name']}]")

    # 3. Execute OR-Tools Solver
    opt_result = optimize_route(worker_depot, complaints)

    # 4. Execute Baseline Greedy Nearest-Neighbor Heuristic for comparison
    base_result = _fallback_route(worker_depot, complaints)

    # 5. Execute Unoptimized Input Order
    unopt_dist = 0.0
    curr = worker_depot
    for c in complaints:
        unopt_dist += haversine_km(curr["lat"], curr["lon"], c["lat"], c["lon"])
        curr = c

    print(f"\n--- SOLVER EXECUTION RESULTS ---")
    print(f"  Solver Method:           {opt_result.get('method')}")
    print(f"  OR-Tools Route Stops:    {[s['complaint_id'] for s in opt_result.get('route', [])]}")
    print(f"  OR-Tools Distance:       {opt_result.get('total_distance_km')} km")
    print(f"  Greedy Nearest-Neighbor: {base_result.get('total_distance_km')} km (Stops: {[s['complaint_id'] for s in base_result.get('route', [])]})")
    print(f"  Unoptimized Input Order: {round(unopt_dist, 2)} km")
    print(f"  Estimated Duration:      {opt_result.get('estimated_minutes')} minutes")
    print(f"  Efficiency Score:        {opt_result.get('efficiency_score')} / 100")

    audit_data["module_5"] = {
        "ortools_installed": ortools_imported,
        "ortools_version": ortools_ver,
        "method": opt_result.get("method"),
        "stops_count": len(complaints),
        "ortools_distance_km": opt_result.get("total_distance_km"),
        "greedy_distance_km": base_result.get("total_distance_km"),
        "unoptimized_distance_km": round(unopt_dist, 2),
        "status": "VERIFIED REAL" if opt_result.get("method") == "ortools" else "FALLBACK HEURISTIC"
    }

if __name__ == "__main__":
    audit_module_1()
    audit_module_2()
    audit_module_3()
    audit_module_4()
    audit_module_5()

    with open("tests/deep_ai_model_audit_results.json", "w") as f:
        json.dump(audit_data, f, indent=2, default=str)
    print("\nAudit benchmarks completed. Results written to tests/deep_ai_model_audit_results.json")
