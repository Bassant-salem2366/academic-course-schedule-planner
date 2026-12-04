from contextlib import contextmanager


class ValidationError(ValueError):
    pass


@contextmanager
def database(write=False):
    from src.models.database import get_connection

    conn = get_connection()

    try:
        cursor = conn.cursor()

        if write:
            cursor.execute(
                'SET TRANSACTION ISOLATION LEVEL SERIALIZABLE'
            )

        yield cursor

        if write:
            conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def get_all_courses():

    with database() as cursor:

        cursor.execute("""
            SELECT code, title, department,
                   creditHours, description, CourseStatus

            FROM dbo.Course

            ORDER BY code
        """)

        return cursor.fetchall()


def get_all_sections():

    with database() as cursor:

        cursor.execute("""
            SELECT S.sectionNo,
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

            FROM dbo.Section S

            JOIN dbo.Course C
                ON C.code = S.courseCode

            JOIN dbo.Semester M
                ON M.semesterID = S.semesterID

            ORDER BY S.courseCode, S.sectionNo
        """)

        sections = cursor.fetchall()

        cursor.execute("""
            SELECT sectionNo, dayOfWeek,
                   startTime, endTime

            FROM dbo.TimeSlot

            ORDER BY sectionNo, dayOfWeek, startTime
        """)

        slots = {}

        for slot in cursor.fetchall():

            slots.setdefault(
                slot.sectionNo, []
            ).append(slot)

        return sections, slots


def get_course_by_code(code):

    with database() as cursor:

        cursor.execute("""
            SELECT *
            FROM dbo.Course
            WHERE code = ?
        """, (code,))

        return cursor.fetchone()


def add_course(code, title, department,
               credits, description):

    with database(write=True) as cursor:

        cursor.execute("""
            SELECT code

            FROM dbo.Course WITH (UPDLOCK, HOLDLOCK)

            WHERE UPPER(REPLACE(code, ' ', '')) = ?
        """, (code,))

        if cursor.fetchone():

            raise ValidationError(
                'Course code already exists.'
            )

        cursor.execute("""
            INSERT INTO dbo.Course
            (
                code,
                title,
                department,
                creditHours,
                description,
                CourseStatus
            )

            VALUES (?, ?, ?, ?, ?, 'Active')

        """, (
            code,
            title,
            department,
            credits,
            description
        ))


def update_course(code, title, department,
                  credits, description):

    with database(write=True) as cursor:

        cursor.execute("""
            UPDATE dbo.Course

            SET title = ?,
                department = ?,
                creditHours = ?,
                description = ?

            WHERE code = ?

        """, (
            title,
            department,
            credits,
            description,
            code
        ))

        if cursor.rowcount == 0:

            raise ValidationError(
                'Course not found.'
            )


def archive_course(code):

    with database(write=True) as cursor:

        cursor.execute("""
            UPDATE dbo.Course

            SET CourseStatus = 'Archived'

            WHERE code = ?
        """, (code,))

        if cursor.rowcount == 0:

            raise ValidationError(
                'Course not found.'
            )


def get_semesters():

    with database() as cursor:

        cursor.execute("""
            SELECT semesterID, name

            FROM dbo.Semester

            ORDER BY startDate, semesterID
        """)

        return cursor.fetchall()


def get_section(section_no):

    with database() as cursor:

        cursor.execute("""
            SELECT *
            FROM dbo.Section
            WHERE sectionNo = ?
        """, (section_no,))

        section = cursor.fetchone()

        cursor.execute("""
            SELECT dayOfWeek, startTime, endTime

            FROM dbo.TimeSlot

            WHERE sectionNo = ?

            ORDER BY dayOfWeek, startTime
        """, (section_no,))

        return section, cursor.fetchall()


def save_section(section_no, course_code,
                 semester_id, instructor,
                 room, capacity, slots,
                 editing=False):

    with database(write=True) as cursor:

        # Lock sections during the operation

        cursor.execute("""
            SELECT sectionNo

            FROM dbo.Section WITH (UPDLOCK, HOLDLOCK)

            ORDER BY sectionNo
        """)

        cursor.fetchall()

        cursor.execute("""
            SELECT *

            FROM dbo.Section WITH (UPDLOCK, HOLDLOCK)

            WHERE sectionNo = ?
        """, (section_no,))

        existing = cursor.fetchone()

        # Validate section

        if editing and existing is None:

            raise ValidationError(
                'Section not found.'
            )

        if not editing and existing is not None:

            raise ValidationError(
                'Section number already exists.'
            )

        if editing and existing.SectionStatus != 'Active':

            raise ValidationError(
                'Archived sections cannot be edited.'
            )

        # Validate capacity

        if editing and capacity < existing.enrolledCount:

            raise ValidationError(
                'Capacity cannot be below current enrollment.'
            )

        if (
            editing
            and existing.enrolledCount > 0
            and (
                course_code != existing.courseCode
                or semester_id != existing.semesterID
            )
        ):

            raise ValidationError(
                'Cannot change course or semester '
                'for a section with enrollments.'
            )

        # Validate course

        cursor.execute("""
            SELECT CourseStatus

            FROM dbo.Course WITH (UPDLOCK, HOLDLOCK)

            WHERE code = ?
        """, (course_code,))

        course = cursor.fetchone()

        if not course or course.CourseStatus != 'Active':

            raise ValidationError(
                'Choose an active course.'
            )

        # Validate semester

        cursor.execute("""
            SELECT semesterID

            FROM dbo.Semester

            WHERE semesterID = ?
        """, (semester_id,))

        if not cursor.fetchone():

            raise ValidationError(
                'Choose a valid semester.'
            )

        # Check room and instructor conflicts

        for day, start, end in slots:

            cursor.execute("""
                SELECT TOP 1 S.sectionNo,

                    CASE
                        WHEN LOWER(LTRIM(RTRIM(S.room)))
                             = LOWER(?)
                        THEN 1 ELSE 0
                    END AS roomConflict,

                    CASE
                        WHEN LOWER(LTRIM(RTRIM(S.instructor)))
                             = LOWER(?)
                        THEN 1 ELSE 0
                    END AS instructorConflict

                FROM dbo.Section S

                JOIN dbo.TimeSlot T
                    ON T.sectionNo = S.sectionNo

                WHERE S.semesterID = ?

                    AND S.sectionNo <> ?

                    AND (
                        S.SectionStatus = 'Active'
                        OR S.enrolledCount > 0
                    )

                    AND T.dayOfWeek = ?

                    AND T.startTime < CAST(? AS time)

                    AND T.endTime > CAST(? AS time)

                    AND (
                        LOWER(LTRIM(RTRIM(S.room)))
                            = LOWER(?)

                        OR

                        LOWER(LTRIM(RTRIM(S.instructor)))
                            = LOWER(?)
                    )

                ORDER BY S.sectionNo

            """, (
                room,
                instructor,
                semester_id,
                section_no,
                day,
                end,
                start,
                room,
                instructor
            ))

            conflict = cursor.fetchone()

            if conflict:

                if (
                    conflict.roomConflict
                    and conflict.instructorConflict
                ):

                    reason = 'Room and instructor'

                elif conflict.roomConflict:

                    reason = 'Room'

                else:

                    reason = 'Instructor'

                raise ValidationError(
                    f'{reason} conflict with section '
                    f'{conflict.sectionNo} on {day}.'
                )

        # Update existing section

        if editing:

            cursor.execute("""
                UPDATE dbo.Section

                SET courseCode = ?,
                    semesterID = ?,
                    instructor = ?,
                    room = ?,
                    capacity = ?

                WHERE sectionNo = ?

            """, (
                course_code,
                semester_id,
                instructor,
                room,
                capacity,
                section_no
            ))

            cursor.execute("""
                DELETE FROM dbo.TimeSlot

                WHERE sectionNo = ?
            """, (section_no,))

        # Insert new section

        else:

            cursor.execute("""
                INSERT INTO dbo.Section
                (
                    sectionNo,
                    courseCode,
                    semesterID,
                    instructor,
                    room,
                    capacity,
                    enrolledCount,
                    SectionStatus
                )

                VALUES (?, ?, ?, ?, ?, ?, 0, 'Active')

            """, (
                section_no,
                course_code,
                semester_id,
                instructor,
                room,
                capacity
            ))

        # Save time slots

        for day, start, end in slots:

            cursor.execute("""
                INSERT INTO dbo.TimeSlot
                (
                    sectionNo,
                    dayOfWeek,
                    startTime,
                    endTime
                )

                VALUES (
                    ?, ?,
                    CAST(? AS time),
                    CAST(? AS time)
                )

            """, (
                section_no,
                day,
                start,
                end
            ))


def archive_section(section_no):

    with database(write=True) as cursor:

        cursor.execute("""
            UPDATE dbo.Section

            SET SectionStatus = 'Archived'

            WHERE sectionNo = ?
        """, (section_no,))

        if cursor.rowcount == 0:

            raise ValidationError(
                'Section not found.'
            )
        