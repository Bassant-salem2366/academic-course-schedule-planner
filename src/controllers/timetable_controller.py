import secrets
from flask import Blueprint, redirect, render_template, url_for
from flask import session, request, abort, g, current_app

from controllers.RegistrationController import RegistrationController
from controllers.ScheduleController import ScheduleController

from db import get_connection
from models.CourseSection import CourseSection
from models.Enrollment import Enrollment
from models.RegistrationPolicy import RegistrationPolicy
from models.ScheduleDraft import ScheduleDraft
from models.profile_model import get_student_profile
from src.repositories.academic_repository import AcademicDataRepository
from src.repositories.registration_repositories import SqlEnrollmentRepository

timetable_bp = Blueprint("timetable", __name__)


@timetable_bp.before_request
def check_student():

    if session.get("role") != "Student":
        abort(403)

    if session.get("userID") is None:
        abort(403)

    if request.method == "POST":
        token = request.form.get("csrf_token", "")
        saved_token = session.get("timetable_csrf", "")

        if not saved_token or not secrets.compare_digest(
            token.encode(), saved_token.encode()
        ):
            abort(403)

    student = get_student_profile(session["userID"])

    if student is None:
        abort(403)

    g.student_id = str(student["studentNO"])
    g.user_id = session["userID"]
    g.student_email = student.get("universityEmail")


def load_state_from_db(student_id):

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute(
            "SELECT TOP 1 MinCredits, MaxCredits "
            "FROM dbo.RegistrationPolicy"
        )

        policy_row = cursor.fetchone()

        active_policy = (
            RegistrationPolicy(
                min_credits=policy_row[0],
                max_credits=policy_row[1]
            )
            if policy_row
            else RegistrationPolicy(
                min_credits=3,
                max_credits=18
            )
        )

        cursor.execute(
            """
            SELECT s.SectionId, s.CourseCode, s.CourseName,
                   s.Credits, s.DayOfWeek, s.StartTime,
                   s.EndTime, s.Capacity, s.EnrolledCount
            FROM dbo.ScheduleDrafts d
            JOIN dbo.ScheduleDraftItems i
                ON d.DraftId = i.DraftId
            JOIN dbo.CourseSections s
                ON i.SectionId = s.SectionId
            WHERE d.StudentId = ?
            """,
            (student_id,)
        )

        draft_sections = [
            CourseSection(
                r[0], r[1], r[2], r[3], r[4],
                r[5], r[6], r[7], r[8]
            )
            for r in cursor.fetchall()
        ]

        active_draft = ScheduleDraft(
            student_id=student_id,
            sections=draft_sections
        )

        cursor.execute(
            """
            SELECT StudentId, SectionId, Credits, Status
            FROM dbo.Enrollments
            WHERE StudentId = ?
            """,
            (student_id,)
        )

        active_enrollments = [
            Enrollment(
                student_id=r[0],
                section_id=r[1],
                credits=r[2],
                status=r[3].capitalize() if r[3] else "Confirmed"
            )
            for r in cursor.fetchall()
        ]

        return active_policy, active_draft, active_enrollments

    finally:
        conn.close()


@timetable_bp.route("/student/timetable")
def index():

    active_policy, active_draft, active_enrollments = (
        load_state_from_db(g.student_id)
    )

    schedule_controller = ScheduleController(
        policy=active_policy
    )

    conflicts = schedule_controller.detect_time_conflicts(
        active_draft.sections
    )

    conflict_section_ids = set()
    for c in conflicts:
        conflict_section_ids.add(c.section_a.section_id)
        conflict_section_ids.add(c.section_b.section_id)

    credit_status = schedule_controller.validate_credit_hours(
        active_draft,
        policy=active_policy
    )

    full_section_ids = {
        s.section_id for s in active_draft.sections if not s.has_available_seat()
    }

    if "timetable_csrf" not in session:
        session["timetable_csrf"] = secrets.token_urlsafe(32)

    return render_template(
        "TimetableView.html",
        draft=active_draft,
        policy=active_policy,
        conflicts=conflicts,
        conflict_section_ids=conflict_section_ids,
        full_section_ids=full_section_ids,
        credit_status=credit_status,
        enrollments=active_enrollments,
        message=session.pop("timetable_message", None),
        message_ok=session.pop("timetable_message_ok", True),
        csrf_token=session["timetable_csrf"]
    )


# FR-07: Add Course Section to Draft
@timetable_bp.route("/draft/add/<section_id>", methods=["POST"])
def add_draft_course(section_id):

    registration_controller = RegistrationController()
    result = registration_controller.add_to_draft_db(
        g.student_id,
        section_id
    )

    session["timetable_message"] = result["message"]
    session["timetable_message_ok"] = result["success"]

    return redirect(url_for("timetable.index"))


@timetable_bp.route("/draft/remove/<section_id>", methods=["POST"])
def remove_draft_course(section_id):

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute(
            """
            DELETE i
            FROM dbo.ScheduleDraftItems i
            JOIN dbo.ScheduleDrafts d
                ON i.DraftId = d.DraftId
            WHERE d.StudentId = ?
                AND i.SectionId = ?
            """,
            (g.student_id, section_id)
        )

        removed = cursor.rowcount > 0
        conn.commit()

        if removed:
            session["timetable_message"] = (
                f"Removed section {section_id} from draft"
            )
            session["timetable_message_ok"] = True

        else:
            session["timetable_message"] = (
                f"Section {section_id} was not found in draft"
            )
            session["timetable_message_ok"] = False

    except Exception:
        conn.rollback()
        session["timetable_message"] = "Could not remove section"
        session["timetable_message_ok"] = False

    finally:
        conn.close()

    return redirect(url_for("timetable.index"))


@timetable_bp.route("/register", methods=["POST"])
def register_route():

    active_policy, active_draft, _ = load_state_from_db(
        g.student_id
    )

    schedule_controller = ScheduleController(
        policy=active_policy
    )

    if not active_draft.sections:
        session["timetable_message"] = "Schedule draft is empty"
        session["timetable_message_ok"] = False
        return redirect(url_for("timetable.index"))

    try:
        repository = (
            current_app.config.get("ACADEMIC_REPOSITORY")
            or AcademicDataRepository()
        )

        completed_courses = repository.get_completed_courses(
            g.student_id
        )

        prerequisites_by_course = {}

        for section in active_draft.sections:
            code = section.course_code

            if code not in prerequisites_by_course:
                course, rules, _, _ = repository.get_course_details(code)

                if course is None or course.CourseStatus != "Active":
                    raise ValueError("Course is unavailable.")

                prerequisites_by_course[code] = rules

    except Exception:
        current_app.logger.exception(
            "Could not verify registration requirements"
        )
        session["timetable_message"] = (
            "Registration requirements could not be verified."
        )
        session["timetable_message_ok"] = False
        return redirect(url_for("timetable.index"))

    registration_controller = RegistrationController(
        policy=active_policy,
        schedule_controller=schedule_controller
    )

    result = registration_controller.register_schedule_db(
        g.student_id,
        prerequisites_by_course=prerequisites_by_course,
        completed_courses=completed_courses,
        user_id=g.user_id,
        recipient_email=g.student_email,
    )

    session["timetable_message"] = result["message"]
    session["timetable_message_ok"] = result["success"]

    return redirect(url_for("timetable.index"))


# FR-14: Drop Confirmed Course
@timetable_bp.route("/enrollment/drop/<section_id>", methods=["POST"])
def drop_course_route(section_id):

    registration_controller = RegistrationController()
    result = registration_controller.drop_course_db(
        g.student_id,
        section_id,
        user_id=g.user_id,
        recipient_email=g.student_email,
    )

    session["timetable_message"] = result["message"]
    session["timetable_message_ok"] = result["success"]

    return redirect(url_for("timetable.index"))

@timetable_bp.route("/student/registration-history")
def registration_history():
    repository = (
        current_app.config.get("ENROLLMENT_REPOSITORY")
        or SqlEnrollmentRepository()
    )

    records = []
    error = None

    try:
        records = repository.get_registration_history(g.student_id)
    except Exception:
        current_app.logger.exception("Could not load registration history")
        error = "Registration history is currently unavailable."

    return render_template(
        "registration_history.html",
        records=records,
        error=error,
    )
