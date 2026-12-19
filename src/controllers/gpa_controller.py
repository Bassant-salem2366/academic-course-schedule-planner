from flask import Blueprint, render_template, request, redirect, url_for, session
from models.profile_model import get_student_profile
from models.gpa_model import GRADE_POINTS, calculate_gpa_summary, calculate_target_gpa
from services.gpa_scenarios import SqlGpaScenarioRepository

gpa_bp = Blueprint("gpa", __name__)
scenario_repo = SqlGpaScenarioRepository()


@gpa_bp.route("/student/gpa", methods=["GET", "POST"])
def gpa():
    if session.get("role") != "Student":
        return redirect(url_for("auth.login"))

    student = get_student_profile(session["userID"])
    student_no = student["studentNO"]
    expected_items = []
    target_result = None
    scenario_message = None
    scenario_error = None
    comparison = None

    if request.method == "POST":
        action = request.form.get("action")
        if action == "target":
            summary = calculate_gpa_summary(student_no)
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
        elif action == "save_scenario":
            summary = calculate_gpa_summary(student_no)
            scenario_name = request.form.get("scenario_name", "").strip()
            credits_list = request.form.getlist("exp_credits")
            grades_list = request.form.getlist("exp_grade")
            for cr, gr in zip(credits_list, grades_list):
                if cr.strip() and gr in GRADE_POINTS:
                    try:
                        expected_items.append((int(cr), gr))
                    except ValueError:
                        continue
            try:
                saved = scenario_repo.save_scenario(
                    student_no,
                    scenario_name,
                    summary["cumulative_gpa"],
                    summary["total_credits"],
                    expected_items,
                )
                scenario_message = (
                    f"Saved scenario '{saved['name']}' (Projected GPA: {saved['projected_gpa']})."
                )
            except ValueError as exc:
                scenario_error = str(exc)
        elif action == "compare_scenarios":
            summary = calculate_gpa_summary(student_no)
            name_a = request.form.get("scenario_a", "")
            name_b = request.form.get("scenario_b", "")
            try:
                comparison = scenario_repo.compare_scenarios(student_no, name_a, name_b)
            except KeyError as exc:
                scenario_error = str(exc)
        else:
            credits_list = request.form.getlist("exp_credits")
            grades_list = request.form.getlist("exp_grade")
            for cr, gr in zip(credits_list, grades_list):
                if cr.strip() and gr in GRADE_POINTS:
                    try:
                        expected_items.append((int(cr), gr))
                    except ValueError:
                        continue
            summary = calculate_gpa_summary(student_no, expected_items)
    else:
        summary = calculate_gpa_summary(student_no)

    saved_scenarios = scenario_repo.list_scenarios(student_no)

    return render_template(
        "gpa.html",
        student=student,
        summary=summary,
        target_result=target_result,
        grades=list(GRADE_POINTS.keys()),
        saved_scenarios=saved_scenarios,
        scenario_message=scenario_message,
        scenario_error=scenario_error,
        comparison=comparison,
    )