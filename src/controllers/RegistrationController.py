from datetime import datetime
try:
    from db import get_connection
except ImportError:
    from src.db import get_connection
from models.Enrollment import Enrollment
from controllers.ScheduleController import ScheduleController


class RegistrationController:
    def __init__(self, policy=None, schedule_controller=None):
        self.policy = policy
        self.schedule_controller = (
            schedule_controller
            if schedule_controller is not None
            else ScheduleController(policy=policy)
        )

    @staticmethod
    def _time_to_minutes(t):
        if t is None:
            return None
        if isinstance(t, str):
            parts = t.strip().split(":")
            return int(parts[0]) * 60 + int(parts[1])
        return t.hour * 60 + t.minute

    def _find_section_conflicts(self, sections):
        conflicts = []
        n = len(sections)
        for i in range(n):
            a = sections[i]
            a_start = self._time_to_minutes(a.get("start_time"))
            a_end = self._time_to_minutes(a.get("end_time"))
            if not a.get("day") or a_start is None or a_end is None:
                continue
            for j in range(i + 1, n):
                b = sections[j]
                b_start = self._time_to_minutes(b.get("start_time"))
                b_end = self._time_to_minutes(b.get("end_time"))
                if not b.get("day") or b_start is None or b_end is None:
                    continue
                if a["day"] == b["day"] and a_start < b_end and b_start < a_end:
                    conflicts.append((a["section_id"], b["section_id"]))
        return conflicts

    def register_schedule(self, draft, enrollments, policy=None):
        active_policy = policy if policy is not None else self.policy
        if not draft.sections:
            return {
                "success": False,
                "rolled_back": False,
                "message": "Schedule draft is empty",
                "enrollments": [],
            }
        conflicts = self.schedule_controller.detect_time_conflicts(draft.sections)
        if conflicts:
            return {
                "success": False,
                "rolled_back": False,
                "message": "Cannot register because schedule has time conflicts",
                "conflicts": conflicts,
                "enrollments": [],
            }
        credit_check = self.schedule_controller.validate_credit_hours(
            draft, policy=active_policy
        )
        if not credit_check["valid"]:
            return {
                "success": False,
                "rolled_back": False,
                "message": credit_check["message"],
                "enrollments": [],
            }
        reserved_sections = []
        created_enrollments = []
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
            draft.clear()
            return {
                "success": True,
                "rolled_back": False,
                "message": "Course registration completed successfully",
                "enrollments": created_enrollments,
            }
        except Exception as error:
            for section in reserved_sections:
                section.release_seat()
            return {
                "success": False,
                "rolled_back": True,
                "message": f"Registration rolled back: {error}",
                "enrollments": [],
            }

    def join_waitlist_db(self, student_id, section_id):
        conn = None
        try:
            conn = get_connection()
            cursor = conn.cursor()

            cursor.execute(
                """
                SELECT Capacity, EnrolledCount
                FROM dbo.CourseSections
                WHERE SectionId = ?
                """,
                (section_id,),
            )
            sec_row = cursor.fetchone()
            if not sec_row:
                return {
                    "success": False,
                    "message": f"Section {section_id} was not found",
                }

            capacity, enrolled_count = int(sec_row[0]), int(sec_row[1])
            if enrolled_count < capacity:
                return {
                    "success": False,
                    "message": f"Section {section_id} still has available seats",
                }

            cursor.execute(
                """
                SELECT 1
                FROM dbo.Enrollments
                WHERE StudentId = ? AND SectionId = ? AND Status = 'CONFIRMED'
                """,
                (student_id, section_id),
            )
            if cursor.fetchone():
                return {
                    "success": False,
                    "message": f"Already enrolled in section {section_id}",
                }

            cursor.execute(
                """
                SELECT Position
                FROM dbo.Waitlist
                WHERE StudentId = ? AND SectionId = ? AND Status = 'WAITING'
                """,
                (student_id, section_id),
            )
            existing = cursor.fetchone()
            if existing:
                return {
                    "success": True,
                    "position": existing[0],
                    "message": f"Already on waitlist for {section_id} at position {existing[0]}",
                }

            cursor.execute(
                """
                SELECT COALESCE(MAX(Position), 0) + 1
                FROM dbo.Waitlist
                WHERE SectionId = ? AND Status = 'WAITING'
                """,
                (section_id,),
            )
            next_position = cursor.fetchone()[0]

            cursor.execute(
                """
                INSERT INTO dbo.Waitlist (StudentId, SectionId, Position, Status)
                VALUES (?, ?, ?, 'WAITING')
                """,
                (student_id, section_id, next_position),
            )
            conn.commit()
            return {
                "success": True,
                "position": next_position,
                "message": f"Added to waitlist for {section_id} at position {next_position}",
            }
        except Exception as error:
            if conn is not None:
                conn.rollback()
            return {
                "success": False,
                "message": f"Could not join waitlist: {error}",
            }
        finally:
            if conn is not None:
                conn.close()

    def get_waitlist_position_db(self, student_id, section_id):
        conn = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT Position
                FROM dbo.Waitlist
                WHERE StudentId = ? AND SectionId = ? AND Status = 'WAITING'
                """,
                (student_id, section_id),
            )
            row = cursor.fetchone()
            return row[0] if row else None
        finally:
            if conn is not None:
                conn.close()

    def promote_next_from_waitlist_db(self, cursor, section_id, credits):
        cursor.execute(
            """
            SELECT TOP 1 WaitlistId, StudentId
            FROM dbo.Waitlist
            WHERE SectionId = ? AND Status = 'WAITING'
            ORDER BY Position ASC, WaitlistId ASC
            """,
            (section_id,),
        )
        next_row = cursor.fetchone()
        if not next_row:
            return None

        waitlist_id, next_student_id = next_row[0], next_row[1]

        cursor.execute(
            """
            UPDATE dbo.CourseSections
            SET EnrolledCount = EnrolledCount + 1
            WHERE SectionId = ? AND EnrolledCount < Capacity
            """,
            (section_id,),
        )
        if cursor.rowcount == 0:
            return None

        cursor.execute(
            """
            INSERT INTO dbo.Enrollments (StudentId, SectionId, Credits, Status)
            VALUES (?, ?, ?, 'CONFIRMED')
            """,
            (next_student_id, section_id, credits),
        )
        cursor.execute(
            """
            UPDATE dbo.Waitlist
            SET Status = 'PROMOTED'
            WHERE WaitlistId = ?
            """,
            (waitlist_id,),
        )
        return next_student_id

    def register_schedule_db(self, student_id):
        conn = None
        sections = []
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
                    "rolled_back": False,
                    "message": "Schedule draft is empty",
                    "enrollments": [],
                    "accepted": [],
                    "rejected": [],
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

            conflicts = self._find_section_conflicts(sections)
            if conflicts:
                conn.rollback()
                return {
                    "success": False,
                    "rolled_back": True,
                    "message": "Registration rolled back: schedule has time conflicts.",
                    "conflicts": conflicts,
                    "enrollments": [],
                    "accepted": [],
                    "rejected": [
                        {
                            "section_id": s["section_id"],
                            "reason": "Time conflict detected in draft.",
                        }
                        for s in sections
                    ],
                }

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
                        "rolled_back": True,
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
                    }

                min_credits = policy_dict.get("mincredits")
                max_credits = policy_dict.get("maxcredits")
                total_credits = sum(s["credits"] for s in sections)
                if min_credits is not None and total_credits < min_credits:
                    conn.rollback()
                    diff = min_credits - total_credits
                    return {
                        "success": False,
                        "rolled_back": True,
                        "message": (
                            f"Credits ({total_credits}) are below minimum ({min_credits}), "
                            f"Add at least {diff} more credit(s)"
                        ),
                        "enrollments": [],
                        "accepted": [],
                        "rejected": [
                            {
                                "section_id": s["section_id"],
                                "reason": f"Total credits below minimum ({min_credits})",
                            }
                            for s in sections
                        ],
                    }
                if max_credits is not None and total_credits > max_credits:
                    conn.rollback()
                    diff = total_credits - max_credits
                    return {
                        "success": False,
                        "rolled_back": True,
                        "message": (
                            f"Credits ({total_credits}) exceeding maximum ({max_credits}), "
                            f"Remove at least {diff} credit(s)"
                        ),
                        "enrollments": [],
                        "accepted": [],
                        "rejected": [
                            {
                                "section_id": s["section_id"],
                                "reason": f"Total credits exceeded maximum ({max_credits})",
                            }
                            for s in sections
                        ],
                    }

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
                    raise ValueError(
                        f"Already enrolled in section {s['section_id']}"
                    )
                cursor.execute(
                    """
                    UPDATE dbo.CourseSections
                    SET EnrolledCount = EnrolledCount + 1
                    WHERE SectionId = ? AND EnrolledCount < Capacity
                    """,
                    (s["section_id"],),
                )
                if cursor.rowcount == 0:
                    raise ValueError(f"Section {s['section_id']} is full")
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
            return {
                "success": True,
                "rolled_back": False,
                "message": (
                    f"Registration completed, Accepted: "
                    f"{', '.join(s['section_id'] for s in sections)}."
                ),
                "enrollments": created_enrollments,
                "accepted": [
                    {"section_id": s["section_id"], "reason": "Enrolled successfully"}
                    for s in sections
                ],
                "rejected": [],
            }

        except Exception as error:
            if conn is not None:
                conn.rollback()
            return {
                "success": False,
                "rolled_back": True,
                "message": f"Registration rolled back: {error}",
                "enrollments": [],
                "accepted": [],
                "rejected": [
                    {"section_id": s["section_id"], "reason": str(error)}
                    for s in sections
                ],
            }
        finally:
            if conn is not None:
                conn.close()