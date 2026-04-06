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


def _build_scoring_guide(max_marks):
    """Build a concrete scoring guide for the given mark range."""
    if max_marks == 1:
        return """Scoring guide for 1 mark:
  - 1 mark: Student shows understanding of the concept (even if explanation is brief, uses different words, or is informally written)
  - 0 marks: Student shows NO understanding at all, answer is completely wrong, completely irrelevant, or blank"""
    elif max_marks == 2:
        return """Scoring guide for 2 marks:
  - 2 marks: Student clearly conveys the core concept with reasonable detail
  - 1 mark: Student shows partial understanding — mentions the concept or related ideas but is incomplete or somewhat vague
  - 0 marks: Student shows NO understanding at all, answer is completely wrong, completely irrelevant, or blank"""
    else:
        lines = [f"Scoring guide for {max_marks} marks:"]
        lines.append(f"  - {max_marks} marks: Student clearly conveys the full concept with good detail and accuracy")
        for m in range(max_marks - 1, 0, -1):
            pct = round(m / max_marks * 100)
            lines.append(f"  - {m} mark{'s' if m > 1 else ''}: Student demonstrates ~{pct}% understanding of the concept")
        lines.append(f"  - 0 marks: Student shows NO understanding at all, answer is completely wrong, completely irrelevant, or blank")
        return "\n".join(lines)


def evaluate_answer(extracted_text, diagram_description, rubric_criteria, total_marks, answer_key=""):
    """
    Evaluate student answer semantically against each sub-criterion.

    Args:
        extracted_text: Verified student answer text
        diagram_description: Description of any diagrams from VLM
        rubric_criteria: Array of sub-criteria from M4
        total_marks: Maximum total marks
        answer_key: The teacher's model answer for semantic comparison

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

    # Build the answer key context
    answer_key_section = ""
    if answer_key:
        answer_key_section = f"""
Teacher's expected answer (reference — the student does NOT need to match this word-for-word):
\"\"\"{answer_key}\"\"\"
"""

    for criterion in rubric_criteria:
        scoring_guide = _build_scoring_guide(criterion['marks'])

        prompt = f"""You are a FAIR and GENEROUS academic evaluator. Your goal is to REWARD students for demonstrating understanding, not to penalise them for imperfect wording.

CRITERION being evaluated: {criterion['criterion']}
Maximum marks: {criterion['marks']}
Bloom's Taxonomy Level: {criterion.get('blooms_level', 'Understand')}
{answer_key_section}
Student's written answer:
\"\"\"{extracted_text}\"\"\"

Student's diagram content:
\"\"\"{diagram_description}\"\"\"

{scoring_guide}

CRITICAL EVALUATION RULES (you MUST follow these):
1. Evaluate CONCEPTUAL UNDERSTANDING and MEANING — NOT exact keywords or phrasing
2. If the student conveys the same idea using DIFFERENT WORDS, that is CORRECT — award full marks
3. If the student shows they UNDERSTAND the concept even partially, you MUST award at least partial marks — giving 0 when understanding is demonstrated is WRONG
4. Informal, brief, or fragmented explanations that still convey the right idea MUST receive marks
5. A score of 0 means the student wrote NOTHING relevant or demonstrated ZERO understanding
6. Do NOT require real-world examples, case studies, or applications unless the criterion explicitly asks for them
7. Compare the student's answer SEMANTICALLY against the teacher's expected answer — look for matching CONCEPTS, not matching WORDS
8. When in doubt, award the mark — err on the side of the student

You MUST respond with ONLY valid JSON (no markdown, no extra text):
{{
    "marks_awarded": <number between 0 and {criterion['marks']}>,
    "reason": "One clear sentence explaining why these marks were awarded"
}}"""

        try:
            response = client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[
                    {"role": "system", "content": "You are a generous academic evaluator who rewards conceptual understanding. You believe students should get credit when they demonstrate they understand a concept, even if their wording is different from the model answer. You NEVER give 0 marks when a student shows any level of understanding."},
                    {"role": "user", "content": prompt}
                ],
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