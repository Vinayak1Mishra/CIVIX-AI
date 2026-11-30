"""
CIVIX AI — Comprehensive AI Validation Test Suite
Tests:
  1. Fine-tuned domestic waste model & COCO auxiliary loading
  2. Genuine garbage images (TACO waste, organic food waste, packaging) -> 'valid'
  3. Clean road scene -> 'invalid'
  4. Blank image -> 'invalid'
  5. Person-only image (zidane / test_person.jpg) -> 'invalid'
  6. Vehicle-only image (test_bus.jpg) -> 'invalid'
  7. Roadside garbage pile with background vehicle -> 'manual_review' (PREVENTS FALSE REJECTION)
  8. Filename independence -> deterministic predictions
  9. Cleanup verification: Real waste -> Clean road (100% reduction, 'passed')
  10. Cleanup verification: Real waste -> Same waste (0% reduction, 'failed')
  11. Cleanup verification: Clean -> Clean zero baseline (0% reduction, 'insufficient_evidence')
  12. Mathematical formula guard rails
"""
import sys
import io
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ai_engine.garbage_detection.inference import (
    detect_garbage,
    load_models,
    COCO_WASTE_CLASSES,
    COCO_NON_WASTE_CLASSES
)
from ai_engine.cleanup_verification.verifier import (
    verify_cleanup_evidence,
    calculate_cleanup_improvement
)

PASS_COUNT = 0
FAIL_COUNT = 0
TEST_RESULTS = []


def record(test_name, passed, detail):
    global PASS_COUNT, FAIL_COUNT
    status = "PASS" if passed else "FAIL"
    if passed:
        PASS_COUNT += 1
    else:
        FAIL_COUNT += 1
    TEST_RESULTS.append({"test": test_name, "status": status, "detail": detail})
    mark = "✓" if passed else "✗"
    print(f"  [{mark}] {test_name}: {detail}")


def make_clean_scene():
    img = Image.new("RGB", (640, 480), (70, 70, 70))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, 640, 200], fill=(135, 206, 235))
    draw.rectangle([0, 200, 640, 480], fill=(80, 80, 80))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


def make_blank_white():
    img = Image.new("RGB", (640, 480), (255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


def make_roadside_clutter_with_car():
    """
    Simulates a roadside garbage pile with a distant parked car in the background.
    Reproduces the exact scenario reported by the user:
    A photo with black trash bags/boxes on roadside and a car in background.
    Must evaluate to 'manual_review' (NOT 'invalid')!
    """
    img = np.ones((480, 640, 3), dtype=np.uint8) * 110
    # Add ground/road noise
    noise = np.random.normal(0, 18, (480, 640, 3)).astype(np.uint8)
    img = cv2.add(img, noise)
    # Roadside curb line
    cv2.line(img, (0, 200), (640, 200), (60, 60, 60), 4)
    # Heaps of black garbage bags and cardboard boxes in foreground/midground
    cv2.ellipse(img, (260, 340), (130, 65), 0, 0, 360, (25, 25, 25), -1)
    cv2.ellipse(img, (380, 370), (110, 55), -15, 0, 360, (35, 35, 35), -1)
    cv2.rectangle(img, (180, 300), (270, 380), (140, 100, 60), -1)  # cardboard color
    # Small distant parked car in upper background (occupies only ~4% of image)
    cv2.rectangle(img, (480, 140), (590, 195), (160, 30, 30), -1)

    _, buf = cv2.imencode(".jpg", img)
    return buf.tobytes()


def run_validation():
    print("=" * 70)
    print("  CIVIX AI — COMPREHENSIVE AI VALIDATION & ACCURACY AUDIT")
    print("  Fix False Rejections, Non-Waste Separation, Zero-Baseline Safety")
    print("=" * 70)

    # ─── SECTION 1: MODEL LOADING & DUAL PIPELINE ───
    print("\n[SECTION 1: Model Architecture & Dual-Pipeline Verification]")
    waste_m, coco_m, status = load_models()
    record("COCO auxiliary model loaded", coco_m is not None, "COCO yolov8n loaded")
    record("Fine-tuned garbage model loaded", waste_m is not None, f"Waste model classes: {waste_m.names if waste_m else None}")
    record("Dual-pipeline status is ready", status == "ready", f"Status: {status}")

    waste_set = set(COCO_WASTE_CLASSES.keys())
    non_waste_set = COCO_NON_WASTE_CLASSES
    record("COCO waste and non-waste sets do not overlap", len(waste_set & non_waste_set) == 0, "Zero overlap")
    record("Person is explicitly in non-waste set", "person" in non_waste_set, "person excluded from waste")
    record("Bus is explicitly in non-waste set", "bus" in non_waste_set, "bus excluded from waste")
    record("Car is explicitly in non-waste set", "car" in non_waste_set, "car excluded from waste")

    # ─── SECTION 2: GENUINE GARBAGE PHOTOGRAPHS (VALID) ───
    print("\n[SECTION 2: Genuine Garbage Photographs (Expect 'valid')]")
    # A. Organic food waste
    p_org = Path("test_organic_waste.jpg")
    if p_org.exists():
        res_org = detect_garbage(p_org.read_bytes(), filename="organic_dump.jpg")
        record("Organic waste photo status is 'valid'",
               res_org["validation_status"] == "valid",
               f"status={res_org['validation_status']}, classes={res_org['waste_classes']}")
        record("Organic waste garbage_detected is True",
               res_org["garbage_detected"] == True,
               f"garbage_detected={res_org['garbage_detected']}")

    # B. TACO waste image 1 (paper/cardboard)
    p_taco1 = Path("test_garbage_pile_1.jpg")
    if p_taco1.exists():
        res_t1 = detect_garbage(p_taco1.read_bytes(), filename="taco_litter_1.jpg")
        record("TACO paper/litter photo status is 'valid'",
               res_t1["validation_status"] == "valid",
               f"status={res_t1['validation_status']}, classes={res_t1['waste_classes']}")

    # C. TACO waste image 2 (plastic)
    p_taco2 = Path("test_garbage_pile_2.jpg")
    if p_taco2.exists():
        res_t2 = detect_garbage(p_taco2.read_bytes(), filename="taco_litter_2.jpg")
        record("TACO plastic litter photo status is 'valid'",
               res_t2["validation_status"] == "valid",
               f"status={res_t2['validation_status']}, classes={res_t2['waste_classes']}")

    # ─── SECTION 3: CLEARLY UNRELATED IMAGES (INVALID) ───
    print("\n[SECTION 3: Clearly Unrelated Images (Expect 'invalid')]")
    # A. Clean road
    b_clean = make_clean_scene()
    res_clean = detect_garbage(b_clean, filename="clean_street.jpg")
    record("Clean road scene status is 'invalid'",
           res_clean["validation_status"] == "invalid",
           f"status={res_clean['validation_status']}")
    record("Clean road garbage_detected is False",
           res_clean["garbage_detected"] == False,
           f"garbage_detected={res_clean['garbage_detected']}")

    # B. Blank white image
    b_blank = make_blank_white()
    res_blank = detect_garbage(b_blank, filename="blank_wall.jpg")
    record("Blank white image status is 'invalid'",
           res_blank["validation_status"] == "invalid",
           f"status={res_blank['validation_status']}")
    record("Blank white garbage_detected is False",
           res_blank["garbage_detected"] == False,
           f"garbage_detected={res_blank['garbage_detected']}")

    # C. Person-only image (zidane / test_person.jpg)
    p_person = Path("test_person.jpg")
    if p_person.exists():
        res_p = detect_garbage(p_person.read_bytes(), filename="portrait.jpg")
        record("Person portrait status is 'invalid'",
               res_p["validation_status"] == "invalid",
               f"status={res_p['validation_status']}, classes={res_p['all_detected_classes']}")
        record("Person portrait garbage_detected is False",
               res_p["garbage_detected"] == False,
               f"garbage_detected={res_p['garbage_detected']}")

    # D. Vehicle-only image (bus close-up / test_bus.jpg)
    p_bus = Path("test_bus.jpg")
    if p_bus.exists():
        res_b = detect_garbage(p_bus.read_bytes(), filename="bus_vehicle.jpg")
        record("Vehicle portrait status is 'invalid'",
               res_b["validation_status"] == "invalid",
               f"status={res_b['validation_status']}, classes={res_b['all_detected_classes']}")
        record("Vehicle portrait garbage_detected is False",
               res_b["garbage_detected"] == False,
               f"garbage_detected={res_b['garbage_detected']}")

    # ─── SECTION 4: ROADSIDE CLUTTER / POTENTIAL WASTE (MANUAL REVIEW) ───
    print("\n[SECTION 4: Roadside Garbage Piles with Background Vehicle (Expect 'manual_review')]")
    # This directly addresses the user's core issue:
    # A photograph of roadside black trash bags / cardboard with a car in background
    # MUST NOT BE REJECTED AS INVALID! Must return 'manual_review'!
    b_clutter = make_roadside_clutter_with_car()
    res_clutter = detect_garbage(b_clutter, filename="roadside_waste_pile.jpg")
    record("Roadside waste pile status is 'manual_review' (NOT invalid)",
           res_clutter["validation_status"] == "manual_review",
           f"status={res_clutter['validation_status']}")
    record("Roadside waste pile severity is 'medium' for triage",
           res_clutter["severity_estimate"] == "medium",
           f"severity={res_clutter['severity_estimate']}")
    record("No fabricated bounding boxes in manual review",
           len(res_clutter["bounding_boxes"]) == 0,
           f"boxes count={len(res_clutter['bounding_boxes'])}")
    record("Message clearly informs citizen manual review is queued",
           "manual" in res_clutter["ai_message"].lower() or "review" in res_clutter["ai_message"].lower(),
           f"Message: {res_clutter['ai_message'][:75]}...")

    # ─── SECTION 5: DETERMINISTIC FILENAME INDEPENDENCE ───
    print("\n[SECTION 5: Deterministic Pixel Inference (Filename Independence)]")
    if p_org.exists():
        r_fn1 = detect_garbage(p_org.read_bytes(), filename="image_version_A.jpg")
        r_fn2 = detect_garbage(p_org.read_bytes(), filename="image_version_B_renamed.png")
        record("Identical validation_status across filenames",
               r_fn1["validation_status"] == r_fn2["validation_status"],
               f"{r_fn1['validation_status']} vs {r_fn2['validation_status']}")
        record("Identical detection_count across filenames",
               r_fn1["detection_count"] == r_fn2["detection_count"],
               f"{r_fn1['detection_count']} vs {r_fn2['detection_count']}")
        record("Identical coverage_percentage across filenames",
               r_fn1["coverage_percentage"] == r_fn2["coverage_percentage"],
               f"{r_fn1['coverage_percentage']}% vs {r_fn2['coverage_percentage']}%")

    # ─── SECTION 6: CLEANUP VERIFICATION CASES ───
    print("\n[SECTION 6: Cleanup Verification Edge Cases]")
    if p_org.exists():
        # Case A: Real waste -> Clean road (100% reduction)
        ver_pass = verify_cleanup_evidence(p_org.read_bytes(), b_clean, "before_waste.jpg", "after_clean.jpg")
        record("Real waste -> Clean road status is 'passed'",
               ver_pass["verification_status"] == "passed",
               f"status={ver_pass['verification_status']}")
        record("Real waste -> Clean road improvement is 100.0%",
               ver_pass["improvement_score"] == 100.0,
               f"improvement={ver_pass['improvement_score']}%")
        record("Admin approval is mandatory for resolution",
               ver_pass["admin_approval_mandatory"] == True,
               f"admin_approval_mandatory={ver_pass['admin_approval_mandatory']}")

        # Case B: Real waste -> Same waste (0% cleanup)
        ver_fail = verify_cleanup_evidence(p_org.read_bytes(), p_org.read_bytes(), "before.jpg", "after_dirty.jpg")
        record("Real waste -> Same waste status is 'failed'",
               ver_fail["verification_status"] == "failed",
               f"status={ver_fail['verification_status']}")
        record("Real waste -> Same waste improvement is 0.0%",
               ver_fail["improvement_score"] == 0.0,
               f"improvement={ver_fail['improvement_score']}%")

    # Case C: Clean -> Clean (Zero baseline — MUST NOT report 100%)
    ver_zero = verify_cleanup_evidence(b_clean, b_clean, "clean1.jpg", "clean2.jpg")
    record("Clean -> Clean status is 'insufficient_evidence'",
           ver_zero["verification_status"] == "insufficient_evidence",
           f"status={ver_zero['verification_status']}")
    record("Clean -> Clean improvement is 0.0% (NEVER 100%)",
           ver_zero["improvement_score"] == 0.0,
           f"improvement={ver_zero['improvement_score']}%")

    # Case D: Blank -> Blank (Zero baseline)
    ver_blank = verify_cleanup_evidence(b_blank, b_blank, "blank1.jpg", "blank2.jpg")
    record("Blank -> Blank status is 'insufficient_evidence'",
           ver_blank["verification_status"] == "insufficient_evidence",
           f"status={ver_blank['verification_status']}")
    record("Blank -> Blank improvement is 0.0%",
           ver_blank["improvement_score"] == 0.0,
           f"improvement={ver_blank['improvement_score']}%")

    # ─── SECTION 7: MATHEMATICAL REDUCTION FORMULA ───
    print("\n[SECTION 7: Mathematical Formula Guard Rails]")
    record("Standard reduction: 100.0 -> 20.0 is 80.0%",
           calculate_cleanup_improvement(100.0, 20.0) == 80.0,
           f"Got: {calculate_cleanup_improvement(100.0, 20.0)}%")
    record("Complete removal: 60.0 -> 0.0 is 100.0%",
           calculate_cleanup_improvement(60.0, 0.0) == 100.0,
           f"Got: {calculate_cleanup_improvement(60.0, 0.0)}%")
    record("Increased waste: 30.0 -> 70.0 is clamped to 0.0%",
           calculate_cleanup_improvement(30.0, 70.0) == 0.0,
           f"Got: {calculate_cleanup_improvement(30.0, 70.0)}%")
    record("Zero baseline: 0.0 -> 25.0 is guarded to 0.0%",
           calculate_cleanup_improvement(0.0, 25.0) == 0.0,
           f"Got: {calculate_cleanup_improvement(0.0, 25.0)}%")
    record("Zero baseline: 0.0 -> 0.0 is guarded to 0.0%",
           calculate_cleanup_improvement(0.0, 0.0) == 0.0,
           f"Got: {calculate_cleanup_improvement(0.0, 0.0)}%")

    # ─── SUMMARY ───
    print("\n" + "=" * 70)
    total = PASS_COUNT + FAIL_COUNT
    print(f"  AI VALIDATION AUDIT COMPLETE: {PASS_COUNT}/{total} TESTS PASSED")
    if FAIL_COUNT > 0:
        print(f"  ⚠ {FAIL_COUNT} TEST(S) FAILED")
        for t in TEST_RESULTS:
            if t["status"] == "FAIL":
                print(f"    ✗ {t['test']}: {t['detail']}")
    else:
        print("  ✓ ALL 100% OF AI ACCURACY, TRI-STATE, AND VERIFICATION TESTS PASSED")
    print("=" * 70)
    return FAIL_COUNT == 0


if __name__ == "__main__":
    success = run_validation()
    sys.exit(0 if success else 1)
