from models.db_helper import get_connection


def list_waitlist(student_no):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """SELECT
                   COALESCE(s.courseCode, CONCAT('SEC-', w.sectionNo)) AS courseCode,
                   COALESCE(c.title, CONCAT('Section ', w.sectionNo)) AS title,
                   w.sectionNo,
                   w.position,
                   w.status
               FROM dbo.WaitlistEntries w
               LEFT JOIN dbo.Section s ON s.sectionNo = w.sectionNo
               LEFT JOIN dbo.Course c ON UPPER(c.code) = UPPER(s.courseCode)
               WHERE w.studentNO = ?
               ORDER BY w.createdAt DESC""",
            (student_no,),
        )
        rows = cur.fetchall()
        return [
            {
                "courseCode": r[0],
                "title": r[1],
                "sectionNo": r[2],
                "position": r[3],
                "status": r[4],
            }
            for r in rows
        ]
    finally:
        conn.close()


def join_waitlist(student_no, section_no):
    conn = get_connection()
    try:
        cur = conn.cursor()

        # Serialize joins for the same section within the transaction.
        cur.execute(
            """SELECT capacity, enrolledCount
               FROM dbo.Section WITH (UPDLOCK, HOLDLOCK)
               WHERE sectionNo = ?""",
            (section_no,),
        )
        section = cur.fetchone()

        if not section:
            conn.rollback()
            return False, "Section not found."

        capacity, enrolled_count = section

        if (
            capacity is not None
            and enrolled_count is not None
            and enrolled_count < capacity
        ):
            conn.rollback()
            return (
                False,
                "This section still has open seats. "
                "Please register directly instead of joining the waitlist.",
            )

        cur.execute(
            """SELECT 1
               FROM dbo.WaitlistEntries
               WHERE studentNO = ? AND sectionNo = ?""",
            (student_no, section_no),
        )

        if cur.fetchone():
            conn.rollback()
            return False, "You are already on the waitlist for this section."

        cur.execute(
            """SELECT COALESCE(MAX(position), 0) + 1
               FROM dbo.WaitlistEntries
               WHERE sectionNo = ?""",
            (section_no,),
        )
        next_pos = cur.fetchone()[0]

        cur.execute(
            """INSERT INTO dbo.WaitlistEntries
               (studentNO, sectionNo, position, status)
               VALUES (?, ?, ?, 'Waiting')""",
            (student_no, section_no, next_pos),
        )

        conn.commit()
        return (
            True,
            f"Joined waitlist for section {section_no} at position #{next_pos}.",
        )

    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
