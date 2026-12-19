try:
    from db import get_connection
except ImportError:
    try:
        from src.db import get_connection
    except ImportError:
        get_connection = None

class ScheduleDraftRepository:
    """Repository contract for student schedule drafts (1C)."""

    def get_draft_sections(self, student_id):
        raise NotImplementedError

    def add_section(self, student_id, section_id):
        raise NotImplementedError

    def remove_section(self, student_id, section_id, raise_on_error=False):
        raise NotImplementedError

    def clear_draft(self, student_id, cursor=None):
        raise NotImplementedError

class RegistrationPolicyRepository:
    """Repository contract for registration policy limits and windows (1C)."""

    def get_active_policy(self, cursor=None):
        raise NotImplementedError

class EnrollmentRepository:
    """Repository contract for enrollments and registration history (1C, FR-24)."""

    def get_enrollments(self, student_id):
        raise NotImplementedError

    def get_registration_history(self, student_id):
        raise NotImplementedError

    def enroll_with_transaction(self, student_id, sections):
        raise NotImplementedError

    def drop_with_transaction(self, student_id, section_id):
        raise NotImplementedError

class WaitlistRepository:
    """Repository contract for waitlist requests and cancellation (1C, FR-25)."""

    def list_requests(self, student_id):
        raise NotImplementedError

    def cancel_request(self, student_id, section_id):
        raise NotImplementedError

class SqlScheduleDraftRepository(ScheduleDraftRepository):
    def get_draft_sections(self, student_id):
        if get_connection is None:
            return []
        conn = get_connection()
        try:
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
            return cursor.fetchall()
        finally:
            conn.close()

    def add_section(self, student_id, section_id):
        if get_connection is None:
            return {"success": False, "message": "Database connection is unavailable."}
        conn = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT Capacity, EnrolledCount FROM dbo.CourseSections WHERE SectionId = ?",
                (section_id,),
            )
            row = cursor.fetchone()
            if not row:
                return {"success": False, "message": f"Section {section_id} not found."}
            if row[1] >= row[0]:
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
                    "INSERT INTO dbo.ScheduleDrafts (StudentId) OUTPUT INSERTED.DraftId VALUES (?)",
                    (student_id,),
                )
                draft_id = cursor.fetchone()[0]

            cursor.execute(
                "SELECT 1 FROM dbo.ScheduleDraftItems WHERE DraftId = ? AND SectionId = ?",
                (draft_id, section_id),
            )
            if cursor.fetchone():
                return {"success": False, "message": f"Section {section_id} is already in your draft."}

            cursor.execute(
                "INSERT INTO dbo.ScheduleDraftItems (DraftId, SectionId) VALUES (?, ?)",
                (draft_id, section_id),
            )
            conn.commit()
            return {"success": True, "message": f"Added section {section_id} to your draft."}
        except Exception as error:
            if conn is not None:
                conn.rollback()
            return {"success": False, "message": f"Could not add section: {error}"}
        finally:
            if conn is not None:
                conn.close()

    def remove_section(self, student_id, section_id, raise_on_error=False):
        if get_connection is None:
            if raise_on_error:
                raise RuntimeError("Database connection is unavailable.")
            return False
        conn = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                DELETE i
                FROM dbo.ScheduleDraftItems i
                JOIN dbo.ScheduleDrafts d ON i.DraftId = d.DraftId
                WHERE d.StudentId = ? AND i.SectionId = ?
                """,
                (student_id, section_id),
            )
            removed = cursor.rowcount > 0
            conn.commit()
            return removed
        except Exception:
            if conn is not None:
                conn.rollback()
            if raise_on_error:
                raise
            return False
        finally:
            if conn is not None:
                conn.close()

    def clear_draft(self, student_id, cursor=None):
        owns_conn = cursor is None
        conn = None
        try:
            if owns_conn:
                if get_connection is None:
                    return
                conn = get_connection()
                cursor = conn.cursor()
            cursor.execute(
                """
                DELETE i
                FROM dbo.ScheduleDraftItems i
                JOIN dbo.ScheduleDrafts d ON i.DraftId = d.DraftId
                WHERE d.StudentId = ?
                """,
                (student_id,),
            )
            if owns_conn:
                conn.commit()
        finally:
            if owns_conn and conn is not None:
                conn.close()


class SqlRegistrationPolicyRepository(RegistrationPolicyRepository):
    def get_active_policy(self, cursor=None):
        owns_conn = cursor is None
        conn = None
        try:
            if owns_conn:
                if get_connection is None:
                    return None
                conn = get_connection()
                cursor = conn.cursor()
            cursor.execute("SELECT TOP 1 * FROM dbo.RegistrationPolicy")
            row = cursor.fetchone()
            if not row:
                return None
            col_names = [col[0].lower() for col in cursor.description]
            return dict(zip(col_names, row))
        finally:
            if owns_conn and conn is not None:
                conn.close()


class SqlEnrollmentRepository(EnrollmentRepository):
    def get_enrollments(self, student_id):
        if get_connection is None:
            return []
        conn = get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT StudentId, SectionId, Credits, Status
                FROM dbo.Enrollments
                WHERE StudentId = ? AND Status = 'CONFIRMED'
                """,
                (student_id,),
            )
            return cursor.fetchall()
        finally:
            conn.close()

    def get_registration_history(self, student_id):
        if get_connection is None:
            return []
        conn = get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT e.EnrollmentId, e.SectionId, s.CourseCode, s.CourseName,
                       e.Credits, e.Status
                FROM dbo.Enrollments e
                LEFT JOIN dbo.CourseSections s ON e.SectionId = s.SectionId
                WHERE e.StudentId = ?
                ORDER BY e.EnrollmentId DESC
                """,
                (student_id,),
            )
            rows = cursor.fetchall()
            return [
                {
                    "enrollment_id": r[0],
                    "section_id": r[1],
                    "course_code": r[2] or "",
                    "course_name": r[3] or "",
                    "credits": r[4],
                    "status": r[5],
                }
                for r in rows
            ]
        finally:
            conn.close()

    def enroll_on_cursor(self, cursor, student_id, sections, full_sections):
        """Enroll using the caller's transaction; do not commit or close."""
        for section in sections:
            section_id = section["section_id"]

            cursor.execute(
                """
                SELECT 1 FROM dbo.Enrollments
                WHERE StudentId = ? AND SectionId = ? AND Status = 'CONFIRMED'
                """,
                (student_id, section_id),
            )
            if cursor.fetchone():
                raise ValueError(f"Already enrolled in section {section_id}")

            cursor.execute(
                """
                UPDATE dbo.CourseSections
                SET EnrolledCount = EnrolledCount + 1
                WHERE SectionId = ? AND EnrolledCount < Capacity
                """,
                (section_id,),
            )
            if cursor.rowcount == 0:
                full_sections.append(section_id)
                raise ValueError(
                    f"Section {section_id} is full. Waitlist is available."
                )

            cursor.execute(
                """
                INSERT INTO dbo.Enrollments (StudentId, SectionId, Credits, Status)
                VALUES (?, ?, ?, 'CONFIRMED')
                """,
                (student_id, section_id, section["credits"]),
            )

    def enroll_with_transaction(self, student_id, sections):
        """Atomic multi-section enrollment with rollback on any error."""
        if get_connection is None:
            return {"success": False, "message": "Database connection is unavailable.", "full_sections": []}
        conn = None
        full_sections = []
        try:
            conn = get_connection()
            cursor = conn.cursor()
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
            return {"success": True, "full_sections": []}
        except Exception as error:
            if conn is not None:
                conn.rollback()
            return {
                "success": False,
                "message": f"Registration rolled back: {error}",
                "full_sections": full_sections,
            }
        finally:
            if conn is not None:
                conn.close()

    def drop_with_transaction(self, student_id, section_id):
        """Atomic drop with seat release and rollback on error."""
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
            return {"success": True, "message": f"Dropped section {section_id} successfully."}
        except Exception as error:
            if conn is not None:
                conn.rollback()
            return {"success": False, "message": f"Could not drop section {section_id}: {error}"}
        finally:
            if conn is not None:
                conn.close()


class SqlWaitlistRepository(WaitlistRepository):
    def list_requests(self, student_id):
        if get_connection is None:
            return []
        conn = get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT waitlistID, sectionNo, status, position
                FROM dbo.WaitlistEntries
                WHERE studentNO = ?
                ORDER BY waitlistID DESC
                """,
                (student_id,),
            )
            return [
                {
                    "waitlist_id": r[0],
                    "section_id": r[1],
                    "status": r[2],
                    "position": r[3],
                }
                for r in cursor.fetchall()
            ]
        finally:
            conn.close()

    def cancel_request(self, student_id, section_id):
        if get_connection is None:
            return {"success": False, "message": "Database connection is unavailable."}
        conn = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE dbo.WaitlistEntries
                SET status = 'Cancelled'
                WHERE studentNO = ? AND sectionNo = ? AND status = 'Waiting'
                """,
                (student_id, section_id),
            )
            if cursor.rowcount == 0:
                conn.rollback()
                return {
                    "success": False,
                    "message": f"No active waitlist request found for section {section_id}.",
                }
            conn.commit()
            return {
                "success": True,
                "message": f"Waitlist request for section {section_id} cancelled.",
            }
        except Exception as error:
            if conn is not None:
                conn.rollback()
            return {
                "success": False,
                "message": f"Could not cancel waitlist request: {error}",
            }
        finally:
            if conn is not None:
                conn.close()