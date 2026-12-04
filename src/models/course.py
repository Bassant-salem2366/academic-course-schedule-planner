from contextlib import closing


def get_catalog(search=""):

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

                AND (
                    ? = ''
                    OR CHARINDEX(LOWER(?), LOWER(C.code)) > 0
                    OR CHARINDEX(LOWER(?), LOWER(C.title)) > 0
                    OR CHARINDEX(LOWER(?), LOWER(C.department)) > 0
                )

            ORDER BY C.code, S.sectionNo

        """, (
            semester.semesterID,
            search,
            search,
            search,
            search
        ))

        courses = cursor.fetchall()

        return semester.name, courses


def get_course_details(code):

    from src.models.database import get_connection

    with closing(get_connection()) as conn:

        cursor = conn.cursor()

        # Get course information

        cursor.execute("""
            SELECT code, title, department,
                   creditHours, description, CourseStatus
            FROM dbo.Course
            WHERE code = ?
        """, (code,))

        course = cursor.fetchone()

        if course is None:
            return None, [], [], None

        # Get prerequisites and corequisites

        cursor.execute("""
            SELECT
                P.requiredCourseCode,
                C.title,
                P.minimumGrade,
                P.ruleType,
                P.groupNo

            FROM dbo.PrerequisiteRule AS P

            INNER JOIN dbo.Course AS C
                ON P.requiredCourseCode = C.code

            WHERE P.courseCode = ?

            ORDER BY P.groupNo, P.ruleType
        """, (code,))

        prerequisites = cursor.fetchall()

        # Get the upcoming semester

        cursor.execute("""
            SELECT TOP 1 semesterID, name

            FROM dbo.Semester

            WHERE startDate >= CAST(GETDATE() AS DATE)

            ORDER BY startDate, semesterID
        """)

        semester = cursor.fetchone()

        sections = []

        if semester and course.CourseStatus == "Active":

            # Get sections and time slots

            cursor.execute("""
                SELECT
                    S.sectionNo,
                    S.instructor,
                    S.room,
                    S.capacity,
                    S.capacity - S.enrolledCount
                        AS availableSeats,
                    T.dayOfWeek,
                    T.startTime,
                    T.endTime

                FROM dbo.Section AS S

                LEFT JOIN dbo.TimeSlot AS T
                    ON S.sectionNo = T.sectionNo

                WHERE S.courseCode = ?
                    AND S.semesterID = ?
                    AND S.SectionStatus = 'Active'

                ORDER BY S.sectionNo,
                         T.dayOfWeek,
                         T.startTime
            """, (code, semester.semesterID))

            sections = cursor.fetchall()

        semester_name = semester.name if semester else None

        return course, prerequisites, sections, semester_name