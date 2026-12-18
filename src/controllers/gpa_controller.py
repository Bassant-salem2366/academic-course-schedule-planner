from flask import Blueprint, render_template, request, redirect, url_for, session
from models.profile_model import get_student_profile
from models.gpa_model import GRADE_POINTS, calculate_gpa_summary, calculate_target_gpa

gpa_bp = Blueprint("gpa", __name__)


@gpa_bp.route("/student/gpa", methods=["GET", "POST"])
def gpa():
    if session.get("role") != "Student":
        return redirect(url_for("auth.login"))

    student = get_student_profile(session["userID"])
    expected_items = []
    target_result = None

    if request.method == "POST":
        if request.form.get("action") == "target":
            summary = calculate_gpa_summary(student["studentNO"])
            try:
                target_gpa = float(request.form.get("target_gpa", ""))
                remaining_credits = int(request.form.get("remaining_credits", ""))
                target_result = calculate_target_gpa(
                    summary["cumulative_gpa"],
                    summary["total_credits"],
                    target_gpa,
                    remaining_credits,
                )
            except ValueError:
                target_result = {
                    "status": "error",
                    "message": "Please enter a valid target GPA and integer remaining credits.",
                }
        else:
            credits_list = request.form.getlist("exp_credits")
            grades_list = request.form.getlist("exp_grade")
            for cr, gr in zip(credits_list, grades_list):
                if cr.strip() and gr in GRADE_POINTS:
                    try:
                        expected_items.append((int(cr), gr))
                    except ValueError:
                        continue
            summary = calculate_gpa_summary(student["studentNO"], expected_items)
    else:
        summary = calculate_gpa_summary(student["studentNO"])

    return render_template(
        "gpa.html",
        student=student,
        summary=summary,
        target_result=target_result,
        grades=list(GRADE_POINTS.keys()),
    )