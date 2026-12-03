from flask import Blueprint, render_template, request
from src.models.course import get_catalog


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
