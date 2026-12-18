import secrets
from flask import Blueprint, redirect, render_template, url_for
from flask import session, request, abort, g
from controllers.RegistrationController import RegistrationController
from controllers.ScheduleController import ScheduleController
from db import get_connection
from models.CourseSection import CourseSection
from models.Enrollment import Enrollment
from models.RegistrationPolicy import RegistrationPolicy
from models.ScheduleDraft import ScheduleDraft
from models.profile_model import get_student_profile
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
    credit_status = schedule_controller.validate_credit_hours(
        active_draft,
        policy=active_policy
    )
    if "timetable_csrf" not in session:
        session["timetable_csrf"] = secrets.token_urlsafe(32)
    return render_template(
        "TimetableView.html",
        draft=active_draft,
        policy=active_policy,
        conflicts=conflicts,
        credit_status=credit_status,
        enrollments=active_enrollments,
        message=session.pop("timetable_message", None),
        message_ok=session.pop("timetable_message_ok", True),
        csrf_token=session["timetable_csrf"]
    )

@timetable_bp.route("/draft/add", methods=["POST"])
@timetable_bp.route("/draft/add/<section_id>", methods=["POST"])
def add_draft_course(section_id=None):
    target_section_id = (
        section_id
        or request.form.get("section_id", "").strip()
    )
    if not target_section_id:
        session["timetable_message"] = "Missing section ID"
        session["timetable_message_ok"] = False
        return redirect(url_for("timetable.index"))
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT SectionId, CourseCode, CourseName,
                   Credits, DayOfWeek, StartTime,
                   EndTime, Capacity, EnrolledCount
            FROM dbo.CourseSections
            WHERE SectionId = ?
            """,
            (target_section_id,)
        )
        section_row = cursor.fetchone()
        if not section_row:
            session["timetable_message"] = (
                f"Section {target_section_id} was not found"
            )
            session["timetable_message_ok"] = False
            return redirect(url_for("timetable.index"))
        cursor.execute(
            """
            SELECT 1
            FROM dbo.Enrollments
            WHERE StudentId = ? AND SectionId = ?
            """,
            (g.student_id, target_section_id)
        )
        if cursor.fetchone():
            session["timetable_message"] = (
                f"Section {target_section_id} is already enrolled"
            )
            session["timetable_message_ok"] = False
            return redirect(url_for("timetable.index"))
        cursor.execute(
            """
            SELECT DraftId
            FROM dbo.ScheduleDrafts
            WHERE StudentId = ?
            """,
            (g.student_id,)
        )
        draft_row = cursor.fetchone()
        if draft_row:
            draft_id = draft_row[0]
        else:
            cursor.execute(
                """
                INSERT INTO dbo.ScheduleDrafts (StudentId)
                OUTPUT INSERTED.DraftId
                VALUES (?)
                """,
                (g.student_id,)
            )
            created_row = cursor.fetchone()
            draft_id = created_row[0]
        cursor.execute(
            """
            SELECT 1
            FROM dbo.ScheduleDraftItems
            WHERE DraftId = ? AND SectionId = ?
            """,
            (draft_id, target_section_id)
        )
        if cursor.fetchone():
            conn.rollback()
            session["timetable_message"] = (
                f"Section {target_section_id} is already in draft"
            )
            session["timetable_message_ok"] = False
            return redirect(url_for("timetable.index"))
        cursor.execute(
            """
            INSERT INTO dbo.ScheduleDraftItems (DraftId, SectionId)
            VALUES (?, ?)
            """,
            (draft_id, target_section_id)
        )
        conn.commit()
        active_policy, active_draft, _ = load_state_from_db(g.student_id)
        schedule_controller = ScheduleController(policy=active_policy)
        conflicts = schedule_controller.detect_time_conflicts(
            active_draft.sections
        )
        credit_status = schedule_controller.validate_credit_hours(
            active_draft,
            policy=active_policy
        )
        msg = f"Added section {target_section_id} to draft"
        if conflicts:
            msg += " (warning: time conflict detected)"
        elif not credit_status.get("valid", True):
            msg += f" ({credit_status.get('message', 'credit limit warning')})"
        session["timetable_message"] = msg
        session["timetable_message_ok"] = True
    except Exception:
        conn.rollback()
        session["timetable_message"] = "Could not add section to draft"
        session["timetable_message_ok"] = False
    finally:
        conn.close()
    next_url = request.form.get("next")
    if next_url and next_url.startswith("/"):
        return redirect(next_url)
    return redirect(url_for("timetable.index"))

@timetable_bp.route("/waitlist/join/<section_id>", methods=["POST"])
def join_waitlist(section_id):
    target_section_id = (section_id or "").strip()
    if not target_section_id:
        session["timetable_message"] = "Missing section ID"
        session["timetable_message_ok"] = False
        return redirect(url_for("timetable.index"))
    registration_controller = RegistrationController()
    result = registration_controller.join_waitlist_db(
        g.student_id, target_section_id
    )
    session["timetable_message"] = result["message"]
    session["timetable_message_ok"] = result["success"]
    next_url = request.form.get("next")
    if next_url and next_url.startswith("/"):
        return redirect(next_url)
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
    conflicts = schedule_controller.detect_time_conflicts(
        active_draft.sections
    )
    if conflicts:
        session["timetable_message"] = (
            "Cannot register because schedule has time conflicts"
        )
        session["timetable_message_ok"] = False
        return redirect(url_for("timetable.index"))
    credit_check = schedule_controller.validate_credit_hours(
        active_draft,
        policy=active_policy
    )
    if not credit_check["valid"]:
        session["timetable_message"] = credit_check["message"]
        session["timetable_message_ok"] = False
        return redirect(url_for("timetable.index"))
    registration_controller = RegistrationController(
        policy=active_policy,
        schedule_controller=schedule_controller
    )
    result = registration_controller.register_schedule_db(
        g.student_id
    )
    session["timetable_message"] = result["message"]
    session["timetable_message_ok"] = result["success"]
    return redirect(url_for("timetable.index"))