"""
M2 — VLM Extraction (Groq Vision)
Extracts handwritten text and diagram descriptions from answer sheet images.
Uses Groq's Llama Vision model for free, reliable handwriting recognition.
"""

import os
import json
import re
import base64
from groq import Groq


def get_groq_client():
    """Get configured Groq client."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key or api_key == "your_groq_api_key_here":
        raise ValueError(
            "GROQ_API_KEY not set. Please add your Groq API key to the .env file.\n"
            "Get a free key at: https://console.groq.com"
        )
    return Groq(api_key=api_key)


def extract_text(image_path):
    """
    Extract handwritten text and diagrams from an answer sheet image.

    Args:
        image_path: Path to the uploaded image file

    Returns:
        dict: {
            "extracted_text": str,
            "diagram_description": str,
            "confidence_score": int (0-100),
            "uncertain_words": list[str]
        }
    """
    client = get_groq_client()

    # Read and encode image to base64
    with open(image_path, "rb") as f:
        image_data = base64.b64encode(f.read()).decode("utf-8")

    # Determine mime type
    ext = image_path.lower().rsplit(".", 1)[-1]
    mime_map = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png",
                "webp": "image/webp", "bmp": "image/bmp"}
    mime_type = mime_map.get(ext, "image/jpeg")

    prompt = """You are a handwritten exam answer extraction assistant. 
Analyze the attached answer sheet image carefully and perform the following tasks:

1. **Transcribe** all handwritten text exactly as written, preserving the student's original wording.
2. **Describe** any diagrams, charts, or drawings in detailed natural language.
3. **Identify** any words you are uncertain about — mark them as [UNCERTAIN: best_guess].
4. **Rate** your overall confidence in the transcription accuracy from 0 to 100.

Confidence scoring guide:
- 90-100: Very clear handwriting, almost certain of every word
- 75-89: Mostly clear, a few ambiguous characters
- 60-74: Somewhat difficult, several uncertain words
- 40-59: Hard to read, many uncertain words
- 0-39: Very poor quality, mostly guessing

You MUST respond with ONLY valid JSON in this exact format (no markdown, no extra text):
{
    "extracted_text": "full transcribed text here",
    "diagram_description": "description of any diagrams or 'No diagrams found'",
    "confidence_score": 85,
    "uncertain_words": ["word1", "word2"]
}"""

    try:
        response = client.chat.completions.create(
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{mime_type};base64,{image_data}"
                            }
                        }
                    ]
                }
            ],
            temperature=0.1,
            max_tokens=4000
        )

        response_text = response.choices[0].message.content.strip()

        # Try to extract JSON from the response
        # Handle cases where model wraps JSON in markdown code blocks
        json_match = re.search(r'```(?:json)?\s*([\s\S]*?)```', response_text)
        if json_match:
            response_text = json_match.group(1).strip()

        # Try to find JSON object
        obj_match = re.search(r'\{[\s\S]*\}', response_text)
        if obj_match:
            response_text = obj_match.group(0)

        result = json.loads(response_text)

        # Validate and ensure all required fields
        required_fields = ["extracted_text", "diagram_description", "confidence_score", "uncertain_words"]
        for field in required_fields:
            if field not in result:
                if field == "extracted_text":
                    result[field] = response_text
                elif field == "diagram_description":
                    result[field] = "No diagrams found"
                elif field == "confidence_score":
                    result[field] = 70
                elif field == "uncertain_words":
                    result[field] = []

        # Ensure confidence score is an integer in range
        result["confidence_score"] = max(0, min(100, int(result["confidence_score"])))

        return result

    except json.JSONDecodeError:
        # If model doesn't return valid JSON, wrap the raw text
        return {
            "extracted_text": response_text if 'response_text' in dir() else "Extraction failed",
            "diagram_description": "No diagrams found",
            "confidence_score": 60,
            "uncertain_words": []
        }

    except Exception as e:
        raise RuntimeError(f"Groq Vision API error: {str(e)}")
