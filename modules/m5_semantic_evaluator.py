import os
import json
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
        return (
            "1 mark: Student shows understanding of the concept (even if brief/informal).\n"
            "0 marks: Student shows NO understanding, answer is irrelevant or blank."
        )
    elif max_marks == 2:
        return (
            "2 marks: Student clearly conveys the core concept with reasonable detail.\n"
            "1 mark: Partial understanding — mentions related ideas but incomplete/vague.\n"
            "0 marks: NO understanding, answer is completely wrong or irrelevant."
        )
    else:
        lines = [f"Scoring guide for {max_marks} marks:"]
        lines.append(f" - {max_marks} marks: Clearly conveys full concept with detail/accuracy")
        for m in range(max_marks - 1, 0, -1):
            pct = round(m / max_marks * 100)
            lines.append(f" - {m} mark{'s' if m > 1 else ''}: ~{pct}% understanding of concept")
        lines.append(" - 0 marks: NO understanding, completely wrong, or blank")
        return "\n".join(lines)


def evaluate_answer(extracted_text, diagram_description, rubric_criteria, total_marks, answer_key=""):
    """
    Evaluate student answer semantically against all sub-criteria in a single API call.
    """
    client = get_groq_client()
    
    # 1. Prepare the rubric context for batching
    rubric_context = []
    for crit in rubric_criteria:
        rubric_context.append({
            "step_no": crit.get("step_no"),
            "criterion": crit.get("criterion"),
            "max_marks": crit.get("marks"),
            "blooms_level": crit.get("blooms_level", "Understand"),
            "scoring_guide": _build_scoring_guide(crit.get("marks"))
        })

    answer_key_section = ""
    if answer_key:
        answer_key_section = f"\nTeacher's expected answer (Reference):\n\"\"\"{answer_key}\"\"\"\n"

    # 2. Build the strict, batched prompt
    prompt = f"""You are an objective academic evaluator. 

{answer_key_section}
Student's Written Answer:
\"\"\"{extracted_text}\"\"\"

Student's Diagram Content:
\"\"\"{diagram_description}\"\"\"

Rubric Criteria to Evaluate (JSON format):
{json.dumps(rubric_context, indent=2)}

CRITICAL EVALUATION RULES (you MUST follow these):
1. Evaluate ONLY the current criterion you are looking at. Ignore if the student answered other parts of the topic well.
2. If the student's answer contains absolutely NO mention or semantic overlap with a SPECIFIC criterion, you MUST award 0 marks for that criterion.
3. Evaluate CONCEPTUAL UNDERSTANDING — NOT exact keywords. If they convey the same idea using different words, award full marks.
4. Informal, brief, or fragmented explanations that still convey the right idea MUST receive marks.
5. Do NOT require real-world examples unless the criterion explicitly asks for them.

You MUST respond in valid JSON format containing an "evaluations" array. Each object in the array must represent a criterion from the rubric.
Format:
{{
    "evaluations": [
        {{
            "step_no": <step_no from rubric>,
            "criterion": "<text of the criterion>",
            "marks_awarded": <number between 0 and max_marks>,
            "reason": "One clear sentence explaining why these marks were awarded."
        }}
    ]
}}
"""

    results = []
    
    try:
        # 3. Call Groq with Native JSON Mode
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",  # Upgrade to llama-3.1-70b-versatile for complex answers
            messages=[
                {
                    "role": "system", 
                    "content": "You are an objective academic evaluator. You reward conceptual understanding regardless of grammar or phrasing, but you strictly require the specific concept to be present to award marks."
                },
                {"role": "user", "content": prompt}
            ],
            temperature=0.1,
            max_tokens=1500,
            response_format={"type": "json_object"} # Guarantees valid JSON output
        )

        response_text = response.choices[0].message.content.strip()
        eval_data = json.loads(response_text)
        
        # 4. Map the batched responses back to our results list
        evaluations = eval_data.get("evaluations", [])
        
        # Create a lookup dictionary from the model's output for safety
        eval_lookup = {item.get("step_no"): item for item in evaluations}
        
        for crit in rubric_criteria:
            step = crit.get("step_no")
            max_marks = crit.get("marks")
            
            if step in eval_lookup:
                awarded = eval_lookup[step].get("marks_awarded", 0)
                # Bounds checking to prevent LLM hallucination
                marks_awarded = max(0, min(max_marks, int(awarded)))
                reason = eval_lookup[step].get("reason", "No explanation provided.")
            else:
                marks_awarded = 0
                reason = "Model failed to return evaluation for this specific criterion."
                
            results.append({
                "step_no": step,
                "criterion": crit.get("criterion"),
                "marks_awarded": marks_awarded,
                "max_marks": max_marks,
                "blooms_level": crit.get("blooms_level", "Understand"),
                "reason": reason
            })

    except Exception as e:
        print(f"Evaluation error: {e}")
        # Fallback if the API completely fails
        for crit in rubric_criteria:
            results.append({
                "step_no": crit.get("step_no"),
                "criterion": crit.get("criterion"),
                "marks_awarded": 0,
                "max_marks": crit.get("marks"),
                "blooms_level": crit.get("blooms_level", "Understand"),
                "reason": "Evaluation API request failed."
            })

    # 5. Calculate totals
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