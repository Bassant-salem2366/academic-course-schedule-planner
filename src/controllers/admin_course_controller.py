import os

from flask import Blueprint, render_template, request, abort

from src.models.admin_course import get_all_courses
from src.models.admin_course import get_all_sections


admin_course_bp = Blueprint(
    "admin_course",
    __name__,
    url_prefix="/admin"
)


@admin_course_bp.before_request
def check_admin():

    # Temporary local testing only

    if (
        os.getenv("COURSECOMPASS_ADMIN_TEST") == "1"
        and request.remote_addr == "127.0.0.1"
    ):
        return

    abort(403)


@admin_course_bp.route("/courses")
def manage_courses():

    courses = get_all_courses()

    sections = get_all_sections()

    return render_template(
        "admin_courses.html",
        courses=courses,
        sections=sections
    )