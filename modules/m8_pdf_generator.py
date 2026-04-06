"""
M8 — PDF Report Generator
Generates a downloadable PDF marksheet with evaluation results,
explanations, and study recommendations using FPDF2.
Supports multi-question rubrics with per-question score breakdowns.
"""

import os
from datetime import datetime
from fpdf import FPDF


# Full usable width = 210 - 10 - 10 = 190mm
PAGE_WIDTH = 190


class VisionGradeReport(FPDF):
    """Custom PDF class for VisionGrade reports."""

    def header(self):
        self.set_font("Helvetica", "B", 18)
        self.set_text_color(45, 55, 72)
        self.cell(0, 10, "VisionGrade", align="C", new_x="LMARGIN", new_y="NEXT")
        self.set_font("Helvetica", "I", 10)
        self.set_text_color(113, 128, 150)
        self.cell(0, 6, "AI-Powered Exam Evaluation Report", align="C", new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(99, 102, 241)
        self.set_line_width(0.5)
        self.line(10, self.get_y() + 2, 200, self.get_y() + 2)
        self.set_line_width(0.2)
        self.ln(8)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(160, 160, 160)
        self.cell(0, 10, f"Page {self.page_no()}/{{nb}}", align="C")

    def section_title(self, title):
        """Render a consistent section title with underline."""
        self.set_font("Helvetica", "B", 13)
        self.set_text_color(45, 55, 72)
        self.cell(0, 10, title, new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(200, 200, 200)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(4)

    def sub_title(self, title, color=(59, 130, 246)):
        """Render a sub-section title."""
        self.set_font("Helvetica", "B", 11)
        self.set_text_color(*color)
        self.cell(0, 8, _safe_text(title), new_x="LMARGIN", new_y="NEXT")
        self.set_text_color(45, 55, 72)


def _safe_text(text):
    """Clean text for PDF output — replace problematic characters."""
    if not isinstance(text, str):
        text = str(text)
    replacements = {
        '\u2018': "'", '\u2019': "'", '\u201c': '"', '\u201d': '"',
        '\u2013': '-', '\u2014': '-', '\u2026': '...', '\u2022': '*',
        '\u00a0': ' ', '\u2192': '->', '\u2190': '<-',
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text.encode('latin-1', errors='replace').decode('latin-1')


def generate_report(student_info, evaluation_results, xai_results, cognitive_results, output_path):
    """
    Generate a complete PDF evaluation report.
    """
    pdf = VisionGradeReport()
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=20)

    question_results = evaluation_results.get("question_results", [])
    has_multi_questions = len(question_results) > 1

    total = evaluation_results.get("total_marks", 0)
    max_total = evaluation_results.get("max_total", 0)
    percentage = evaluation_results.get("percentage", 0)
    grade = evaluation_results.get("grade", "N/A")

    # =================== PAGE 1: Score Summary ===================
    pdf.add_page()

    # --- Student info ---
    pdf.section_title("Student Information")

    info_items = [
        ("Student Name", student_info.get("name", "N/A")),
        ("Roll Number", student_info.get("roll_no", "N/A")),
        ("Subject", student_info.get("subject", "N/A")),
        ("Date", datetime.now().strftime("%d %B %Y, %I:%M %p")),
    ]
    for label, value in info_items:
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(45, 7, f"{label}:", new_x="END")
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(0, 7, _safe_text(str(value)), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(6)

    # --- Overall Score Box ---
    pdf.set_fill_color(240, 244, 248)
    box_y = pdf.get_y()
    pdf.rect(10, box_y, PAGE_WIDTH, 30, style="F")

    pdf.set_xy(15, box_y + 4)
    pdf.set_font("Helvetica", "B", 28)
    pdf.set_text_color(45, 55, 72)
    pdf.cell(60, 14, f"{total} / {max_total}", new_x="END")

    pdf.set_font("Helvetica", "", 14)
    pdf.set_text_color(100, 116, 139)
    pdf.cell(40, 14, f"({percentage}%)", new_x="END")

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
    pdf.cell(35, 14, f"  {grade}  ", align="C", fill=True)

    pdf.set_text_color(45, 55, 72)
    pdf.set_y(box_y + 35)

    # --- Question-wise Summary Table (if multi-question) ---
    if has_multi_questions:
        pdf.ln(3)
        pdf.section_title("Question-wise Summary")

        # Columns: Q.No | Question | Max | Scored | %  -> must sum to PAGE_WIDTH (190)
        q_cols = [25, 95, 25, 25, 20]
        q_headers = ["Q. No", "Question", "Max", "Scored", "%"]

        # Header row
        pdf.set_fill_color(45, 55, 72)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 10)
        for i, h in enumerate(q_headers):
            pdf.cell(q_cols[i], 9, h, border=1, fill=True, align="C", new_x="END")
        pdf.ln()

        # Data rows
        pdf.set_font("Helvetica", "", 9)
        for qr in question_results:
            q_pct = qr.get("percentage", 0)
            if qr["marks_awarded"] == qr["max_marks"]:
                pdf.set_fill_color(220, 252, 231)
            elif qr["marks_awarded"] > 0:
                pdf.set_fill_color(254, 249, 195)
            else:
                pdf.set_fill_color(254, 226, 226)

            q_text = _safe_text(qr.get("question_text", ""))
            if len(q_text) > 55:
                q_text = q_text[:52] + "..."

            pdf.set_text_color(45, 55, 72)
            row = [
                _safe_text(str(qr["question_no"])),
                q_text,
                str(qr["max_marks"]),
                str(qr["marks_awarded"]),
                f"{q_pct}%"
            ]
            for i, data in enumerate(row):
                align = "L" if i == 1 else "C"
                pdf.cell(q_cols[i], 8, data, border=1, fill=True, align=align, new_x="END")
            pdf.ln()

        # Total row for question summary
        pdf.set_fill_color(45, 55, 72)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(q_cols[0] + q_cols[1], 9, "TOTAL", border=1, fill=True, align="R", new_x="END")
        pdf.cell(q_cols[2], 9, str(max_total), border=1, fill=True, align="C", new_x="END")
        pdf.cell(q_cols[3], 9, str(total), border=1, fill=True, align="C", new_x="END")
        pdf.cell(q_cols[4], 9, f"{percentage}%", border=1, fill=True, align="C")
        pdf.ln(8)

    # =================== PAGE 2: Detailed Score Breakdown ===================
    pdf.add_page()
    pdf.section_title("Detailed Score Breakdown")

    if has_multi_questions:
        for qr in question_results:
            if pdf.get_y() > 200:
                pdf.add_page()

            q_title = f"Question {qr['question_no']}: {qr.get('question_text', '')[:70]}"
            pdf.sub_title(q_title)

            pdf.set_font("Helvetica", "", 9)
            pdf.set_text_color(100, 116, 139)
            pdf.cell(0, 6, f"Score: {qr['marks_awarded']}/{qr['max_marks']} ({qr.get('percentage', 0)}%)", new_x="LMARGIN", new_y="NEXT")
            pdf.ln(2)

            _render_criteria_table(pdf, qr.get("sub_criteria", []))

            # Per-question subtotal
            pdf.set_fill_color(60, 70, 90)
            pdf.set_text_color(255, 255, 255)
            pdf.set_font("Helvetica", "B", 9)
            sub_cols = _get_criteria_col_widths()
            sub_span = sub_cols[0] + sub_cols[1] + sub_cols[2]  # # + Criterion + Level
            pdf.cell(sub_span, 8, f"Subtotal Q{_safe_text(str(qr['question_no']))}", border=1, fill=True, align="R", new_x="END")
            pdf.cell(sub_cols[3], 8, str(qr["max_marks"]), border=1, fill=True, align="C", new_x="END")
            pdf.cell(sub_cols[4], 8, str(qr["marks_awarded"]), border=1, fill=True, align="C", new_x="END")
            pct_str = f"{qr.get('percentage', 0)}%"
            pdf.cell(sub_cols[5], 8, pct_str, border=1, fill=True, align="C")
            pdf.ln(10)
    else:
        _render_criteria_table(pdf, evaluation_results.get("sub_criteria_results", []))
        pdf.ln(3)

    # Grand Total row (always)
    if pdf.get_y() > 250:
        pdf.add_page()

    g_cols = _get_criteria_col_widths()
    g_span = g_cols[0] + g_cols[1] + g_cols[2]
    pdf.set_fill_color(45, 55, 72)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(g_span, 10, "GRAND TOTAL", border=1, fill=True, align="R", new_x="END")
    pdf.cell(g_cols[3], 10, str(max_total), border=1, fill=True, align="C", new_x="END")
    pdf.cell(g_cols[4], 10, str(total), border=1, fill=True, align="C", new_x="END")
    pdf.cell(g_cols[5], 10, f"{percentage}%", border=1, fill=True, align="C")
    pdf.ln(10)

    # =================== PAGE 3: Detailed Feedback ===================
    pdf.add_page()
    pdf.section_title("Detailed Feedback")

    # Per-question summaries
    question_summaries = xai_results.get("question_summaries", [])
    if question_summaries:
        for qs in question_summaries:
            if pdf.get_y() > 250:
                pdf.add_page()
            pdf.sub_title(f"Question {qs.get('question_no', '?')}:")
            pdf.set_font("Helvetica", "", 10)
            pdf.set_text_color(75, 85, 99)
            pdf.multi_cell(0, 5.5, _safe_text(qs.get("summary", "")), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(4)

    # Step summaries
    step_summaries = xai_results.get("step_summaries", [])
    if step_summaries:
        if question_summaries:
            pdf.ln(2)
            pdf.set_draw_color(220, 220, 220)
            pdf.line(10, pdf.get_y(), 200, pdf.get_y())
            pdf.ln(4)

        pdf.set_font("Helvetica", "B", 12)
        pdf.set_text_color(45, 55, 72)
        pdf.cell(0, 8, "Step-by-Step Feedback", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)

        for summary in step_summaries:
            if pdf.get_y() > 250:
                pdf.add_page()
            q_label = f"Q{summary.get('question_no', '')} - " if summary.get('question_no') else ""
            pdf.set_font("Helvetica", "B", 10)
            pdf.set_text_color(59, 130, 246)
            pdf.cell(0, 6, _safe_text(f"{q_label}Step {summary.get('step_no', '?')}:"), new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", "", 9)
            pdf.set_text_color(75, 85, 99)
            pdf.multi_cell(0, 5, _safe_text(summary.get("summary", "")), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(3)

    # Overall summary
    if pdf.get_y() > 230:
        pdf.add_page()

    pdf.ln(4)
    pdf.set_draw_color(99, 102, 241)
    pdf.set_line_width(0.3)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.set_line_width(0.2)
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(45, 55, 72)
    pdf.cell(0, 8, "Overall Assessment", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(75, 85, 99)
    answer_summary = xai_results.get("answer_summary", "No summary available.")
    pdf.multi_cell(0, 5.5, _safe_text(answer_summary), new_x="LMARGIN", new_y="NEXT")

    # =================== PAGE 4: Cognitive Analysis ===================
    pdf.add_page()
    pdf.section_title("Cognitive Gap Analysis")

    # Bloom's level
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(45, 55, 72)
    pdf.cell(55, 8, "Highest Bloom's Level:", new_x="END")
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(59, 130, 246)
    pdf.cell(0, 8, _safe_text(cognitive_results.get("highest_blooms_achieved", "N/A")), new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(45, 55, 72)
    pdf.cell(55, 8, "Gap Type:", new_x="END")
    gap_type = cognitive_results.get("gap_type", "N/A")
    pdf.set_font("Helvetica", "B", 11)
    if "No" in gap_type:
        pdf.set_text_color(34, 197, 94)
    else:
        pdf.set_text_color(239, 68, 68)
    pdf.cell(0, 8, _safe_text(gap_type), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(6)

    # Strong areas
    _render_area_list(pdf, "Strong Areas", cognitive_results.get("strong_areas", []), (34, 197, 94), "+")
    pdf.ln(4)

    # Weak areas
    _render_area_list(pdf, "Areas Needing Improvement", cognitive_results.get("weak_areas", []), (239, 68, 68), "-")
    pdf.ln(6)

    # Study recommendations
    pdf.set_text_color(45, 55, 72)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 8, "Study Recommendations", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(75, 85, 99)
    for i, rec in enumerate(cognitive_results.get("recommendations", []), 1):
        if pdf.get_y() > 260:
            pdf.add_page()
        pdf.cell(8, 6, "", new_x="END")
        pdf.multi_cell(0, 5.5, _safe_text(f"{i}. {rec}"), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)

    # Timestamp
    pdf.ln(15)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(160, 160, 160)
    pdf.cell(0, 5, f"Report generated: {datetime.now().strftime('%d %B %Y at %I:%M %p')}", align="C",
             new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 5, "Evaluated by VisionGrade AI System", align="C")

    # Save PDF
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    pdf.output(output_path)
    return output_path


# =================== TABLE HELPERS ===================

def _get_criteria_col_widths():
    """Return consistent column widths for criteria tables. Must sum to PAGE_WIDTH (190)."""
    # #(15) | Criterion(100) | Level(20) | Max(18) | Awarded(18) | Status(19) = 190
    return [15, 100, 20, 18, 18, 19]


def _render_criteria_table(pdf, criteria_results):
    """Render a full-width sub-criteria results table."""
    if not criteria_results:
        return

    col_widths = _get_criteria_col_widths()
    headers = ["#", "Criterion", "Level", "Max", "Scored", "Status"]

    # Table header
    pdf.set_fill_color(45, 55, 72)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 9)
    for i, header in enumerate(headers):
        pdf.cell(col_widths[i], 9, header, border=1, fill=True, align="C", new_x="END")
    pdf.ln()

    # Table rows
    for result in criteria_results:
        awarded = result.get("marks_awarded", 0)
        max_m = result.get("max_marks", 0)

        if awarded == max_m:
            pdf.set_fill_color(220, 252, 231)
            status = "Full"
        elif awarded > 0:
            pdf.set_fill_color(254, 249, 195)
            status = "Partial"
        else:
            pdf.set_fill_color(254, 226, 226)
            status = "Missed"

        pdf.set_text_color(45, 55, 72)
        pdf.set_font("Helvetica", "", 9)

        # Criterion text — allow more chars since column is wider now
        criterion_text = _safe_text(result.get("criterion", ""))
        if len(criterion_text) > 60:
            criterion_text = criterion_text[:57] + "..."

        row_data = [
            str(result.get("step_no", "")),
            criterion_text,
            _safe_text(result.get("blooms_level", "")[:3]),
            str(max_m),
            str(awarded),
            status
        ]

        for i, data in enumerate(row_data):
            align = "L" if i == 1 else "C"
            pdf.cell(col_widths[i], 8, data, border=1, fill=True, align=align, new_x="END")
        pdf.ln()


def _render_area_list(pdf, title, areas, color, prefix):
    """Render a titled list of strong/weak areas."""
    pdf.set_text_color(45, 55, 72)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 8, title, new_x="LMARGIN", new_y="NEXT")

    if not areas:
        pdf.set_font("Helvetica", "I", 9)
        pdf.set_text_color(160, 160, 160)
        pdf.cell(0, 6, "  None identified", new_x="LMARGIN", new_y="NEXT")
        return

    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(*color)
    for area in areas:
        pdf.cell(8, 6, "", new_x="END")
        pdf.cell(0, 6, _safe_text(f"{prefix} {area}"), new_x="LMARGIN", new_y="NEXT")
