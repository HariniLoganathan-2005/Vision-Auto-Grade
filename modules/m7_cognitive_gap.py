"""
M7 — Cognitive Gap Analyzer
Maps student performance to Bloom's Taxonomy levels.
Classifies cognitive gap type and generates study recommendations.
Uses Llama 3.1 via Groq API.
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


def analyze_cognitive_gap(evaluation_results, rubric_criteria):
    """
    Analyze the student's cognitive gap using Bloom's Taxonomy.

    Args:
        evaluation_results: Dict from M5 with sub_criteria_results
        rubric_criteria: Original rubric from M4 with blooms levels

    Returns:
        dict: {
            "highest_blooms_achieved": str,
            "gap_type": str,
            "weak_areas": list[str],
            "strong_areas": list[str],
            "recommendations": list[str] (3 items),
            "blooms_performance": dict
        }
    """
    client = get_groq_client()

    # Build performance data per Bloom's level
    blooms_levels = ["Remember", "Understand", "Apply", "Analyse", "Evaluate", "Create"]
    blooms_performance = {level: {"total": 0, "awarded": 0, "criteria": []} for level in blooms_levels}

    for result in evaluation_results["sub_criteria_results"]:
        level = result.get("blooms_level", "Remember")
        if level in blooms_performance:
            blooms_performance[level]["total"] += result["max_marks"]
            blooms_performance[level]["awarded"] += result["marks_awarded"]
            blooms_performance[level]["criteria"].append(result["criterion"])

    # Calculate percentage per Bloom's level
    for level in blooms_levels:
        data = blooms_performance[level]
        if data["total"] > 0:
            data["percentage"] = round(data["awarded"] / data["total"] * 100, 1)
        else:
            data["percentage"] = None  # Not assessed

    results_text = json.dumps(evaluation_results["sub_criteria_results"], indent=2)
    blooms_text = json.dumps(
        {k: {"percentage": v["percentage"], "total_marks": v["total"], "awarded": v["awarded"]}
         for k, v in blooms_performance.items() if v["total"] > 0},
        indent=2
    )

    prompt = f"""You are an educational psychologist specializing in Bloom's Taxonomy assessment.

Analyse this student's performance:

Evaluation Results:
{results_text}

Performance by Bloom's Level:
{blooms_text}

Overall Score: {evaluation_results['total_marks']}/{evaluation_results['max_total']} ({evaluation_results['percentage']}%)

Analyse and identify:
1. The HIGHEST Bloom's Taxonomy level the student clearly achieved (Remember/Understand/Apply/Analyse/Evaluate/Create)
2. The gap type:
   - "Knowledge Gap" if student fails at Remember level (cannot recall basic facts)
   - "Comprehension Gap" if student passes Remember but fails Understand (recalls but cannot explain)
   - "Application Gap" if student passes Understand but fails Apply (understands but cannot apply)
   - "Analysis Gap" if student passes Apply but fails Analyse
   - "No Significant Gap" if student performs well across all tested levels
3. List specific weak areas (topics/concepts the student does not understand)
4. List specific strong areas (topics/concepts the student demonstrates well)
5. Three targeted, actionable study recommendations

You MUST respond with ONLY valid JSON (no markdown, no extra text):
{{
    "highest_blooms_achieved": "Understand",
    "gap_type": "Application Gap",
    "weak_areas": ["specific weak area 1", "specific weak area 2"],
    "strong_areas": ["specific strong area 1"],
    "recommendations": [
        "Specific actionable recommendation 1",
        "Specific actionable recommendation 2",
        "Specific actionable recommendation 3"
    ]
}}"""

    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
            max_tokens=1500
        )

        response_text = response.choices[0].message.content.strip()

        json_match = re.search(r'```(?:json)?\s*([\s\S]*?)```', response_text)
        if json_match:
            response_text = json_match.group(1).strip()

        obj_match = re.search(r'\{[\s\S]*\}', response_text)
        if obj_match:
            response_text = obj_match.group(0)

        result = json.loads(response_text)

        # Ensure required fields
        result.setdefault("highest_blooms_achieved", "Remember")
        result.setdefault("gap_type", "Knowledge Gap")
        result.setdefault("weak_areas", [])
        result.setdefault("strong_areas", [])
        result.setdefault("recommendations", ["Review the topic material thoroughly."])

        # Add Bloom's performance breakdown
        result["blooms_performance"] = {
            k: {"percentage": v["percentage"], "total_marks": v["total"], "awarded": v["awarded"]}
            for k, v in blooms_performance.items() if v["total"] > 0
        }

        return result

    except Exception as e:
        # Fallback based on simple analysis
        return _fallback_analysis(evaluation_results, blooms_performance)


def _fallback_analysis(evaluation_results, blooms_performance):
    """Simple fallback analysis without LLM."""
    percentage = evaluation_results.get("percentage", 0)

    if percentage >= 80:
        gap_type = "No Significant Gap"
        highest = "Understand"
    elif percentage >= 50:
        gap_type = "Comprehension Gap"
        highest = "Remember"
    else:
        gap_type = "Knowledge Gap"
        highest = "Remember"

    weak = [r["criterion"] for r in evaluation_results["sub_criteria_results"] if r["marks_awarded"] == 0]
    strong = [r["criterion"] for r in evaluation_results["sub_criteria_results"]
              if r["marks_awarded"] == r["max_marks"]]

    return {
        "highest_blooms_achieved": highest,
        "gap_type": gap_type,
        "weak_areas": weak[:5],
        "strong_areas": strong[:5],
        "recommendations": [
            "Review the core concepts of this topic from your textbook.",
            "Practice explaining concepts in your own words.",
            "Attempt past paper questions for additional practice."
        ],
        "blooms_performance": {
            k: {"percentage": v["percentage"], "total_marks": v["total"], "awarded": v["awarded"]}
            for k, v in blooms_performance.items() if v["total"] > 0
        }
    }
