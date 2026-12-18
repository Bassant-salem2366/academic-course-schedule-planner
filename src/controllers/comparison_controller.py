from flask import Blueprint, render_template
from flask import request, session, abort, current_app

from src.repositories.academic_repository import AcademicDataRepository

from src.services.section_comparison import (
    group_sections,
    compare_sections
)


comparison_bp = Blueprint("comparison", __name__)


@comparison_bp.route("/courses/<code>/compare")
def compare(code):

    if session.get("role") != "Student":

        abort(403)

    if session.get("userID") is None:

        abort(403)

    repository = current_app.config.get(
        "ACADEMIC_REPOSITORY"
    )

    if repository is None:

        repository = AcademicDataRepository()

    try:

        course, prerequisites, rows, semester = \
            repository.get_course_details(code)

    except Exception:

        current_app.logger.exception(
            "Could not load sections."
        )

        abort(503, "Section data is unavailable.")

    if course is None:

        abort(404)

    if course.CourseStatus != "Active":

        abort(404)

    sections = group_sections(rows)

    first = request.args.get("first", type=int)
    second = request.args.get("second", type=int)

    result = None
    error = None

    if "first" in request.args or "second" in request.args:

        result, error = compare_sections(
            sections,
            first,
            second
        )

    return render_template(
        "section_comparison.html",
        course=course,
        semester=semester,
        sections=sections,
        first=first,
        second=second,
        result=result,
        error=error
    )