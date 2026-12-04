from flask import Blueprint, render_template, request, redirect, url_for, session
from models.profile_model import (
    VALID_GRADES, get_student_profile, update_student_profile,
    get_completed_courses, add_completed_course
)

profile_bp = Blueprint("profile", __name__)

@profile_bp.route("/student/profile", methods=["GET", "POST"])
def profile():
    if session.get("role") != "Student":
        return redirect(url_for("auth.login"))

    user_id = session["userID"]
    student = get_student_profile(user_id)
    message, error = None, None

    if request.method == "POST":
        action = request.form.get("action")
        if action == "update_profile":
            full_name = request.form.get("fullName", "").strip()
            level = int(request.form.get("level", 1))
            error = update_student_profile(user_id, full_name, level)
            if not error:
                session["fullName"] = full_name
                message = "Profile updated successfully."
        elif action == "add_course":
            code = request.form.get("courseCode", "")
            credits = int(request.form.get("creditHours", 0) or 0)
            grade = request.form.get("grade", "")
            semester = request.form.get("semester", "")
            message, error = add_completed_course(student["studentNO"], code, credits, grade, semester)

        student = get_student_profile(user_id)

    courses = get_completed_courses(student["studentNO"])
    return render_template(
        "profile.html",
        student=student,
        courses=courses,
        grades=VALID_GRADES,
        message=message,
        error=error,
    )