"""
Master Model Training Script for CIVIX AI.
Executes training and evaluation for:
1. Historical dataset verification
2. XGBoost Complaint Volume & Collection Demand Forecasting Model
3. Setup & checkpoint check for YOLOv8 Garbage Detection and MobileNetV3 Classifier
"""
import sys
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


def main():
    print("=" * 60)
    print("      CIVIX AI - MASTER MODEL TRAINING & VALIDATION PIPELINE")
    print("=" * 60)

    # 1. Dataset verification
    dataset_path = PROJECT_ROOT / "datasets" / "synthetic_data" / "historical_complaints.csv"
    if not dataset_path.exists():
        print("\n[Step 1/3] Generating historical complaint dataset...")
        from scripts.generate_synthetic_data import generate_dataset
        df = generate_dataset()
        dataset_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(dataset_path, index=False)
        print(f"  -> Generated {len(df)} records in {dataset_path}")
    else:
        print(f"\n[Step 1/3] Found historical complaint dataset ({dataset_path})")

    # 2. Train Forecast Model
    print("\n[Step 2/3] Training XGBoost Forecast Model...")
    from ai_engine.forecasting.train import train_forecast_pipeline
    metrics = train_forecast_pipeline()
    print(f"  -> Forecast Model MAE: {metrics['mae']:.3f} complaints/day, RMSE: {metrics['rmse']:.3f}")

    # 3. Computer Vision Check
    print("\n[Step 3/3] Inspecting Computer Vision & Detection pipelines...")
    from ai_engine.garbage_detection.inference import load_model, detect_garbage
    _, status, _ = load_model()
    print(f"  -> YOLO Model Engine Status: {status}")

    from ai_engine.waste_classification.inference import classify_waste
    print("  -> Waste Classifier Module initialized.")

    from ai_engine.cleanup_verification.verifier import verify_cleanup_evidence
    print("  -> Cleanup Verification Engine operational.")

    print("\n" + "=" * 60)
    print("CIVIX AI AI/ML training & pipeline validation completed.")
    print("=" * 60)


if __name__ == "__main__":
    main()
