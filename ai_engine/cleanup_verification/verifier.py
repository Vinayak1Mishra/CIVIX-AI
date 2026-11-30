"""
CIVIX AI - Computer Vision Cleanup Verification Engine.
Compares original citizen photograph vs municipal worker after-cleaning photograph
using genuine YOLOv8 object detections (filtered to waste-relevant classes only),
relative bounding-box coverage reduction, and multi-condition consistency verification.

ACADEMIC DISCLOSURE:
  - The improvement metric represents estimated 2D bounding-box coverage reduction
    of waste-relevant detected objects, NOT physical waste mass or volume removed.
  - Both images are analyzed with the same YOLOv8n COCO pretrained model, filtered
    to waste-relevant classes only (bottles, cups, food, bags, furniture, etc.).
  - Non-waste objects (people, cars, traffic signs) are excluded from coverage.
  - Final resolution requires mandatory administrative visual approval.
"""
import logging
from typing import Dict
from ai_engine.garbage_detection.inference import detect_garbage

logger = logging.getLogger(__name__)


def calculate_cleanup_improvement(before_area: float, after_area: float) -> float:
    """
    Mathematical Formula:
    Cleanup Improvement (%) = ((Before Area - After Area) / Before Area) * 100
    Safely handles zero baseline and clamps between 0.0% and 100.0%.
    """
    if before_area <= 0.0:
        return 0.0
    improvement = ((before_area - after_area) / before_area) * 100.0
    return round(min(100.0, max(0.0, improvement)), 2)


def verify_cleanup_evidence(
    before_bytes: bytes,
    after_bytes: bytes,
    before_filename: str = "before.jpg",
    after_filename: str = "after.jpg"
) -> Dict:
    """
    Run identical genuine vision inference on both photographs and evaluate cleanliness.

    FILTERING:
    - Only waste-relevant COCO classes are considered for coverage calculation.
    - People, vehicles, traffic signs etc. are explicitly excluded from coverage.

    Outcomes:
        - 'passed': Substantial waste coverage reduction (>= 70%) and minimal residual (< 15%).
        - 'failed': Significant residual waste remains or improvement < 35% or coverage increased.
        - 'manual_review': Borderline, low confidence, zero baseline, or insufficient evidence.
        - 'insufficient_evidence': Both images have zero waste detections with zero coverage.
    """
    before_res = detect_garbage(before_bytes, filename=before_filename)
    after_res = detect_garbage(after_bytes, filename=after_filename)

    # Use WASTE-ONLY coverage (not total coverage which includes people, cars, etc.)
    before_cov = float(before_res.get("coverage_percentage", 0.0))
    after_cov = float(after_res.get("coverage_percentage", 0.0))
    before_count = int(before_res.get("detection_count", 0))
    after_count = int(after_res.get("detection_count", 0))

    # ─── CASE 1: Both images have zero waste detections ───
    if before_count == 0 and after_count == 0:
        # Check if any non-waste objects were detected (scene context)
        before_total = int(before_res.get("total_detection_count", 0))
        after_total = int(after_res.get("total_detection_count", 0))

        if before_total == 0 and after_total == 0:
            recommendation = (
                "No objects detected in either photograph. The model could not identify "
                "any waste-relevant objects in the before or after images. This may indicate "
                "the waste type is not covered by the COCO pretrained classes. "
                "Administrative visual inspection is mandatory."
            )
        else:
            recommendation = (
                "No waste-relevant objects detected in either photograph (only non-waste "
                "objects like people or vehicles were identified). Cannot compute coverage "
                "reduction. Administrative visual inspection is mandatory."
            )

        return _build_result(
            status="insufficient_evidence",
            score=0.0,
            before_cov=before_cov,
            after_cov=after_cov,
            before_count=before_count,
            after_count=after_count,
            before_res=before_res,
            after_res=after_res,
            recommendation=recommendation
        )

    # ─── CASE 2: Zero baseline — no waste in before image, but waste in after ───
    if before_count == 0 and after_count > 0:
        return _build_result(
            status="manual_review",
            score=0.0,
            before_cov=before_cov,
            after_cov=after_cov,
            before_count=before_count,
            after_count=after_count,
            before_res=before_res,
            after_res=after_res,
            recommendation=(
                f"Zero waste baseline in original photograph, but {after_count} waste "
                f"object(s) detected in after-cleaning photo ({after_cov:.1f}% coverage). "
                f"Cannot compute meaningful improvement. This may indicate the original "
                f"waste was not detectable by the COCO pretrained model, or the images "
                f"are mismatched. Administrative visual inspection is mandatory."
            )
        )

    # ─── CASE 3: Waste detected in before image but zero in after ───
    if before_count > 0 and after_count == 0:
        improvement = 100.0
        if before_cov >= 5.0:
            status = "passed"
            recommendation = (
                f"Evidence verified: 100.0% estimated waste coverage reduction. "
                f"Before: {before_count} waste object(s) covering {before_cov:.1f}% of image. "
                f"After: 0 waste objects detected (0.0% coverage). "
                f"Recommended for administrative resolution approval."
            )
        else:
            # Very low initial coverage — might be noise
            status = "manual_review"
            recommendation = (
                f"Before image had only {before_count} waste object(s) with very low "
                f"coverage ({before_cov:.1f}%). After image shows 0 detections. "
                f"Low baseline may produce unreliable results. Administrative review recommended."
            )

        return _build_result(
            status=status,
            score=improvement,
            before_cov=before_cov,
            after_cov=after_cov,
            before_count=before_count,
            after_count=after_count,
            before_res=before_res,
            after_res=after_res,
            recommendation=recommendation
        )

    # ─── CASE 4: Waste coverage INCREASED after cleaning ───
    if after_cov > before_cov:
        return _build_result(
            status="failed",
            score=0.0,
            before_cov=before_cov,
            after_cov=after_cov,
            before_count=before_count,
            after_count=after_count,
            before_res=before_res,
            after_res=after_res,
            recommendation=(
                f"Cleanup rejected: detected waste coverage increased from "
                f"{before_cov:.1f}% ({before_count} objects) to {after_cov:.1f}% "
                f"({after_count} objects). This indicates additional waste appeared or "
                f"cleanup was insufficient. Task returned to sanitation squad."
            )
        )

    # ─── CASE 5: Normal comparison — waste decreased ───
    improvement = calculate_cleanup_improvement(before_cov, after_cov)

    if improvement >= 70.0 and after_cov <= 15.0:
        status = "passed"
        recommendation = (
            f"Evidence verified: {improvement:.1f}% estimated waste coverage reduction. "
            f"Before: {before_count} waste object(s) covering {before_cov:.1f}%. "
            f"After: {after_count} waste object(s) covering {after_cov:.1f}%. "
            f"Recommended for administrative resolution approval."
        )
    elif improvement < 35.0 or after_cov > 35.0:
        status = "failed"
        recommendation = (
            f"Cleanup rejected: substantial waste remains ({after_cov:.1f}% residual "
            f"coverage; only {improvement:.1f}% improvement). "
            f"Task returned to worker for re-cleaning."
        )
    else:
        status = "manual_review"
        recommendation = (
            f"Moderate cleanup detected ({improvement:.1f}% improvement, "
            f"{after_cov:.1f}% residual waste coverage). "
            f"Forwarded for manual administrative review."
        )

    return _build_result(
        status=status,
        score=improvement,
        before_cov=before_cov,
        after_cov=after_cov,
        before_count=before_count,
        after_count=after_count,
        before_res=before_res,
        after_res=after_res,
        recommendation=recommendation
    )


def _build_result(
    status: str,
    score: float,
    before_cov: float,
    after_cov: float,
    before_count: int,
    after_count: int,
    before_res: Dict,
    after_res: Dict,
    recommendation: str
) -> Dict:
    """Build standardized verification result dictionary."""
    return {
        "verification_status": status,
        "improvement_score": score,
        "before_coverage": before_cov,
        "after_coverage": after_cov,
        "before_count": before_count,
        "after_count": after_count,
        "before_dimensions": before_res.get("image_dimensions"),
        "after_dimensions": after_res.get("image_dimensions"),
        "model_name": before_res.get("model_name", "Dual-Pipeline (Fine-Tuned Waste YOLOv8 + COCO Auxiliary)"),
        "model_mode": before_res.get("model_mode", "real"),
        "ai_recommendation": recommendation,
        "metric_type": "Estimated 2D waste bounding-box coverage reduction (Dual-Pipeline Vision)",
        "disclaimer": (
            "This metric measures the reduction in 2D image bounding-box coverage of "
            "waste-relevant classes. It does not measure physical waste mass or volume. "
            "Non-waste objects (people, vehicles, signs) are excluded via containment filtering. "
            "Administrative visual approval is mandatory for resolution."
        ),
        "admin_approval_mandatory": True,
        "before_analysis": before_res,
        "after_analysis": after_res
    }
