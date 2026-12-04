from flask import Blueprint, render_template, request, redirect, url_for, session
from models.profile_model import get_student_profile
from models.gpa_model import GRADE_POINTS, calculate_gpa_summary

gpa_bp = Blueprint("gpa", __name__)

@gpa_bp.route("/student/gpa", methods=["GET", "POST"])
def gpa():
    if session.get("role") != "Student":
        return redirect(url_for("auth.login"))

    student = get_student_profile(session["userID"])
    expected_items = []

    if request.method == "POST":
        credits_list = request.form.getlist("exp_credits")
        grades_list = request.form.getlist("exp_grade")
        for cr, gr in zip(credits_list, grades_list):
            if cr.strip() and gr in GRADE_POINTS:
                expected_items.append((int(cr), gr))

    summary = calculate_gpa_summary(student["studentNO"], expected_items)
    return render_template(
        "gpa.html",
        student=student,
        summary=summary,
        grades=list(GRADE_POINTS.keys()),
    )