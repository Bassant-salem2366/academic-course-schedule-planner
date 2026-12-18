from datetime import datetime

try:
    from db import get_connection
except ImportError:
    try:
        from src.db import get_connection
    except ImportError:
        get_connection = None

from models.CourseSection import CourseSection
from models.Enrollment import Enrollment
from models.RegistrationPolicy import RegistrationPolicy
from models.ScheduleDraft import ScheduleDraft
from controllers.ScheduleController import ScheduleController

try:
    from services.prerequisites import check_eligibility
except ImportError:
    from src.services.prerequisites import check_eligibility

try:
    from models.notification_model import notify_and_email
except ImportError:
    try:
        from src.models.notification_model import notify_and_email
    except ImportError:
        notify_and_email = None


def _send_notification_safely(user_id, recipient_email, title, message, notification_type):
    """Persist/email notification without breaking a committed registration or drop."""
    if notify_and_email is None or user_id is None:
        return None
    try:
        return notify_and_email(
            user_id=user_id,
            recipient_email=recipient_email,
            title=title,
            message=message,
            notification_type=notification_type,
        )
    except Exception:
        return None


class RegistrationController:
    def __init__(self, policy=None, schedule_controller=None):
        self.policy = policy
        self.schedule_controller = (
            schedule_controller
            if schedule_controller is not None
            else ScheduleController(policy=policy)
        )

    # Connect Habiba's prerequisite/corequisite eligibility algorithm
    def check_draft_eligibility(self, draft, prerequisites_by_course=None, completed_courses=None):
        if not prerequisites_by_course:
            return {"eligible": True, "ineligible": []}

        completed = completed_courses if completed_courses is not None else []
        current_courses = [s.course_code for s in draft.sections]
        ineligible = []

        for section in draft.sections:
            rules = prerequisites_by_course.get(section.course_code, [])
            if not rules:
                continue
            is_eligible, missing_rules = check_eligibility(
                rules,
                completed,
                current_courses=current_courses,
            )
            if not is_eligible:
                ineligible.append(
                    {
                        "section_id": section.section_id,
                        "course_code": section.course_code,
                        "missing_rules": missing_rules,
                        "reason": f"Missing prerequisite/corequisite requirements for {section.course_code}",
                    }
                )

        return {
            "eligible": len(ineligible) == 0,
            "ineligible": ineligible,
        }

    # FR-07: Add to Draft (Database)
    def add_to_draft_db(self, student_id, section_id):
        if get_connection is None:
            return {"success": False, "message": "Database connection is unavailable."}

        conn = None
        try:
            conn = get_connection()
            cursor = conn.cursor()

            cursor.execute(
                """
                SELECT SectionId, Capacity, EnrolledCount
                FROM dbo.CourseSections
                WHERE SectionId = ?
                """,
                (section_id,),
            )
            section_row = cursor.fetchone()
            if not section_row:
                return {"success": False, "message": f"Section {section_id} not found."}

            _, capacity, enrolled_count = section_row
            if enrolled_count >= capacity:
                return {
                    "success": False,
                    "full": True,
                    "message": f"Section {section_id} is full. Please join the waitlist.",
                }

            cursor.execute(
                "SELECT DraftId FROM dbo.ScheduleDrafts WHERE StudentId = ?",
                (student_id,),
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
                    (student_id,),
                )
                draft_id = cursor.fetchone()[0]

            cursor.execute(
                """
                SELECT 1 FROM dbo.ScheduleDraftItems
                WHERE DraftId = ? AND SectionId = ?
                """,
                (draft_id, section_id),
            )
            if cursor.fetchone():
                return {
                    "success": False,
                    "message": f"Section {section_id} is already in your draft.",
                }

            cursor.execute(
                """
                INSERT INTO dbo.ScheduleDraftItems (DraftId, SectionId)
                VALUES (?, ?)
                """,
                (draft_id, section_id),
            )
            conn.commit()
            return {
                "success": True,
                "message": f"Added section {section_id} to your draft.",
            }
        except Exception as error:
            if conn is not None:
                conn.rollback()
            return {"success": False, "message": f"Could not add section to draft: {error}"}
        finally:
            if conn is not None:
                conn.close()

    # FR-10, FR-13 + Habiba's checks + Notifications (In-Memory)
    def register_schedule(
        self,
        draft,
        enrollments,
        policy=None,
        prerequisites_by_course=None,
        completed_courses=None,
        user_id=None,
        recipient_email=None,
    ):
        active_policy = policy if policy is not None else self.policy
        if not draft.sections:
            return {
                "success": False,
                "message": "Schedule draft is empty",
                "enrollments": [],
                "full_sections": [],
            }

        conflicts = self.schedule_controller.detect_time_conflicts(draft.sections)
        if conflicts:
            return {
                "success": False,
                "message": "Cannot register because schedule has time conflicts",
                "conflicts": conflicts,
                "enrollments": [],
                "full_sections": [],
            }

        credit_check = self.schedule_controller.validate_credit_hours(
            draft, policy=active_policy
        )
        if not credit_check["valid"]:
            return {
                "success": False,
                "message": credit_check["message"],
                "enrollments": [],
                "full_sections": [],
            }

        eligibility_check = self.check_draft_eligibility(
            draft,
            prerequisites_by_course=prerequisites_by_course,
            completed_courses=completed_courses,
        )
        if not eligibility_check["eligible"]:
            ineligible_codes = ", ".join(
                item["course_code"] for item in eligibility_check["ineligible"]
            )
            return {
                "success": False,
                "message": f"Cannot register due to unmet prerequisites/corequisites: {ineligible_codes}",
                "ineligible": eligibility_check["ineligible"],
                "enrollments": [],
                "full_sections": [],
            }

        reserved_sections = []
        created_enrollments = []
        full_sections = []
        existing_section_ids = {
            e.section_id
            for e in enrollments
            if e.student_id == draft.student_id and e.status == "Confirmed"
        }

        try:
            for section in draft.sections:
                if section.section_id in existing_section_ids:
                    raise ValueError(
                        f"Already enrolled in section {section.section_id}"
                    )
                if not section.has_available_seat():
                    full_sections.append(section.section_id)
                    raise ValueError(
                        f"Section {section.section_id} is full. Waitlist is available."
                    )
                section.reserve_seat()
                reserved_sections.append(section)
                new_enrollment = Enrollment(
                    student_id=draft.student_id,
                    section_id=section.section_id,
                    credits=section.credits,
                    status="Confirmed",
                )
                created_enrollments.append(new_enrollment)

            enrollments.extend(created_enrollments)
            registered_ids = [e.section_id for e in created_enrollments]
            draft.clear()

            _send_notification_safely(
                user_id=user_id,
                recipient_email=recipient_email,
                title="Registration Confirmed",
                message=f"You have successfully registered for: {', '.join(registered_ids)}.",
                notification_type="Registration",
            )

            return {
                "success": True,
                "message": "Course registration completed successfully",
                "enrollments": created_enrollments,
                "full_sections": [],
            }
        except Exception as error:
            for section in reserved_sections:
                section.release_seat()
            return {
                "success": False,
                "message": f"Registration rolled back: {error}",
                "enrollments": [],
                "full_sections": full_sections,
            }

    # FR-10, FR-13 + Habiba's checks + Notifications (Database Transaction)
    def register_schedule_db(
        self,
        student_id,
        prerequisites_by_course=None,
        completed_courses=None,
        user_id=None,
        recipient_email=None,
    ):
        if get_connection is None:
            return {
                "success": False,
                "message": "Database connection is unavailable.",
                "enrollments": [],
                "accepted": [],
                "rejected": [],
                "full_sections": [],
            }

        conn = None
        sections = []
        full_sections = []
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT s.SectionId, s.CourseCode, s.CourseName, s.Credits,
                       s.DayOfWeek, s.StartTime, s.EndTime, s.Capacity, s.EnrolledCount
                FROM dbo.ScheduleDrafts d
                JOIN dbo.ScheduleDraftItems i ON d.DraftId = i.DraftId
                JOIN dbo.CourseSections s ON i.SectionId = s.SectionId
                WHERE d.StudentId = ?
                """,
                (student_id,),
            )
            rows = cursor.fetchall()
            if not rows:
                conn.rollback()
                return {
                    "success": False,
                    "message": "Schedule draft is empty",
                    "enrollments": [],
                    "accepted": [],
                    "rejected": [],
                    "full_sections": [],
                }

            sections = [
                {
                    "section_id": r[0],
                    "course_code": r[1],
                    "course_name": r[2],
                    "credits": r[3],
                    "day": r[4],
                    "start_time": r[5],
                    "end_time": r[6],
                    "capacity": r[7],
                    "enrolled_count": r[8],
                }
                for r in rows
            ]

            section_objects = [
                CourseSection(
                    s["section_id"],
                    s["course_code"],
                    s["course_name"],
                    s["credits"],
                    s["day"],
                    s["start_time"],
                    s["end_time"],
                    s["capacity"],
                    s["enrolled_count"],
                )
                for s in sections
            ]
            draft_obj = ScheduleDraft(student_id=student_id, sections=section_objects)

            # Policy check (registration window + credit limits)
            active_policy = self.policy
            cursor.execute("SELECT TOP 1 * FROM dbo.RegistrationPolicy")
            policy_row = cursor.fetchone()
            if policy_row:
                col_names = [col[0].lower() for col in cursor.description]
                policy_dict = dict(zip(col_names, policy_row))

                now = datetime.now()
                reg_start = policy_dict.get("registrationstart")
                reg_end = policy_dict.get("registrationend")
                if (reg_start and now < reg_start) or (reg_end and now > reg_end):
                    conn.rollback()
                    return {
                        "success": False,
                        "message": "Registration rejected: registration window is closed.",
                        "enrollments": [],
                        "accepted": [],
                        "rejected": [
                            {
                                "section_id": s["section_id"],
                                "reason": "Registration window is closed.",
                            }
                            for s in sections
                        ],
                        "full_sections": [],
                    }

                min_credits = policy_dict.get("mincredits")
                max_credits = policy_dict.get("maxcredits")
                if min_credits is not None and max_credits is not None:
                    active_policy = RegistrationPolicy(
                        min_credits=min_credits,
                        max_credits=max_credits,
                    )

            # 1. Habiba's FR-09 Time Conflict check
            conflicts = self.schedule_controller.detect_time_conflicts(draft_obj.sections)
            if conflicts:
                conn.rollback()
                return {
                    "success": False,
                    "message": "Cannot register because schedule has time conflicts.",
                    "conflicts": conflicts,
                    "enrollments": [],
                    "accepted": [],
                    "rejected": [
                        {"section_id": s["section_id"], "reason": "Schedule has time conflicts"}
                        for s in sections
                    ],
                    "full_sections": [],
                }

            # 2. Habiba's FR-12 Credit Hours check
            credit_check = self.schedule_controller.validate_credit_hours(
                draft_obj, policy=active_policy
            )
            if not credit_check["valid"]:
                conn.rollback()
                return {
                    "success": False,
                    "message": credit_check["message"],
                    "enrollments": [],
                    "accepted": [],
                    "rejected": [
                        {"section_id": s["section_id"], "reason": credit_check["message"]}
                        for s in sections
                    ],
                    "full_sections": [],
                }

            # 3. Habiba's Prerequisite/Corequisite Eligibility check
            eligibility_check = self.check_draft_eligibility(
                draft_obj,
                prerequisites_by_course=prerequisites_by_course,
                completed_courses=completed_courses,
            )
            if not eligibility_check["eligible"]:
                conn.rollback()
                return {
                    "success": False,
                    "message": "Cannot register due to unmet prerequisite/corequisite requirements.",
                    "enrollments": [],
                    "accepted": [],
                    "rejected": eligibility_check["ineligible"],
                    "full_sections": [],
                }

            # 4. Atomic seat reservation & enrollment insert
            created_enrollments = []
            for s in sections:
                cursor.execute(
                    """
                    SELECT 1 FROM dbo.Enrollments
                    WHERE StudentId = ? AND SectionId = ? AND Status = 'CONFIRMED'
                    """,
                    (student_id, s["section_id"]),
                )
                if cursor.fetchone():
                    raise ValueError(f"Already enrolled in section {s['section_id']}")

                cursor.execute(
                    """
                    UPDATE dbo.CourseSections
                    SET EnrolledCount = EnrolledCount + 1
                    WHERE SectionId = ? AND EnrolledCount < Capacity
                    """,
                    (s["section_id"],),
                )
                if cursor.rowcount == 0:
                    full_sections.append(s["section_id"])
                    raise ValueError(f"Section {s['section_id']} is full. Waitlist is available.")

                cursor.execute(
                    """
                    INSERT INTO dbo.Enrollments (StudentId, SectionId, Credits, Status)
                    VALUES (?, ?, ?, 'CONFIRMED')
                    """,
                    (student_id, s["section_id"], s["credits"]),
                )
                created_enrollments.append(
                    Enrollment(
                        student_id=student_id,
                        section_id=s["section_id"],
                        credits=s["credits"],
                        status="Confirmed",
                    )
                )

            cursor.execute(
                """
                DELETE i
                FROM dbo.ScheduleDraftItems i
                JOIN dbo.ScheduleDrafts d ON i.DraftId = d.DraftId
                WHERE d.StudentId = ?
                """,
                (student_id,),
            )

            conn.commit()

            registered_ids = ", ".join(s["section_id"] for s in sections)
            _send_notification_safely(
                user_id=user_id,
                recipient_email=recipient_email,
                title="Registration Confirmed",
                message=f"You have successfully registered for: {registered_ids}.",
                notification_type="Registration",
            )

            return {
                "success": True,
                "message": f"Registration completed. Accepted: {registered_ids}.",
                "enrollments": created_enrollments,
                "accepted": [
                    {"section_id": s["section_id"], "reason": "Enrolled successfully"}
                    for s in sections
                ],
                "rejected": [],
                "full_sections": [],
            }

        except Exception as error:
            if conn is not None:
                conn.rollback()
            return {
                "success": False,
                "message": f"Registration rolled back: {error}",
                "enrollments": [],
                "accepted": [],
                "rejected": [
                    {
                        "section_id": s["section_id"],
                        "reason": str(error),
                        "waitlist_available": s["section_id"] in full_sections,
                    }
                    for s in sections
                ],
                "full_sections": full_sections,
            }
        finally:
            if conn is not None:
                conn.close()

    # FR-14: Drop Course (In-Memory)
    def drop_course(
        self,
        student_id,
        section_id,
        enrollments,
        sections=None,
        user_id=None,
        recipient_email=None,
    ):
        target = None
        for idx, enrollment in enumerate(enrollments):
            if (
                enrollment.student_id == student_id
                and enrollment.section_id == section_id
                and enrollment.status == "Confirmed"
            ):
                target = enrollments.pop(idx)
                break

        if target is None:
            return {
                "success": False,
                "message": f"Active enrollment for section {section_id} not found.",
            }

        if sections:
            for section in sections:
                if section.section_id == section_id:
                    section.release_seat()
                    break

        _send_notification_safely(
            user_id=user_id,
            recipient_email=recipient_email,
            title="Course Dropped",
            message=f"You have dropped section {section_id}.",
            notification_type="Drop",
        )

        return {
            "success": True,
            "message": f"Dropped section {section_id} successfully.",
            "dropped_enrollment": target,
        }

    # FR-14: Drop Course (Database Transaction)
    def drop_course_db(
        self,
        student_id,
        section_id,
        user_id=None,
        recipient_email=None,
    ):
        if get_connection is None:
            return {"success": False, "message": "Database connection is unavailable."}

        conn = None
        try:
            conn = get_connection()
            cursor = conn.cursor()

            cursor.execute(
                """
                DELETE FROM dbo.Enrollments
                WHERE StudentId = ? AND SectionId = ? AND Status = 'CONFIRMED'
                """,
                (student_id, section_id),
            )
            if cursor.rowcount == 0:
                conn.rollback()
                return {
                    "success": False,
                    "message": f"Active enrollment for section {section_id} not found.",
                }

            cursor.execute(
                """
                UPDATE dbo.CourseSections
                SET EnrolledCount = CASE WHEN EnrolledCount > 0 THEN EnrolledCount - 1 ELSE 0 END
                WHERE SectionId = ?
                """,
                (section_id,),
            )

            conn.commit()

            _send_notification_safely(
                user_id=user_id,
                recipient_email=recipient_email,
                title="Course Dropped",
                message=f"You have dropped section {section_id}.",
                notification_type="Drop",
            )

            return {
                "success": True,
                "message": f"Dropped section {section_id} successfully.",
            }
        except Exception as error:
            if conn is not None:
                conn.rollback()
            return {
                "success": False,
                "message": f"Could not drop section {section_id}: {error}",
            }
        finally:
            if conn is not None:
                conn.close()