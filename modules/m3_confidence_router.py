"""
M3 — Confidence Router
Routes extraction results based on VLM confidence score.
Three-tier routing: auto_proceed / verify / reupload
"""


def route_by_confidence(extraction_result):
    """
    Route the VLM extraction result based on confidence score.

    Args:
        extraction_result: dict from M2 with confidence_score field

    Returns:
        dict: {
            "status": "auto_proceed" | "verify" | "reupload",
            "extraction": dict (the extraction result, possibly with flags),
            "message": str
        }
    """
    confidence = extraction_result.get("confidence_score", 0)
    uncertain_words = extraction_result.get("uncertain_words", [])

    if confidence >= 85:
        return {
            "status": "auto_proceed",
            "extraction": extraction_result,
            "message": f"High confidence ({confidence}%). Proceeding to evaluation.",
            "confidence": confidence
        }

    elif confidence >= 60:
        return {
            "status": "verify",
            "extraction": extraction_result,
            "uncertain_words": uncertain_words,
            "message": f"Medium confidence ({confidence}%). Please verify the extracted text.",
            "confidence": confidence
        }

    else:
        return {
            "status": "reupload",
            "extraction": extraction_result,
            "message": f"Low confidence ({confidence}%). The image quality is insufficient for reliable extraction. Please re-upload a clearer photograph.",
            "confidence": confidence
        }


def update_extraction_text(extraction_result, corrected_text):
    """
    Update the extraction result with human-corrected text.

    Args:
        extraction_result: Original extraction dict
        corrected_text: Human-corrected text string

    Returns:
        dict: Updated extraction result with boosted confidence
    """
    updated = extraction_result.copy()
    updated["extracted_text"] = corrected_text
    updated["confidence_score"] = 95  # Human verified = high confidence
    updated["uncertain_words"] = []
    updated["human_verified"] = True
    return updated
