from flask import Blueprint, render_template, request, abort
from flask import session, current_app

from src.repositories.academic_repository import AcademicDataRepository
from src.services.prerequisites import check_eligibility


course_bp = Blueprint("course", __name__)


@course_bp.route("/courses")
def catalog():

    repository = current_app.config.get("ACADEMIC_REPOSITORY")

    if repository is None:

        repository = AcademicDataRepository()

    search = request.args.get("q", "").strip()

    semester, courses = repository.get_catalog(search)

    return render_template(
        "course_catalog.html",
        semester=semester,
        courses=courses,
        search=search
    )


@course_bp.route("/courses/<code>")
def details(code):

    repository = current_app.config.get("ACADEMIC_REPOSITORY")

    if repository is None:

        repository = AcademicDataRepository()

    course, prerequisites, sections, semester = repository.get_course_details(code)

    if course is None:

        abort(404)

    eligibility = None
    missing_rules = []

    eligibility_message = "Log in as a student to check eligibility."

    if course.CourseStatus == "Archived":

        eligibility_message = "This course is archived."

    elif session.get("role") == "Student":

        user_id = session.get("userID")

        if user_id is not None:

            try:

                student = repository.get_student_profile(user_id)

                if student is not None:

                    completed_courses = repository.get_completed_courses(
                        student["studentNO"]
                    )

                    eligibility, missing_rules = check_eligibility(
                        prerequisites,
                        completed_courses
                    )

                    if eligibility:

                        eligibility_message = (
                            "You meet the academic requirements."
                        )

                    else:

                        eligibility_message = (
                            "Some academic requirements are missing."
                        )

                        possible_corequisites = []

                        for rule in missing_rules:

                            if rule.ruleType == "Corequisite":

                                if rule.minimumGrade is None:

                                    possible_corequisites.append(
                                        rule.requiredCourseCode
                                    )

                        possible, _ = check_eligibility(
                            prerequisites,
                            completed_courses,
                            possible_corequisites
                        )

                        if possible:

                            eligibility = None

                            eligibility_message = (
                                "Corequisite schedule check is pending."
                            )

                else:

                    eligibility_message = (
                        "Student profile is unavailable."
                    )

            except Exception:

                current_app.logger.exception(
                    "Could not check course eligibility"
                )

                eligibility = None
                missing_rules = []

                eligibility_message = (
                    "Eligibility check is currently unavailable."
                )

    return render_template(
        "course_details.html",
        course=course,
        prerequisites=prerequisites,
        sections=sections,
        semester=semester,
        eligibility=eligibility,
        missing_rules=missing_rules,
        eligibility_message=eligibility_message
    )