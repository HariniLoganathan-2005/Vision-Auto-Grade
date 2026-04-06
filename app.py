"""
VisionGrade — Flask Backend
Main application entry point with all routes.
Orchestrates the 8-module AI pipeline.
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
from modules.m1_quality_check import check_quality
from modules.m2_vlm_extractor import extract_text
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
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16MB max upload

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "bmp", "webp"}


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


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
    Accept teacher's question, answer key, and marking scheme.
    Save as JSON rubric file and return unique rubric ID.
    """
    try:
        data = request.get_json()

        question = data.get("question", "").strip()
        answer_key = data.get("answer_key", "").strip()
        total_marks = int(data.get("total_marks", 0))
        subject = data.get("subject", "General")
        steps = data.get("steps", [])

        if not question or not answer_key or total_marks <= 0:
            return jsonify({"error": "Please fill in all required fields."}), 400

        # Generate unique rubric ID (6 chars, uppercase)
        rubric_id = uuid.uuid4().hex[:6].upper()

        rubric_data = {
            "rubric_id": rubric_id,
            "subject": subject,
            "question": question,
            "answer_key": answer_key,
            "total_marks": total_marks,
            "steps": steps,
            "created_at": datetime.now().isoformat()
        }

        # Save rubric to file
        rubric_path = os.path.join(RUBRIC_FOLDER, f"{rubric_id}.json")
        with open(rubric_path, "w", encoding="utf-8") as f:
            json.dump(rubric_data, f, indent=2, ensure_ascii=False)

        return jsonify({
            "success": True,
            "rubric_id": rubric_id,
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
    Accept student submission and run the full evaluation pipeline.
    M1 → M2 → M3 → (M4 → M5 → M6 → M7 → M8) or verify/reupload
    """
    try:
        # Get form data
        name = request.form.get("name", "").strip()
        roll_no = request.form.get("roll_no", "").strip()
        rubric_id = request.form.get("rubric_id", "").strip().upper()
        subject = request.form.get("subject", "General")

        if not name or not roll_no or not rubric_id:
            return jsonify({"error": "Please fill in all required fields."}), 400

        # Check if image uploaded
        if "image" not in request.files:
            return jsonify({"error": "No image file uploaded."}), 400

        file = request.files["image"]
        if file.filename == "":
            return jsonify({"error": "No image selected."}), 400

        if not allowed_file(file.filename):
            return jsonify({"error": "Invalid file type. Please upload PNG, JPG, or JPEG."}), 400

        # Load rubric
        rubric_path = os.path.join(RUBRIC_FOLDER, f"{rubric_id}.json")
        if not os.path.exists(rubric_path):
            return jsonify({"error": f"Rubric ID '{rubric_id}' not found. Please check the ID."}), 404

        with open(rubric_path, "r", encoding="utf-8") as f:
            rubric_data = json.load(f)

        # Save uploaded image
        eval_id = uuid.uuid4().hex[:8].upper()
        file_ext = file.filename.rsplit(".", 1)[1].lower()
        image_filename = f"{eval_id}.{file_ext}"
        image_path = os.path.join(UPLOAD_FOLDER, image_filename)
        file.save(image_path)

        # ===== M1: Image Quality Check =====
        quality_result = check_quality(image_path)
        if quality_result["status"] == "fail":
            return jsonify({
                "error": quality_result["details"]["message"],
                "quality_check": quality_result
            }), 400

        # ===== M2: VLM Extraction (Gemini) =====
        extraction_result = extract_text(image_path)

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
                "image_path": image_path,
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
            extraction_result, rubric_data, image_path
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

        return _run_full_pipeline(
            eval_id, student_info["name"], student_info["roll_no"], student_info["subject"],
            extraction_result, rubric_data, partial_data["image_path"]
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

def _run_full_pipeline(eval_id, name, roll_no, subject, extraction_result, rubric_data, image_path):
    """
    Run the full evaluation pipeline (M4→M5→M6→M7→M8).

    Returns JSON response with eval_id and status.
    """
    student_info = {"name": name, "roll_no": roll_no, "subject": subject}

    # ===== M4: Rubric Decomposition =====
    rubric_criteria = decompose_rubric(
        rubric_data["question"],
        rubric_data["answer_key"],
        rubric_data["total_marks"],
        rubric_data.get("steps", [])
    )

    # ===== M5: Semantic Evaluation =====
    evaluation_results = evaluate_answer(
        extraction_result["extracted_text"],
        extraction_result.get("diagram_description", "No diagrams found"),
        rubric_criteria,
        rubric_data["total_marks"],
        answer_key=rubric_data.get("answer_key", "")
    )

    # ===== M6: XAI Generation =====
    xai_results = generate_explanations(evaluation_results, extraction_result["extracted_text"])

    # ===== M7: Cognitive Gap Analysis =====
    cognitive_results = analyze_cognitive_gap(evaluation_results, rubric_criteria)

    # ===== M8: PDF Report Generation =====
    pdf_path = os.path.join(REPORT_FOLDER, f"{eval_id}.pdf")
    generate_report(student_info, evaluation_results, xai_results, cognitive_results, pdf_path)

    # Save complete results
    complete_results = {
        "eval_id": eval_id,
        "student_info": student_info,
        "rubric_id": rubric_data["rubric_id"],
        "extraction": {
            "text": extraction_result["extracted_text"],
            "diagram": extraction_result.get("diagram_description", ""),
            "confidence": extraction_result.get("confidence_score", 0)
        },
        "rubric_criteria": rubric_criteria,
        "evaluation": evaluation_results,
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
        "total_marks": evaluation_results["total_marks"],
        "max_total": evaluation_results["max_total"],
        "percentage": evaluation_results["percentage"],
        "grade": evaluation_results["grade"],
        "message": "Evaluation complete! Redirecting to results..."
    })


# =================== RUN ===================

if __name__ == "__main__":
    print("\n" + "=" * 50)
    print("  VisionGrade — AI Paper Evaluator")
    print("  Running on: http://localhost:5000")
    print("=" * 50 + "\n")
    app.run(debug=True, port=5000)
