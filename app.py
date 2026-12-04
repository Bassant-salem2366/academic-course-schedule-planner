import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(BASE_DIR, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from flask import Flask, redirect, render_template, url_for
from controllers.RegistrationController import RegistrationController
from controllers.ScheduleController import ScheduleController
from db import get_connection
from models.CourseSection import CourseSection
from models.Enrollment import Enrollment
from models.RegistrationPolicy import RegistrationPolicy
from models.ScheduleDraft import ScheduleDraft

app = Flask(
    __name__,
    template_folder=os.path.join(SRC_DIR, "templates"),
    static_folder=os.path.join(SRC_DIR, "static"),
)

STUDENT_ID = "202507049"
last_message = None
last_message_ok = True


def load_state_from_db():
    conn = get_connection()
    try:
        cursor = conn.cursor()

        cursor.execute("SELECT TOP 1 MinCredits, MaxCredits FROM dbo.RegistrationPolicy")
        policy_row = cursor.fetchone()
        active_policy = (
            RegistrationPolicy(min_credits=policy_row[0], max_credits=policy_row[1])
            if policy_row
            else RegistrationPolicy(min_credits=3, max_credits=18)
        )

        cursor.execute(
            """
            SELECT s.SectionId, s.CourseCode, s.CourseName, s.Credits,
                   s.DayOfWeek, s.StartTime, s.EndTime, s.Capacity, s.EnrolledCount
            FROM dbo.ScheduleDrafts d
            JOIN dbo.ScheduleDraftItems i ON d.DraftId = i.DraftId
            JOIN dbo.CourseSections s ON i.SectionId = s.SectionId
            WHERE d.StudentId = ?
            """,
            (STUDENT_ID,),
        )
        draft_sections = [
            CourseSection(
                r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8]
            )
            for r in cursor.fetchall()
        ]
        active_draft = ScheduleDraft(student_id=STUDENT_ID, sections=draft_sections)

        cursor.execute(
            """
            SELECT StudentId, SectionId, Credits, Status
            FROM dbo.Enrollments
            WHERE StudentId = ?
            """,
            (STUDENT_ID,),
        )
        active_enrollments = [
            Enrollment(
                student_id=r[0],
                section_id=r[1],
                credits=r[2],
                status=r[3].capitalize() if r[3] else "Confirmed",
            )
            for r in cursor.fetchall()
        ]

        return active_policy, active_draft, active_enrollments
    finally:
        conn.close()


@app.route("/")
def index():
    active_policy, active_draft, active_enrollments = load_state_from_db()
    schedule_controller = ScheduleController(policy=active_policy)
    conflicts = schedule_controller.detect_time_conflicts(active_draft.sections)
    credit_status = schedule_controller.validate_credit_hours(
        active_draft, policy=active_policy
    )
    return render_template(
        "TimetableView.html",
        draft=active_draft,
        policy=active_policy,
        conflicts=conflicts,
        credit_status=credit_status,
        enrollments=active_enrollments,
        message=last_message,
        message_ok=last_message_ok,
    )


@app.route("/draft/remove/<section_id>", methods=["POST"])
def remove_draft_course(section_id):
    global last_message, last_message_ok
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            DELETE i
            FROM dbo.ScheduleDraftItems i
            JOIN dbo.ScheduleDrafts d ON i.DraftId = d.DraftId
            WHERE d.StudentId = ? AND i.SectionId = ?
            """,
            (STUDENT_ID, section_id),
        )
        removed = cursor.rowcount > 0
        conn.commit()
        if removed:
            last_message = f"Removed section {section_id} from draft."
            last_message_ok = True
        else:
            last_message = f"Section {section_id} was not found in draft."
            last_message_ok = False
    except Exception as error:
        conn.rollback()
        last_message = f"Could not remove section: {error}"
        last_message_ok = False
    finally:
        conn.close()
    return redirect(url_for("index"))


@app.route("/register", methods=["POST"])
def register_route():
    global last_message, last_message_ok
    active_policy, active_draft, _ = load_state_from_db()
    schedule_controller = ScheduleController(policy=active_policy)

    if not active_draft.sections:
        last_message = "Schedule draft is empty."
        last_message_ok = False
        return redirect(url_for("index"))

    conflicts = schedule_controller.detect_time_conflicts(active_draft.sections)
    if conflicts:
        last_message = "Cannot register: schedule has time conflicts."
        last_message_ok = False
        return redirect(url_for("index"))

    credit_check = schedule_controller.validate_credit_hours(
        active_draft, policy=active_policy
    )
    if not credit_check["valid"]:
        last_message = credit_check["message"]
        last_message_ok = False
        return redirect(url_for("index"))

    registration_controller = RegistrationController(
        policy=active_policy, schedule_controller=schedule_controller
    )
    result = registration_controller.register_schedule_db(STUDENT_ID)
    last_message = result["message"]
    last_message_ok = result["success"]
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)