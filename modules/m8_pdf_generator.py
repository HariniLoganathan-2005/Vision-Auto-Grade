"""
M8 — PDF Report Generator
Generates a downloadable PDF marksheet with evaluation results,
explanations, and study recommendations using FPDF2.
"""

import os
from datetime import datetime
from fpdf import FPDF


class VisionGradeReport(FPDF):
    """Custom PDF class for VisionGrade reports."""

    def header(self):
        self.set_font("Helvetica", "B", 16)
        self.set_text_color(45, 55, 72)
        self.cell(0, 10, "VisionGrade", align="C", new_x="LMARGIN", new_y="NEXT")
        self.set_font("Helvetica", "I", 10)
        self.set_text_color(113, 128, 150)
        self.cell(0, 6, "Semantic Confidence-Aware Paper Evaluator", align="C", new_x="LMARGIN", new_y="NEXT")
        self.line(10, self.get_y() + 2, 200, self.get_y() + 2)
        self.ln(6)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(160, 160, 160)
        self.cell(0, 10, f"Page {self.page_no()}/{{nb}}", align="C")


def generate_report(student_info, evaluation_results, xai_results, cognitive_results, output_path):
    """
    Generate a complete PDF evaluation report.

    Args:
        student_info: {"name": str, "roll_no": str, "subject": str}
        evaluation_results: Results from M5
        xai_results: Results from M6
        cognitive_results: Results from M7
        output_path: Path to save the PDF file

    Returns:
        str: Path to the generated PDF
    """
    pdf = VisionGradeReport()
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=20)

    # =================== PAGE 1: Score Summary ===================
    pdf.add_page()

    # Student info section
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(45, 55, 72)
    pdf.cell(0, 8, "Student Information", new_x="LMARGIN", new_y="NEXT")
    pdf.set_draw_color(200, 200, 200)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(3)

    pdf.set_font("Helvetica", "", 11)
    info_items = [
        ("Student Name", student_info.get("name", "N/A")),
        ("Roll Number", student_info.get("roll_no", "N/A")),
        ("Subject", student_info.get("subject", "N/A")),
        ("Date", datetime.now().strftime("%d %B %Y, %I:%M %p")),
    ]
    for label, value in info_items:
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(50, 7, f"{label}:", new_x="END")
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(0, 7, str(value), new_x="LMARGIN", new_y="NEXT")

    pdf.ln(5)

    # Score summary box
    total = evaluation_results.get("total_marks", 0)
    max_total = evaluation_results.get("max_total", 0)
    percentage = evaluation_results.get("percentage", 0)
    grade = evaluation_results.get("grade", "N/A")

    pdf.set_fill_color(240, 244, 248)
    pdf.rect(10, pdf.get_y(), 190, 35, style="F")

    y_start = pdf.get_y() + 5
    pdf.set_xy(15, y_start)
    pdf.set_font("Helvetica", "B", 24)
    pdf.set_text_color(45, 55, 72)
    pdf.cell(50, 12, f"{total} / {max_total}", new_x="END")

    pdf.set_font("Helvetica", "", 12)
    pdf.cell(40, 12, f"({percentage}%)", new_x="END")

    # Grade badge
    grade_colors = {
        "A+": (34, 197, 94), "A": (34, 197, 94),
        "B": (59, 130, 246), "C": (245, 158, 11),
        "D": (249, 115, 22), "F": (239, 68, 68)
    }
    r, g, b = grade_colors.get(grade, (107, 114, 128))
    pdf.set_fill_color(r, g, b)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(30, 12, f"Grade {grade}", align="C", fill=True)

    pdf.set_text_color(45, 55, 72)
    pdf.set_y(y_start + 35)
    pdf.ln(5)

    # =================== PAGE 2: Score Breakdown ===================
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "Score Breakdown", new_x="LMARGIN", new_y="NEXT")
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(3)

    # Table header
    pdf.set_fill_color(45, 55, 72)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 9)
    col_widths = [12, 85, 20, 22, 22, 29]
    headers = ["#", "Criterion", "Level", "Max", "Awarded", "Status"]
    for i, header in enumerate(headers):
        pdf.cell(col_widths[i], 8, header, border=1, fill=True, align="C", new_x="END")
    pdf.ln()

    # Table rows
    pdf.set_text_color(45, 55, 72)
    for result in evaluation_results.get("sub_criteria_results", []):
        awarded = result["marks_awarded"]
        max_m = result["max_marks"]

        if awarded == max_m:
            pdf.set_fill_color(220, 252, 231)  # Green
            status = "Full"
        elif awarded > 0:
            pdf.set_fill_color(254, 249, 195)  # Yellow
            status = "Partial"
        else:
            pdf.set_fill_color(254, 226, 226)  # Red
            status = "Missed"

        pdf.set_font("Helvetica", "", 8)

        # Truncate criterion if too long
        criterion_text = result["criterion"]
        if len(criterion_text) > 50:
            criterion_text = criterion_text[:47] + "..."

        row_data = [
            str(result["step_no"]),
            criterion_text,
            result.get("blooms_level", "")[:3],
            str(max_m),
            str(awarded),
            status
        ]

        for i, data in enumerate(row_data):
            align = "C" if i != 1 else "L"
            pdf.cell(col_widths[i], 7, data, border=1, fill=True, align=align, new_x="END")
        pdf.ln()

    # Total row
    pdf.set_fill_color(45, 55, 72)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(97, 8, "TOTAL", border=1, fill=True, align="R", new_x="END")
    pdf.cell(20, 8, "", border=1, fill=True, new_x="END")
    pdf.cell(22, 8, str(max_total), border=1, fill=True, align="C", new_x="END")
    pdf.cell(22, 8, str(total), border=1, fill=True, align="C", new_x="END")
    pdf.cell(29, 8, f"{percentage}%", border=1, fill=True, align="C")
    pdf.ln(12)

    # =================== PAGE 3: Detailed Feedback ===================
    pdf.add_page()
    pdf.set_text_color(45, 55, 72)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "Detailed Feedback", new_x="LMARGIN", new_y="NEXT")
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(3)

    # Step summaries
    step_summaries = xai_results.get("step_summaries", [])
    for summary in step_summaries:
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(59, 130, 246)
        pdf.cell(0, 6, f"Step {summary.get('step_no', '?')}:", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 9)
        pdf.set_text_color(75, 85, 99)
        pdf.multi_cell(0, 5, summary.get("summary", ""), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(3)

    # Overall summary
    pdf.ln(5)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(45, 55, 72)
    pdf.cell(0, 8, "Overall Assessment", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(75, 85, 99)
    answer_summary = xai_results.get("answer_summary", "No summary available.")
    pdf.multi_cell(0, 5, answer_summary, new_x="LMARGIN", new_y="NEXT")

    # =================== PAGE 4: Cognitive Analysis ===================
    pdf.add_page()
    pdf.set_text_color(45, 55, 72)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "Cognitive Gap Analysis", new_x="LMARGIN", new_y="NEXT")
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(3)

    # Bloom's level achieved
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(60, 7, "Highest Bloom's Level:", new_x="END")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(59, 130, 246)
    pdf.cell(0, 7, cognitive_results.get("highest_blooms_achieved", "N/A"), new_x="LMARGIN", new_y="NEXT")

    pdf.set_text_color(45, 55, 72)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(60, 7, "Gap Type:", new_x="END")
    pdf.set_font("Helvetica", "", 10)
    gap_type = cognitive_results.get("gap_type", "N/A")
    if "No" in gap_type:
        pdf.set_text_color(34, 197, 94)
    else:
        pdf.set_text_color(239, 68, 68)
    pdf.cell(0, 7, gap_type, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)

    # Strong areas
    pdf.set_text_color(45, 55, 72)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 7, "Strong Areas:", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(34, 197, 94)
    for area in cognitive_results.get("strong_areas", []):
        pdf.cell(5, 5, "", new_x="END")
        pdf.cell(0, 5, f"+ {area}", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(3)

    # Weak areas
    pdf.set_text_color(45, 55, 72)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 7, "Areas Needing Improvement:", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(239, 68, 68)
    for area in cognitive_results.get("weak_areas", []):
        pdf.cell(5, 5, "", new_x="END")
        pdf.cell(0, 5, f"- {area}", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(5)

    # Study recommendations
    pdf.set_text_color(45, 55, 72)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 7, "Study Recommendations:", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(75, 85, 99)
    for i, rec in enumerate(cognitive_results.get("recommendations", []), 1):
        pdf.cell(5, 6, "", new_x="END")
        pdf.multi_cell(0, 5, f"{i}. {rec}", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1)

    # Timestamp
    pdf.ln(10)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(160, 160, 160)
    pdf.cell(0, 5, f"Report generated: {datetime.now().strftime('%d %B %Y at %I:%M %p')}", align="C",
             new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 5, "Evaluated by VisionGrade AI System", align="C")

    # Save PDF
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    pdf.output(output_path)

    return output_path
