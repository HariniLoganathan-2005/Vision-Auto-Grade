"""
M2 — VLM Extraction (Groq Vision)
Extracts handwritten text and diagram descriptions from answer sheet images.
Uses Groq's Llama Vision model for free, reliable handwriting recognition.
Supports multi-page extraction and question-aware text splitting.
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
    Extract handwritten text and diagrams from a single answer sheet image.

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
2. **Preserve question numbers** — if the student wrote question numbers (like 1a, 1b, 2a, Q1, etc.), keep them clearly marked in the transcription.
3. **Describe** any diagrams, charts, or drawings in detailed natural language.
4. **Identify** any words you are uncertain about — mark them as [UNCERTAIN: best_guess].
5. **Rate** your overall confidence in the transcription accuracy from 0 to 100.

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


def extract_text_multi(image_paths):
    """
    Extract handwritten text from multiple page images and combine results.

    Args:
        image_paths: List of image file paths (one per page)

    Returns:
        dict: Combined extraction result with same structure as extract_text()
    """
    if len(image_paths) == 1:
        return extract_text(image_paths[0])

    all_texts = []
    all_diagrams = []
    all_uncertain = []
    confidence_scores = []

    for i, path in enumerate(image_paths):
        page_result = extract_text(path)
        page_num = i + 1

        # Add page marker to text
        page_text = f"--- Page {page_num} ---\n{page_result['extracted_text']}"
        all_texts.append(page_text)

        if page_result["diagram_description"] != "No diagrams found":
            all_diagrams.append(f"Page {page_num}: {page_result['diagram_description']}")

        all_uncertain.extend(page_result.get("uncertain_words", []))
        confidence_scores.append(page_result.get("confidence_score", 70))

    # Combine all results
    combined_text = "\n\n".join(all_texts)
    combined_diagrams = "\n".join(all_diagrams) if all_diagrams else "No diagrams found"
    avg_confidence = round(sum(confidence_scores) / len(confidence_scores)) if confidence_scores else 70

    return {
        "extracted_text": combined_text,
        "diagram_description": combined_diagrams,
        "confidence_score": avg_confidence,
        "uncertain_words": all_uncertain,
        "page_count": len(image_paths)
    }


def split_by_questions(full_text, question_numbers):
    """
    Use LLM to intelligently split the extracted text into per-question answers.
    Handles reordered questions — students may answer in any order.

    Args:
        full_text: The full concatenated extracted text
        question_numbers: List of question labels from the rubric (e.g., ["1a", "1b", "2a"])

    Returns:
        dict: Mapping of question_no -> student's answer text for that question
    """
    client = get_groq_client()

    q_list = ", ".join([f'"{q}"' for q in question_numbers])

    prompt = f"""You are helping match student answers to their question numbers.

The student's full answer sheet text is below. The student may have answered questions in ANY order — they may have written question 2a before 1a, etc.

Student's full text:
\"\"\"{full_text}\"\"\"

The expected question numbers are: [{q_list}]

Your task:
1. For each expected question number, find the student's answer text for that question.
2. The student typically writes the question number before their answer (like "1a)", "Q1.", "1a:", "1(a)", etc.).
3. If a question number is NOT found in the text, return an empty string for that question.
4. Extract the COMPLETE answer text for each question — do not truncate.

You MUST respond with ONLY valid JSON in this exact format:
{{
    {', '.join([f'"{q}": "student answer text for question {q}"' for q in question_numbers])}
}}

Important:
- Match flexibly: "1a", "1(a)", "1.a", "Q1a" should all match question "1a"
- Include ALL text the student wrote for that question
- Do NOT include the question number itself in the answer text
- If the student didn't label answers with numbers, try to match by content order"""

    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {
                    "role": "system",
                    "content": "You are a text segmentation assistant. You split student answer text into separate answers per question number. Return only valid JSON."
                },
                {"role": "user", "content": prompt}
            ],
            temperature=0.1,
            max_tokens=4000,
            response_format={"type": "json_object"}
        )

        response_text = response.choices[0].message.content.strip()
        result = json.loads(response_text)

        # Normalize: ensure all question numbers are present
        answer_map = {}
        for q_no in question_numbers:
            # Try exact match first, then case-insensitive
            if q_no in result:
                answer_map[q_no] = result[q_no]
            elif q_no.lower() in {k.lower(): k for k in result}:
                # Find the key case-insensitively
                for k, v in result.items():
                    if k.lower() == q_no.lower():
                        answer_map[q_no] = v
                        break
            else:
                answer_map[q_no] = ""

        return answer_map

    except Exception as e:
        print(f"Question splitting error: {e}")
        # Fallback: try simple regex-based splitting
        return _fallback_split(full_text, question_numbers)


def _fallback_split(full_text, question_numbers):
    """
    Fallback regex-based question splitting when LLM fails.
    Tries to find question number patterns in the text and split accordingly.
    """
    answer_map = {}

    # Build patterns for each question number
    # Match patterns like: "1a)", "1a.", "1(a)", "Q1a", "1a:", "1.a"
    for i, q_no in enumerate(question_numbers):
        # Create flexible regex pattern from question number
        # e.g., "1a" -> r"1\s*[\.\(\)]?\s*a\s*[\.\)\:]"
        escaped = re.escape(q_no)
        # Add flexibility for separators
        pattern = escaped
        for sep in [".", "(", ")", ":", " "]:
            pattern = pattern.replace(re.escape(sep), r"[\.\(\)\:\s]*")

        # Try to find the question in text
        regex = re.compile(r"(?:^|\n)\s*(?:Q\.?\s*)?" + pattern + r"\s*[\.\)\:\-]?\s*", re.IGNORECASE | re.MULTILINE)
        match = regex.search(full_text)

        if match:
            start = match.end()
            # Find the next question number
            end = len(full_text)
            for j, next_q in enumerate(question_numbers):
                if j == i:
                    continue
                next_escaped = re.escape(next_q)
                next_regex = re.compile(r"(?:^|\n)\s*(?:Q\.?\s*)?" + next_escaped + r"\s*[\.\)\:\-]?\s*", re.IGNORECASE | re.MULTILINE)
                next_match = next_regex.search(full_text, start)
                if next_match and next_match.start() < end:
                    end = next_match.start()

            answer_map[q_no] = full_text[start:end].strip()
        else:
            answer_map[q_no] = ""

    # If no questions were matched, assign entire text to first question
    if all(v == "" for v in answer_map.values()) and question_numbers:
        answer_map[question_numbers[0]] = full_text

    return answer_map
