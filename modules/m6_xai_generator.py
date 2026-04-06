"""
M6 — XAI Generator (Explainable AI)
Generates natural language justifications at three levels of granularity.
Uses Llama 3.1 via Groq API.
Supports multi-question evaluation results.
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


def generate_explanations(evaluation_results, extracted_text):
    """
    Generate three-level explainable AI feedback.
    Supports multi-question results.

    Level 1: Sub-criterion explanations (already from M5 reasons)
    Level 2: Per-question summaries (generated here)
    Level 3: Overall answer assessment (generated here)

    Args:
        evaluation_results: Full results dict from M5 (may include question_results)
        extracted_text: The student's extracted answer text

    Returns:
        dict: {
            "criterion_explanations": list (Level 1 — from M5),
            "step_summaries": list (Level 2 — per step paragraphs),
            "question_summaries": list (per-question summaries if multi-question),
            "answer_summary": str (Level 3 — overall assessment)
        }
    """
    client = get_groq_client()

    # Level 1 — Sub-criterion explanations (already available from M5)
    criterion_explanations = []
    for result in evaluation_results["sub_criteria_results"]:
        criterion_explanations.append({
            "step_no": result["step_no"],
            "question_no": result.get("question_no", ""),
            "criterion": result["criterion"],
            "marks": f"{result['marks_awarded']}/{result['max_marks']}",
            "explanation": result["reason"]
        })

    # Level 2 — Step-level summaries
    step_summaries = _generate_step_summaries(client, evaluation_results)

    # Level 2b — Per-question summaries (if multi-question)
    question_summaries = []
    question_results = evaluation_results.get("question_results", [])
    if len(question_results) > 1:
        question_summaries = _generate_question_summaries(client, question_results)

    # Level 3 — Overall answer summary
    answer_summary = _generate_answer_summary(client, evaluation_results, extracted_text)

    return {
        "criterion_explanations": criterion_explanations,
        "step_summaries": step_summaries,
        "question_summaries": question_summaries,
        "answer_summary": answer_summary
    }


def _generate_step_summaries(client, evaluation_results):
    """Generate a paragraph summary for each evaluated step."""
    summaries = []
    results_text = json.dumps(evaluation_results["sub_criteria_results"][:20], indent=2)  # Limit to avoid token overflow

    prompt = f"""You are providing academic feedback to a student. Based on these evaluation results, write a brief 2-3 sentence summary for each step.

Evaluation Results:
{results_text}

For each step, explain:
- What the student understood correctly
- What the student missed or got wrong  
- The specific concept gap identified (if any)

You MUST respond with ONLY a valid JSON array (no markdown, no extra text):
[
    {{
        "step_no": 1,
        "question_no": "1a",
        "summary": "2-3 sentence paragraph about performance on this step"
    }}
]

Keep the tone encouraging but honest. Use simple language."""

    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=2000
        )

        response_text = response.choices[0].message.content.strip()

        json_match = re.search(r'```(?:json)?\s*([\s\S]*?)```', response_text)
        if json_match:
            response_text = json_match.group(1).strip()

        array_match = re.search(r'\[[\s\S]*\]', response_text)
        if array_match:
            response_text = array_match.group(0)

        summaries = json.loads(response_text)

    except Exception:
        # Fallback: use M5 reasons as summaries
        for result in evaluation_results["sub_criteria_results"]:
            summaries.append({
                "step_no": result["step_no"],
                "question_no": result.get("question_no", ""),
                "summary": result["reason"]
            })

    return summaries


def _generate_question_summaries(client, question_results):
    """Generate a brief summary for each question's performance."""
    summaries = []

    # Build a compact representation
    q_data = []
    for qr in question_results:
        q_data.append({
            "question_no": qr["question_no"],
            "question": qr["question_text"][:100],
            "marks": f"{qr['marks_awarded']}/{qr['max_marks']}",
            "percentage": qr["percentage"]
        })

    prompt = f"""You are providing academic feedback. Write a 1-2 sentence summary for each question result.

Question Results:
{json.dumps(q_data, indent=2)}

You MUST respond with ONLY a valid JSON array:
[
    {{
        "question_no": "1a",
        "summary": "Brief 1-2 sentence performance summary for this question"
    }}
]

Be encouraging but honest."""

    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=1500
        )

        response_text = response.choices[0].message.content.strip()
        json_match = re.search(r'```(?:json)?\s*([\s\S]*?)```', response_text)
        if json_match:
            response_text = json_match.group(1).strip()
        array_match = re.search(r'\[[\s\S]*\]', response_text)
        if array_match:
            response_text = array_match.group(0)

        summaries = json.loads(response_text)

    except Exception:
        for qr in question_results:
            summaries.append({
                "question_no": qr["question_no"],
                "summary": f"Scored {qr['marks_awarded']}/{qr['max_marks']} ({qr['percentage']}%)."
            })

    return summaries


def _generate_answer_summary(client, evaluation_results, extracted_text):
    """Generate an overall assessment of the student's answer."""
    # Build compact results for the prompt
    question_results = evaluation_results.get("question_results", [])
    if question_results:
        results_text = json.dumps([{
            "question_no": qr["question_no"],
            "marks": f"{qr['marks_awarded']}/{qr['max_marks']}"
        } for qr in question_results], indent=2)
    else:
        results_text = json.dumps(evaluation_results["sub_criteria_results"][:10], indent=2)

    prompt = f"""You are an encouraging academic evaluator. Generate an overall assessment paragraph for this student.

Student's answer excerpt: "{extracted_text[:500]}"

Score: {evaluation_results['total_marks']}/{evaluation_results['max_total']} ({evaluation_results['percentage']}%)
Grade: {evaluation_results['grade']}

Results breakdown:
{results_text}

Write a single paragraph (4-5 sentences) that covers:
1. Overall conceptual coverage of the topic
2. Key strengths demonstrated
3. Primary knowledge gaps identified
4. One sentence of encouragement and direction for improvement

Keep the tone supportive and constructive. Respond with ONLY the paragraph text, no JSON."""

    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=500
        )

        return response.choices[0].message.content.strip()

    except Exception:
        return (
            f"The student scored {evaluation_results['total_marks']}/{evaluation_results['max_total']} "
            f"({evaluation_results['percentage']}%). "
            f"Grade: {evaluation_results['grade']}. "
            "Please review the step-by-step feedback for detailed analysis."
        )
