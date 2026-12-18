import secrets

from flask import Blueprint, render_template
from flask import request, session, abort
from flask import redirect, url_for, flash, current_app

from src.repositories.academic_repository import AcademicDataRepository
from src.services.favorites import validate_course_code, is_favorite


favorites_bp = Blueprint("favorites", __name__)


@favorites_bp.route(
    "/student/favorites",
    methods=["GET", "POST"]
)
def favorite_courses():

    if session.get("role") != "Student":

        abort(403)

    if session.get("userID") is None:

        abort(403)

    if "favorites_csrf" not in session:

        session["favorites_csrf"] = secrets.token_urlsafe(32)

    if request.method == "POST":

        token = request.form.get("csrf_token", "")

        if not secrets.compare_digest(
            token.encode(),
            session["favorites_csrf"].encode()
        ):

            abort(403)

    repository = current_app.config.get(
        "FAVORITES_REPOSITORY"
    )

    selected_code = validate_course_code(
        request.args.get("course", "")
    ) or ""

    if repository is None:

        if request.method == "POST":

            abort(503, "Favorites service unavailable.")

        return render_template(
            "favorites.html",
            courses=[],
            available=False,
            selected_code=selected_code,
            csrf_token=session["favorites_csrf"]
        )

    academic_repository = current_app.config.get(
        "ACADEMIC_REPOSITORY"
    )

    if academic_repository is None:

        academic_repository = AcademicDataRepository()

    try:

        student = academic_repository.get_student_profile(
            session["userID"]
        )

    except Exception:

        abort(503, "Student profile unavailable.")

    if student is None:

        abort(403)

    student_id = student["studentNO"]

    try:

        courses = repository.list_favorites(student_id)

    except Exception:

        abort(503, "Could not load favorite courses.")

    if courses is None:

        abort(503, "Favorites service unavailable.")

    if request.method == "POST":

        action = request.form.get("action", "")

        code = validate_course_code(
            request.form.get("course_code", "")
        )

        if code is None:

            abort(400)

        if action not in ("add", "remove"):

            abort(400)

        try:

            if action == "add":

                if is_favorite(courses, code):

                    flash("Course is already in favorites.", "error")

                else:

                    course, _, _, _ = \
                        academic_repository.get_course_details(code)

                    if course is None or course.CourseStatus != "Active":

                        flash("Course is unavailable.", "error")

                    else:

                        success, message = repository.add_favorite(
                            student_id,
                            code
                        )

                        flash(
                            message,
                            "success" if success else "error"
                        )

            else:

                if not is_favorite(courses, code):

                    flash("Course is not in favorites.", "error")

                else:

                    success, message = repository.remove_favorite(
                        student_id,
                        code
                    )

                    flash(
                        message,
                        "success" if success else "error"
                    )

        except Exception:

            current_app.logger.exception(
                "Favorites operation failed."
            )

            flash("Could not update favorites.", "error")

        return redirect(
            url_for("favorites.favorite_courses")
        )

    return render_template(
        "favorites.html",
        courses=courses,
        available=True,
        selected_code=selected_code,
        csrf_token=session["favorites_csrf"]
    )