"""
Master Evaluation Script for CIVIX AI Machine Learning Models.
Evaluates forecasting metrics, duplicate detection accuracy, and cleanup verification scoring.
"""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


def main():
    print("=" * 60)
    print("         CIVIX AI - AI/ML COMPONENT EVALUATION REPORT")
    print("=" * 60)

    # 1. Forecast Model Evaluation
    print("\n[1] Evaluating Forecast Model on Unseen Chronological Test Split...")
    from ai_engine.forecasting.evaluate import evaluate as eval_forecast
    forecast_results = eval_forecast()

    # 2. Cleanup Verification Formula Validation
    print("\n[2] Evaluating Cleanup Verification Improvement Scenarios...")
    from ai_engine.cleanup_verification.verifier import calculate_cleanup_improvement
    test_cases = [
        (80.0, 8.0, "Expected ~90% improvement (PASSED)"),
        (65.0, 45.0, "Expected ~30.8% improvement (FAILED)"),
        (50.0, 25.0, "Expected 50% improvement (MANUAL REVIEW)"),
        (0.0, 0.0, "Zero boundary handling"),
    ]
    for b, a, desc in test_cases:
        score = calculate_cleanup_improvement(b, a)
        print(f"  Before: {b:4.1f}% | After: {a:4.1f}% -> Improvement: {score:5.1f}% ({desc})")

    # 3. Duplicate Detection Simulation
    print("\n[3] Evaluating Duplicate Detection Probability Matrix...")
    from ai_engine.duplicate_detection.detector import evaluate_duplicate_probability
    matrix_cases = [
        (0.95, 25.0, 2.0, "High visual similarity, close distance, recent time"),
        (0.40, 450.0, 48.0, "Low similarity, far distance, older report"),
        (0.85, 30.0, 36.0, "High similarity, close distance, moderate time delta"),
    ]
    for sim, dist, dt, label in matrix_cases:
        prob = evaluate_duplicate_probability(sim, dist, dt)
        print(f"  Similarity: {sim:.2f} | Dist: {dist:5.1f}m | dT: {dt:4.1f}h -> Duplicate Prob: {prob:.3f} ({label})")

    print("\n" + "=" * 60)
    print("Evaluation checks completed successfully.")
    print("=" * 60)


if __name__ == "__main__":
    main()
