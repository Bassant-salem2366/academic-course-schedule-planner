from contextlib import closing


def get_catalog():

    from src.models.database import get_connection

    with closing(get_connection()) as conn:

        cursor = conn.cursor()

        cursor.execute("""
            SELECT TOP 1 semesterID, name
            FROM dbo.Semester
            WHERE startDate >= CAST(GETDATE() AS DATE)
            ORDER BY startDate, semesterID
        """)

        semester = cursor.fetchone()

        if semester is None:
            return None, []

        cursor.execute("""
            SELECT
                C.code,
                C.title,
                C.department,
                C.creditHours,
                S.sectionNo,
                S.capacity - S.enrolledCount
                    AS availableSeats

            FROM dbo.Course AS C

            INNER JOIN dbo.Section AS S
                ON C.code = S.courseCode

            WHERE S.semesterID = ?
                AND C.CourseStatus = 'Active'
                AND S.SectionStatus = 'Active'

            ORDER BY C.code, S.sectionNo
        """, (semester.semesterID,))

        courses = cursor.fetchall()

        return semester.name, courses