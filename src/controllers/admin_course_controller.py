import os
import secrets

from flask import Blueprint, render_template
from flask import request, abort, redirect, url_for

from src.models.admin_course import get_all_courses
from src.models.admin_course import get_all_sections
from src.models.admin_course import add_course


admin_course_bp = Blueprint(
    "admin_course",
    __name__,
    url_prefix="/admin"
)

test_csrf_token = secrets.token_urlsafe(32)


@admin_course_bp.before_request
def check_admin():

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


@admin_course_bp.route(
    "/courses/add",
    methods=["GET", "POST"]
)
def create_course():

    error = None

    if request.method == "POST":

        if request.form.get("csrf_token") != test_csrf_token:
            abort(403)

        code = request.form.get("code", "").strip().upper()

        title = request.form.get("title", "").strip()

        department = request.form.get(
            "department", ""
        ).strip()

        description = request.form.get(
            "description", ""
        ).strip()

        try:

            credits = int(request.form.get("credits", ""))

        except ValueError:

            credits = 0

        if not code or not title or not department:

            error = "Please complete all required fields."

        elif (
            len(code) > 100
            or len(title) > 100
            or len(department) > 100
            or len(description) > 500
        ):

            error = "One or more fields are too long."

        elif not 1 <= credits <= 2147483647:

            error = "Credit hours must be a positive integer."

        else:

            success = add_course(
                code,
                title,
                department,
                credits,
                description
            )

            if success:

                return redirect(
                    url_for("admin_course.manage_courses")
                )

            error = "Course could not be added. Check if the code already exists."

    return render_template(
        "admin_course_form.html",
        error=error,
        csrf_token=test_csrf_token
    )