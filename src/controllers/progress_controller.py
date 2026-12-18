from flask import Blueprint, render_template
from flask import session, abort, current_app

from src.repositories.academic_repository import AcademicDataRepository

from src.services.degree_progress import calculate_credit_progress
from src.services.degree_progress import get_degree_progress


progress_bp = Blueprint("progress", __name__)


@progress_bp.route("/student/progress")
def degree_progress():

    if session.get("role") != "Student":

        abort(403)

    if session.get("userID") is None:

        abort(403)

    repository = current_app.config.get("ACADEMIC_REPOSITORY")

    if repository is None:

        repository = AcademicDataRepository()

    progress = None
    message = None

    try:

        student = repository.get_student_profile(
            session["userID"]
        )

        if student is None:

            message = "Student profile is unavailable."

        else:

            credits = calculate_credit_progress(
                student["earnedCredits"],
                student["requiredCredits"]
            )

            progress = {
                "program": student["programName"],
                "credits": credits,
                "courses": []
            }

            provider = current_app.config.get(
                "DEGREE_PROGRESS_PROVIDER"
            )

            if provider is None:

                message = "Program course data is not available yet."

            else:

                program_courses, current_courses, rules_by_course = \
                    provider(student["studentNO"])

                completed_courses = repository.get_completed_courses(
                    student["studentNO"]
                )

                progress = get_degree_progress(
                    student,
                    program_courses,
                    completed_courses,
                    current_courses,
                    rules_by_course
                )

    except Exception:

        current_app.logger.exception(
            "Could not load degree progress"
        )

        message = "Degree progress data is currently unavailable."

    return render_template(
        "degree_progress.html",
        progress=progress,
        message=message
    )