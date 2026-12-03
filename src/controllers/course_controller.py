from flask import Blueprint, render_template
from src.models.course import get_catalog


course_bp = Blueprint("course", __name__)


@course_bp.route("/courses")
def catalog():

    semester, courses = get_catalog()

    return render_template(
        "course_catalog.html",
        semester=semester,
        courses=courses
    )