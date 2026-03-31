"""
M5 — Semantic Evaluator
Evaluates student answers against each sub-criterion based on conceptual meaning.
Uses Llama 3.1 via Groq API for semantic understanding.
"""

import os
import json
import re
from groq import Groq


def get_groq_client():
    """Get configured Groq client."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key or api_key == "your_groq_api_key_here":
        raise ValueError("GROQ_API_KEY not set.")
    return Groq(api_key=api_key)


def evaluate_answer(extracted_text, diagram_description, rubric_criteria, total_marks):
    """
    Evaluate student answer semantically against each sub-criterion.

    Args:
        extracted_text: Verified student answer text
        diagram_description: Description of any diagrams from VLM
        rubric_criteria: Array of sub-criteria from M4
        total_marks: Maximum total marks

    Returns:
        dict: {
            "sub_criteria_results": [{step_no, criterion, marks_awarded, max_marks, reason}],
            "total_marks": int,
            "max_total": int,
            "percentage": float,
            "grade": str
        }
    """
    client = get_groq_client()
    results = []

    for criterion in rubric_criteria:
        prompt = f"""You are a fair and thorough academic evaluator. Evaluate whether the student has demonstrated understanding of the following concept.

Criterion: {criterion['criterion']}
Maximum marks for this criterion: {criterion['marks']}
Bloom's Taxonomy Level: {criterion.get('blooms_level', 'Understand')}

Student's written answer:
\"\"\"{extracted_text}\"\"\"

Student's diagram content:
\"\"\"{diagram_description}\"\"\"

Evaluation rules:
- Evaluate MEANING and CONCEPTUAL UNDERSTANDING, not keywords
- Do NOT penalise different vocabulary that conveys the same idea
- Do NOT penalise informal phrasing if the concept is correct
- Award partial marks for partial understanding
- If diagram description addresses this criterion, consider it for marks
- Be generous with marks if the core concept is conveyed correctly

You MUST respond with ONLY valid JSON (no markdown, no extra text):
{{
    "marks_awarded": 0,
    "reason": "One clear sentence explaining why these marks were awarded"
}}

Where marks_awarded is between 0 and {criterion['marks']}."""

        try:
            response = client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=500
            )

            response_text = response.choices[0].message.content.strip()

            # Extract JSON
            json_match = re.search(r'```(?:json)?\s*([\s\S]*?)```', response_text)
            if json_match:
                response_text = json_match.group(1).strip()

            obj_match = re.search(r'\{[\s\S]*\}', response_text)
            if obj_match:
                response_text = obj_match.group(0)

            eval_result = json.loads(response_text)

            marks_awarded = max(0, min(criterion['marks'], int(eval_result.get("marks_awarded", 0))))
            reason = eval_result.get("reason", "No explanation provided.")

        except Exception:
            marks_awarded = 0
            reason = "Evaluation failed for this criterion."

        results.append({
            "step_no": criterion["step_no"],
            "criterion": criterion["criterion"],
            "marks_awarded": marks_awarded,
            "max_marks": criterion["marks"],
            "blooms_level": criterion.get("blooms_level", "Understand"),
            "reason": reason
        })

    # Calculate totals
    total_awarded = sum(r["marks_awarded"] for r in results)
    percentage = round((total_awarded / total_marks * 100), 1) if total_marks > 0 else 0
    grade = _calculate_grade(percentage)

    return {
        "sub_criteria_results": results,
        "total_marks": total_awarded,
        "max_total": total_marks,
        "percentage": percentage,
        "grade": grade
    }


def _calculate_grade(percentage):
    """Calculate letter grade from percentage."""
    if percentage >= 90:
        return "A+"
    elif percentage >= 80:
        return "A"
    elif percentage >= 70:
        return "B"
    elif percentage >= 60:
        return "C"
    elif percentage >= 50:
        return "D"
    else:
        return "F"
