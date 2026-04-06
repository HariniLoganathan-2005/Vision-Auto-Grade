"""
VisionGrade — Flask Backend
Main application entry point with all routes.
Orchestrates the 8-module AI pipeline.
Supports multi-question rubrics and PDF/image uploads.
"""

import os
import json
import uuid
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_file, redirect, url_for
from flask_cors import CORS
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import pipeline modules
from modules.m1_quality_check import check_quality, check_quality_multi
from modules.m2_vlm_extractor import extract_text, extract_text_multi, split_by_questions
from modules.m3_confidence_router import route_by_confidence, update_extraction_text
from modules.m4_rubric_decomposer import decompose_rubric
from modules.m5_semantic_evaluator import evaluate_answer
from modules.m6_xai_generator import generate_explanations
from modules.m7_cognitive_gap import analyze_cognitive_gap
from modules.m8_pdf_generator import generate_report

app = Flask(__name__)
CORS(app)

# Configuration
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "uploads")
RUBRIC_FOLDER = os.path.join(os.path.dirname(__file__), "rubrics")
REPORT_FOLDER = os.path.join(os.path.dirname(__file__), "reports")
RESULTS_FOLDER = os.path.join(os.path.dirname(__file__), "results")

for folder in [UPLOAD_FOLDER, RUBRIC_FOLDER, REPORT_FOLDER, RESULTS_FOLDER]:
    os.makedirs(folder, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 32 * 1024 * 1024  # 32MB max upload

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "bmp", "webp", "pdf"}


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def _extract_pages_from_pdf(pdf_path, output_dir):
    """
    Convert each page of a PDF to a high-res PNG image using PyMuPDF.
    Returns list of image file paths.
    """
    import fitz  # PyMuPDF

    doc = fitz.open(pdf_path)
    image_paths = []
    for page_num in range(len(doc)):
        page = doc.load_page(page_num)
        # Render at 2x resolution for clarity
        mat = fitz.Matrix(2.0, 2.0)
        pix = page.get_pixmap(matrix=mat)
        img_filename = f"{os.path.splitext(os.path.basename(pdf_path))[0]}_page{page_num + 1}.png"
        img_path = os.path.join(output_dir, img_filename)
        pix.save(img_path)
        image_paths.append(img_path)
    doc.close()
    return image_paths


# =================== ROUTES ===================

@app.route("/")
def home():
    """Render home page."""
    return render_template("index.html")


@app.route("/teacher")
def teacher_portal():
    """Render teacher portal."""
    return render_template("teacher.html")


@app.route("/teacher/submit", methods=["POST"])
def teacher_submit():
    """
    Accept teacher's multi-question rubric.
    Each question has: question_no, question, answer_key, marks, optional steps.
    Save as JSON rubric file and return unique rubric ID.
    """
    try:
        data = request.get_json()

        subject = data.get("subject", "General")
        questions = data.get("questions", [])

        if not questions or len(questions) == 0:
            return jsonify({"error": "Please add at least one question."}), 400

        # Validate each question
        for i, q in enumerate(questions):
            q_no = q.get("question_no", "").strip()
            q_text = q.get("question", "").strip()
            q_answer = q.get("answer_key", "").strip()
            q_marks = int(q.get("marks", 0))

            if not q_no or not q_text or not q_answer or q_marks <= 0:
                return jsonify({"error": f"Question {i + 1}: Please fill in all required fields (number, question, answer key, marks)."}), 400

            # Normalize question data
            q["question_no"] = q_no
            q["question"] = q_text
            q["answer_key"] = q_answer
            q["marks"] = q_marks
            q["steps"] = q.get("steps", [])

        # Check for duplicate question numbers
        q_nos = [q["question_no"].lower() for q in questions]
        if len(set(q_nos)) != len(q_nos):
            return jsonify({"error": "Duplicate question numbers found. Each question must have a unique number."}), 400

        # Calculate total marks
        total_marks = sum(q["marks"] for q in questions)

        # Generate unique rubric ID (6 chars, uppercase)
        rubric_id = uuid.uuid4().hex[:6].upper()

        rubric_data = {
            "rubric_id": rubric_id,
            "subject": subject,
            "questions": questions,
            "total_marks": total_marks,
            "created_at": datetime.now().isoformat()
        }

        # Save rubric to file
        rubric_path = os.path.join(RUBRIC_FOLDER, f"{rubric_id}.json")
        with open(rubric_path, "w", encoding="utf-8") as f:
            json.dump(rubric_data, f, indent=2, ensure_ascii=False)

        return jsonify({
            "success": True,
            "rubric_id": rubric_id,
            "total_marks": total_marks,
            "questions_summary": [{"question_no": q["question_no"], "marks": q["marks"]} for q in questions],
            "message": f"Rubric saved successfully! Share this ID with your students: {rubric_id}"
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/student")
def student_portal():
    """Render student portal."""
    return render_template("student.html")


@app.route("/student/submit", methods=["POST"])
def student_submit():
    """
    Accept student submission (image or PDF) and run the full evaluation pipeline.
    Supports multi-page PDFs and multi-question rubrics.
    """
    try:
        # Get form data
        name = request.form.get("name", "").strip()
        roll_no = request.form.get("roll_no", "").strip()
        rubric_id = request.form.get("rubric_id", "").strip().upper()
        subject = request.form.get("subject", "General")

        if not name or not roll_no or not rubric_id:
            return jsonify({"error": "Please fill in all required fields."}), 400

        # Check if file uploaded
        if "answersheet" not in request.files:
            return jsonify({"error": "No file uploaded."}), 400

        file = request.files["answersheet"]
        if file.filename == "":
            return jsonify({"error": "No file selected."}), 400

        if not allowed_file(file.filename):
            return jsonify({"error": "Invalid file type. Please upload PNG, JPG, JPEG, or PDF."}), 400

        # Load rubric
        rubric_path = os.path.join(RUBRIC_FOLDER, f"{rubric_id}.json")
        if not os.path.exists(rubric_path):
            return jsonify({"error": f"Rubric ID '{rubric_id}' not found. Please check the ID."}), 404

        with open(rubric_path, "r", encoding="utf-8") as f:
            rubric_data = json.load(f)

        # Save uploaded file
        eval_id = uuid.uuid4().hex[:8].upper()
        file_ext = file.filename.rsplit(".", 1)[1].lower()
        upload_filename = f"{eval_id}.{file_ext}"
        upload_path = os.path.join(UPLOAD_FOLDER, upload_filename)
        file.save(upload_path)

        # Determine image paths (single image or PDF pages)
        if file_ext == "pdf":
            image_paths = _extract_pages_from_pdf(upload_path, UPLOAD_FOLDER)
        else:
            image_paths = [upload_path]

        # ===== M1: Image Quality Check (all pages) =====
        quality_result = check_quality_multi(image_paths)
        if quality_result["status"] == "fail":
            return jsonify({
                "error": quality_result["details"]["message"],
                "quality_check": quality_result
            }), 400

        # ===== M2: VLM Extraction (all pages) =====
        extraction_result = extract_text_multi(image_paths)

        # ===== M3: Confidence Router =====
        route_result = route_by_confidence(extraction_result)

        if route_result["status"] == "reupload":
            return jsonify({
                "error": route_result["message"],
                "confidence": route_result["confidence"]
            }), 400

        if route_result["status"] == "verify":
            # Save partial results for verification
            partial_data = {
                "eval_id": eval_id,
                "student_info": {"name": name, "roll_no": roll_no, "subject": subject},
                "rubric_id": rubric_id,
                "extraction": extraction_result,
                "route": route_result,
                "image_paths": image_paths,
                "status": "pending_verification"
            }
            results_path = os.path.join(RESULTS_FOLDER, f"{eval_id}.json")
            with open(results_path, "w", encoding="utf-8") as f:
                json.dump(partial_data, f, indent=2, ensure_ascii=False)

            return jsonify({
                "status": "verify",
                "eval_id": eval_id,
                "message": route_result["message"],
                "extracted_text": extraction_result["extracted_text"],
                "uncertain_words": extraction_result.get("uncertain_words", []),
                "confidence": route_result["confidence"]
            })

        # ===== Auto-proceed: Run full pipeline =====
        return _run_full_pipeline(
            eval_id, name, roll_no, subject,
            extraction_result, rubric_data, image_paths
        )

    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 500
    except Exception as e:
        return jsonify({"error": f"An unexpected error occurred: {str(e)}"}), 500


@app.route("/verify/<eval_id>")
def verify_page(eval_id):
    """Show verification screen for medium-confidence extractions."""
    results_path = os.path.join(RESULTS_FOLDER, f"{eval_id}.json")
    if not os.path.exists(results_path):
        return render_template("index.html")

    with open(results_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    return render_template("verify.html", data=data)


@app.route("/verify/confirm", methods=["POST"])
def verify_confirm():
    """Accept human-corrected text and continue the pipeline."""
    try:
        data = request.get_json()
        eval_id = data.get("eval_id", "").strip()
        corrected_text = data.get("corrected_text", "").strip()

        if not eval_id or not corrected_text:
            return jsonify({"error": "Missing required fields."}), 400

        # Load partial results
        results_path = os.path.join(RESULTS_FOLDER, f"{eval_id}.json")
        if not os.path.exists(results_path):
            return jsonify({"error": "Evaluation not found."}), 404

        with open(results_path, "r", encoding="utf-8") as f:
            partial_data = json.load(f)

        # Update extraction with corrected text
        extraction_result = update_extraction_text(partial_data["extraction"], corrected_text)

        # Load rubric
        rubric_path = os.path.join(RUBRIC_FOLDER, f"{partial_data['rubric_id']}.json")
        with open(rubric_path, "r", encoding="utf-8") as f:
            rubric_data = json.load(f)

        student_info = partial_data["student_info"]
        image_paths = partial_data.get("image_paths", [partial_data.get("image_path", "")])

        return _run_full_pipeline(
            eval_id, student_info["name"], student_info["roll_no"], student_info["subject"],
            extraction_result, rubric_data, image_paths
        )

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/results/<eval_id>")
def results_page(eval_id):
    """Display results dashboard."""
    results_path = os.path.join(RESULTS_FOLDER, f"{eval_id}.json")
    if not os.path.exists(results_path):
        return render_template("index.html")

    with open(results_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    return render_template("results.html", data=data)


@app.route("/download/<eval_id>")
def download_report(eval_id):
    """Download PDF report."""
    pdf_path = os.path.join(REPORT_FOLDER, f"{eval_id}.pdf")
    if not os.path.exists(pdf_path):
        return jsonify({"error": "Report not found."}), 404

    return send_file(pdf_path, as_attachment=True, download_name=f"VisionGrade_Report_{eval_id}.pdf")


@app.route("/api/results/<eval_id>")
def api_results(eval_id):
    """API endpoint to get results as JSON."""
    results_path = os.path.join(RESULTS_FOLDER, f"{eval_id}.json")
    if not os.path.exists(results_path):
        return jsonify({"error": "Results not found."}), 404

    with open(results_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    return jsonify(data)


# =================== PIPELINE HELPER ===================

def _run_full_pipeline(eval_id, name, roll_no, subject, extraction_result, rubric_data, image_paths):
    """
    Run the full evaluation pipeline for multi-question rubrics.
    
    For each question in the rubric:
      1. Split extracted text to find student's answer for this question
      2. M4: Decompose rubric for this question
      3. M5: Evaluate answer against criteria
    
    Then aggregate results and run M6, M7, M8.

    Returns JSON response with eval_id and status.
    """
    student_info = {"name": name, "roll_no": roll_no, "subject": subject}
    questions = rubric_data.get("questions", [])

    # Handle legacy single-question rubrics (backward compatibility)
    if not questions and rubric_data.get("question"):
        questions = [{
            "question_no": "1",
            "question": rubric_data["question"],
            "answer_key": rubric_data["answer_key"],
            "marks": rubric_data["total_marks"],
            "steps": rubric_data.get("steps", [])
        }]

    full_text = extraction_result["extracted_text"]
    diagram_desc = extraction_result.get("diagram_description", "No diagrams found")

    # Split student's text by question numbers
    question_numbers = [q["question_no"] for q in questions]
    if len(questions) > 1:
        answer_map = split_by_questions(full_text, question_numbers)
    else:
        # Single question — use entire text
        answer_map = {questions[0]["question_no"]: full_text}

    # ===== Per-question evaluation loop =====
    all_question_results = []
    all_sub_criteria = []
    grand_total_awarded = 0
    grand_total_max = 0

    for q in questions:
        q_no = q["question_no"]
        q_text = q["question"]
        q_answer = q["answer_key"]
        q_marks = q["marks"]
        q_steps = q.get("steps", [])

        # Get student's answer for this question
        student_answer = answer_map.get(q_no, "")

        # M4: Rubric Decomposition for this question
        rubric_criteria = decompose_rubric(q_text, q_answer, q_marks, q_steps)

        # M5: Semantic Evaluation for this question
        eval_result = evaluate_answer(
            student_answer,
            diagram_desc,
            rubric_criteria,
            q_marks,
            answer_key=q_answer
        )

        q_awarded = eval_result["total_marks"]
        q_max = eval_result["max_total"]
        grand_total_awarded += q_awarded
        grand_total_max += q_max

        # Tag each sub-criterion with question number
        for sc in eval_result["sub_criteria_results"]:
            sc["question_no"] = q_no

        all_sub_criteria.extend(eval_result["sub_criteria_results"])

        all_question_results.append({
            "question_no": q_no,
            "question_text": q_text,
            "student_answer": student_answer,
            "marks_awarded": q_awarded,
            "max_marks": q_max,
            "sub_criteria": eval_result["sub_criteria_results"],
            "percentage": eval_result["percentage"],
            "grade": eval_result["grade"]
        })

    # Overall percentage and grade
    overall_percentage = round((grand_total_awarded / grand_total_max * 100), 1) if grand_total_max > 0 else 0
    overall_grade = _calculate_grade(overall_percentage)

    # Build combined evaluation results for downstream modules
    combined_evaluation = {
        "sub_criteria_results": all_sub_criteria,
        "total_marks": grand_total_awarded,
        "max_total": grand_total_max,
        "percentage": overall_percentage,
        "grade": overall_grade,
        "question_results": all_question_results
    }

    # ===== M6: XAI Generation =====
    xai_results = generate_explanations(combined_evaluation, full_text)

    # ===== M7: Cognitive Gap Analysis =====
    cognitive_results = analyze_cognitive_gap(combined_evaluation, all_sub_criteria)

    # ===== M8: PDF Report Generation =====
    pdf_path = os.path.join(REPORT_FOLDER, f"{eval_id}.pdf")
    generate_report(student_info, combined_evaluation, xai_results, cognitive_results, pdf_path)

    # Save complete results
    complete_results = {
        "eval_id": eval_id,
        "student_info": student_info,
        "rubric_id": rubric_data["rubric_id"],
        "extraction": {
            "text": full_text,
            "diagram": diagram_desc,
            "confidence": extraction_result.get("confidence_score", 0)
        },
        "evaluation": combined_evaluation,
        "xai": xai_results,
        "cognitive": cognitive_results,
        "pdf_path": pdf_path,
        "status": "completed",
        "completed_at": datetime.now().isoformat()
    }

    results_path = os.path.join(RESULTS_FOLDER, f"{eval_id}.json")
    with open(results_path, "w", encoding="utf-8") as f:
        json.dump(complete_results, f, indent=2, ensure_ascii=False)

    return jsonify({
        "status": "completed",
        "eval_id": eval_id,
        "total_marks": grand_total_awarded,
        "max_total": grand_total_max,
        "percentage": overall_percentage,
        "grade": overall_grade,
        "message": "Evaluation complete! Redirecting to results..."
    })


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


# =================== RUN ===================

if __name__ == "__main__":
    print("\n" + "=" * 50)
    print("  VisionGrade — AI Paper Evaluator")
    print("  Running on: http://localhost:5000")
    print("=" * 50 + "\n")
    app.run(debug=True, port=5000)
