from flask import Blueprint, render_template, request, abort

from src.models.course import get_catalog
from src.models.course import get_course_details


course_bp = Blueprint("course", __name__)


@course_bp.route("/courses")
def catalog():

    search = request.args.get("q", "").strip()

    semester, courses = get_catalog(search)

    return render_template(
        "course_catalog.html",
        semester=semester,
        courses=courses,
        search=search
    )


@course_bp.route("/courses/<code>")
def details(code):

    course, prerequisites, sections, semester = \
        get_course_details(code)

    if course is None:
        abort(404)

    return render_template(
        "course_details.html",
        course=course,
        prerequisites=prerequisites,
        sections=sections,
        semester=semester
    )