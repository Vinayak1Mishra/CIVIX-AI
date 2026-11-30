"""
Test script for upgraded genuine image-based YOLOv8 inference and cleanup verification.
"""
import sys
import io
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ai_engine.garbage_detection.inference import detect_garbage, load_model
from ai_engine.cleanup_verification.verifier import verify_cleanup_evidence

def make_scene_with_bottles():
    # 640x480 image with drawing that simulates objects or download real bus/bottle image
    # We already have test_bus.jpg on disk with 6 real COCO objects!
    if Path("test_bus.jpg").exists():
        with open("test_bus.jpg", "rb") as f:
            return f.read()
    # Otherwise generate an image
    img = Image.new("RGB", (640, 480), (120, 120, 120))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()

def make_clean_scene():
    # Pure clean asphalt / green grass
    img = Image.new("RGB", (640, 480), (70, 70, 70))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, 640, 200], fill=(135, 206, 235)) # blue sky
    draw.rectangle([0, 200, 640, 480], fill=(80, 80, 80))  # clean road
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()

def make_blank_white():
    img = Image.new("RGB", (640, 480), (255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()

def run_tests():
    print("=" * 60)
    print("TESTING UPGRADED GENUINE COMPUTER VISION PIPELINE")
    print("=" * 60)

    # Check model loading
    m, status, name = load_model()
    print(f"Model Loaded: {name} (Status: {status})")

    # 1. Image with objects (test_bus.jpg)
    img_objects = make_scene_with_bottles()
    res1_a = detect_garbage(img_objects, filename="scene_test_original.jpg")
    res1_b = detect_garbage(img_objects, filename="completely_renamed_copy.png")

    print("\n--- TEST 1: Image with Objects (Inference on actual pixels) ---")
    print(f"  Detected Objects: {res1_a['waste_classes']}")
    print(f"  Detection Count:  {res1_a['detection_count']}")
    print(f"  Confidence:       {res1_a['confidence_score']}")
    print(f"  Coverage:         {res1_a['coverage_percentage']}%")
    print(f"  Model Name:       {res1_a['model_name']}")
    print(f"  Model Mode:       {res1_a['model_mode']}")
    print(f"  AI Message:       {res1_a['ai_message']}")

    # Check filename independence
    filename_independent = (
        res1_a['detection_count'] == res1_b['detection_count'] and
        res1_a['waste_classes'] == res1_b['waste_classes'] and
        res1_a['coverage_percentage'] == res1_b['coverage_percentage']
    )
    print(f"  Filename Independence Verified: {filename_independent}")

    # 2. Clean Road Scene
    img_clean = make_clean_scene()
    res_clean = detect_garbage(img_clean, filename="clean_street.jpg")
    print("\n--- TEST 2: Clean Road Scene (No objects) ---")
    print(f"  Garbage Detected: {res_clean['garbage_detected']}")
    print(f"  Detection Count:  {res_clean['detection_count']}")
    print(f"  Classes:          {res_clean['waste_classes']}")
    print(f"  Coverage:         {res_clean['coverage_percentage']}%")
    print(f"  Validation Status:{res_clean['validation_status']}")

    # 3. Blank White Scene
    img_white = make_blank_white()
    res_white = detect_garbage(img_white, filename="white_wall.jpg")
    print("\n--- TEST 3: Blank White Image ---")
    print(f"  Garbage Detected: {res_white['garbage_detected']}")
    print(f"  Detection Count:  {res_white['detection_count']}")
    print(f"  Validation Status:{res_white['validation_status']}")

    # 4. Before and After Cleanup Verification
    print("\n--- TEST 4: Real Cleanup Verification (Before vs After) ---")
    # Case A: Before has objects, After is clean road
    ver_clean = verify_cleanup_evidence(img_objects, img_clean, "before_dump.jpg", "after_cleaned.jpg")
    print(f"Case A (Objects -> Clean):")
    print(f"  Status:             {ver_clean['verification_status']}")
    print(f"  Improvement:        {ver_clean['improvement_score']}%")
    print(f"  Before Coverage:    {ver_clean['before_coverage']}% ({ver_clean['before_count']} objects)")
    print(f"  After Coverage:     {ver_clean['after_coverage']}% ({ver_clean['after_count']} objects)")
    print(f"  Recommendation:     {ver_clean['ai_recommendation']}")
    print(f"  Mandatory Approval: {ver_clean['admin_approval_mandatory']}")

    # Case B: Before has objects, After is SAME image with objects (0% cleanup)
    ver_same = verify_cleanup_evidence(img_objects, img_objects, "before.jpg", "after_dirty.jpg")
    print(f"\nCase B (Objects -> Still Dirty):")
    print(f"  Status:             {ver_same['verification_status']}")
    print(f"  Improvement:        {ver_same['improvement_score']}%")
    print(f"  Recommendation:     {ver_same['ai_recommendation']}")

    # Case C: Clean road before -> Clean road after
    ver_both_clean = verify_cleanup_evidence(img_clean, img_clean, "clean1.jpg", "clean2.jpg")
    print(f"\nCase C (Clean -> Clean):")
    print(f"  Status:             {ver_both_clean['verification_status']}")
    print(f"  Improvement:        {ver_both_clean['improvement_score']}%")
    print(f"  Recommendation:     {ver_both_clean['ai_recommendation']}")

if __name__ == "__main__":
    run_tests()
