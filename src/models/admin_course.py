from contextlib import closing


def get_all_courses():

    from src.models.database import get_connection

    with closing(get_connection()) as conn:

        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                code,
                title,
                department,
                creditHours,
                description,
                CourseStatus

            FROM dbo.Course

            ORDER BY code
        """)

        return cursor.fetchall()


def get_all_sections():

    from src.models.database import get_connection

    with closing(get_connection()) as conn:

        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                S.sectionNo,
                S.courseCode,
                C.title,
                M.name AS semesterName,
                S.instructor,
                S.room,
                S.capacity,
                S.enrolledCount,
                S.capacity - S.enrolledCount
                    AS availableSeats,
                S.SectionStatus

            FROM dbo.Section AS S

            INNER JOIN dbo.Course AS C
                ON S.courseCode = C.code

            INNER JOIN dbo.Semester AS M
                ON S.semesterID = M.semesterID

            ORDER BY S.courseCode, S.sectionNo
        """)

        return cursor.fetchall()