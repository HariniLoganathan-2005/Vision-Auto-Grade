"""
M1 — Image Quality Check
Verifies uploaded image is clear enough for VLM extraction.
Uses OpenCV for blur, brightness, and contrast detection.
Supports multi-page quality checking.
"""

import cv2
import numpy as np


def check_quality(image_path):
    """
    Run 3 quality checks on a single uploaded image.

    Returns:
        dict: {"status": "pass"} or {"status": "fail", "reason": "...", "details": {...}}
    """
    # Read image
    image = cv2.imread(image_path)
    if image is None:
        return {
            "status": "fail",
            "reason": "invalid_image",
            "details": {"message": "Could not read the image file. Please upload a valid image."}
        }

    # Convert to grayscale for analysis
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    # --- Check 1: Blur Detection ---
    # Laplacian variance — higher = sharper
    laplacian = cv2.Laplacian(gray, cv2.CV_64F)
    blur_score = laplacian.var()
    BLUR_THRESHOLD = 30

    if blur_score < BLUR_THRESHOLD:
        return {
            "status": "fail",
            "reason": "blurry",
            "details": {
                "message": "Image is too blurry. Please take a clearer photograph.",
                "blur_score": round(blur_score, 2),
                "threshold": BLUR_THRESHOLD
            }
        }

    # --- Check 2: Brightness Check ---
    mean_brightness = np.mean(gray)
    MIN_BRIGHTNESS = 15
    MAX_BRIGHTNESS = 245

    if mean_brightness < MIN_BRIGHTNESS:
        return {
            "status": "fail",
            "reason": "too_dark",
            "details": {
                "message": "Image is too dark. Please ensure adequate lighting.",
                "brightness": round(float(mean_brightness), 2),
                "acceptable_range": f"{MIN_BRIGHTNESS}-{MAX_BRIGHTNESS}"
            }
        }

    if mean_brightness > MAX_BRIGHTNESS:
        return {
            "status": "fail",
            "reason": "too_bright",
            "details": {
                "message": "Image is too bright or washed out. Please reduce exposure.",
                "brightness": round(float(mean_brightness), 2),
                "acceptable_range": f"{MIN_BRIGHTNESS}-{MAX_BRIGHTNESS}"
            }
        }

    # --- Check 3: Contrast Check ---
    contrast = np.std(gray)
    MIN_CONTRAST = 10

    if contrast < MIN_CONTRAST:
        return {
            "status": "fail",
            "reason": "low_contrast",
            "details": {
                "message": "Image has low contrast. Text may not be readable.",
                "contrast": round(float(contrast), 2),
                "threshold": MIN_CONTRAST
            }
        }

    # All checks passed
    return {
        "status": "pass",
        "details": {
            "blur_score": round(blur_score, 2),
            "brightness": round(float(mean_brightness), 2),
            "contrast": round(float(contrast), 2)
        }
    }


def check_quality_multi(image_paths):
    """
    Run quality checks on multiple page images.
    Fails if ANY page fails quality check.

    Args:
        image_paths: List of image file paths

    Returns:
        dict: {"status": "pass"} or {"status": "fail", "details": {"message": "...", "page": int}}
    """
    for i, path in enumerate(image_paths):
        result = check_quality(path)
        if result["status"] == "fail":
            page_num = i + 1
            original_message = result["details"].get("message", "Quality check failed.")
            result["details"]["message"] = f"Page {page_num}: {original_message}"
            result["details"]["page"] = page_num
            return result

    return {
        "status": "pass",
        "details": {
            "pages_checked": len(image_paths),
            "message": f"All {len(image_paths)} page(s) passed quality checks."
        }
    }
