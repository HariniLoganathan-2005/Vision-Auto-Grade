"""
M4 — Rubric Decomposer
Transforms teacher's marking scheme into precise, measurable sub-criteria
using Llama 3.1 via Groq API. Tags each criterion with Bloom's Taxonomy level.
"""

import os
import json
import re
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


def decompose_rubric(question, answer_key, total_marks, steps=None):
    """
    Decompose a teacher's rubric into precise sub-criteria.

    Args:
        question: The exam question text
        answer_key: The model answer / answer key
        total_marks: Total marks for the question
        steps: Optional list of teacher-defined steps [{"description": str, "marks": int}]

    Returns:
        list: Array of sub-criteria dicts:
        [{
            "step_no": int,
            "criterion": str,
            "marks": int,
            "blooms_level": str
        }]
    """
    client = get_groq_client()

    steps_text = ""
    if steps and len(steps) > 0:
        steps_text = "\n\nTeacher-defined marking steps:\n"
        for i, step in enumerate(steps, 1):
            steps_text += f"  Step {i}: {step.get('description', '')} ({step.get('marks', 0)} marks)\n"

    prompt = f"""You are an expert academic examiner. Your task is to decompose a question's marking scheme into precise, independently assessable sub-criteria.

Question: {question}
Answer Key: {answer_key}
Total Marks: {total_marks}{steps_text}

Instructions:
1. Break down the answer into clear, specific sub-criteria
2. Each sub-criterion must be independently assessable 
3. Assign marks proportional to cognitive demand (marks must sum to {total_marks})
4. Tag each with a Bloom's Taxonomy level: Remember, Understand, Apply, Analyse, Evaluate, or Create

You MUST respond with ONLY a valid JSON array (no markdown, no extra text):
[
    {{
        "step_no": 1,
        "criterion": "Clear description of what student must demonstrate",
        "marks": 2,
        "blooms_level": "Remember"
    }}
]

Important:
- Total marks across all criteria MUST equal {total_marks}
- Each criterion must be specific and measurable
- Use action verbs matching the Bloom's level"""

    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=2000
        )

        response_text = response.choices[0].message.content.strip()

        # Extract JSON from potential markdown wrapping
        json_match = re.search(r'```(?:json)?\s*([\s\S]*?)```', response_text)
        if json_match:
            response_text = json_match.group(1).strip()

        # Try to find JSON array
        array_match = re.search(r'\[[\s\S]*\]', response_text)
        if array_match:
            response_text = array_match.group(0)

        criteria = json.loads(response_text)

        # Validate structure
        if not isinstance(criteria, list):
            criteria = [criteria]

        # Ensure required fields and normalize
        valid_blooms = ["Remember", "Understand", "Apply", "Analyse", "Evaluate", "Create"]
        for i, c in enumerate(criteria):
            c["step_no"] = c.get("step_no", i + 1)
            c["criterion"] = c.get("criterion", "")
            c["marks"] = max(0, int(c.get("marks", 1)))
            blooms = c.get("blooms_level", "Remember")
            if blooms not in valid_blooms:
                c["blooms_level"] = "Remember"

        # Adjust marks to sum to total_marks
        current_sum = sum(c["marks"] for c in criteria)
        if current_sum != total_marks and current_sum > 0:
            # Scale proportionally
            scale = total_marks / current_sum
            for c in criteria:
                c["marks"] = max(1, round(c["marks"] * scale))
            # Fix rounding difference on last criterion
            diff = total_marks - sum(c["marks"] for c in criteria)
            if diff != 0:
                criteria[-1]["marks"] = max(1, criteria[-1]["marks"] + diff)

        return criteria

    except json.JSONDecodeError:
        # Fallback: create a single criterion
        return [{
            "step_no": 1,
            "criterion": f"Complete answer to: {question}",
            "marks": total_marks,
            "blooms_level": "Understand"
        }]

    except Exception as e:
        raise RuntimeError(f"Groq API error in rubric decomposition: {str(e)}")
