import os
import uuid
import secrets
import unittest

from contextlib import closing

from src.app import app

from src.models.database import get_connection
from src.models import admin_course as model
from src.models.course import get_catalog



@unittest.skipUnless(
    os.name == 'nt'
    and 'COURSECOMPASS_DB_CONNECTION' not in os.environ,
    'Requires local Windows test database'
)
class AdminSectionTests(unittest.TestCase):

    def setUp(self):

        self.client = app.test_client()

        with self.client.session_transaction() as session:
            session["role"] = "Administrator"

        response = self.client.get('/admin/courses/add')
        self.assertEqual(response.status_code, 200)

        with self.client.session_transaction() as session:
            self.csrf_token = session['admin_csrf']

        self.code = (
            'TEST' + uuid.uuid4().hex[:12].upper()
        )

        self.section_no = (
            1000000000 + secrets.randbelow(100000000)
        )

        self.second_section = self.section_no + 1

        self.room = 'Room-' + self.code

        self.instructor = 'Instructor-' + self.code

        with closing(get_connection()) as conn:

            cursor = conn.cursor()

            cursor.execute("""
                SELECT TOP 1 semesterID
                FROM dbo.Semester

                WHERE startDate >=
                    CAST(GETDATE() AS DATE)

                ORDER BY startDate
            """)

            semester = cursor.fetchone()

            self.assertIsNotNone(semester)

            self.semester_id = semester.semesterID

            cursor.execute("""
                SELECT COUNT(*)
                FROM dbo.Course
                WHERE code = ?
            """, (self.code,))

            self.assertEqual(
                cursor.fetchone()[0], 0
            )

            cursor.execute("""
                SELECT COUNT(*)
                FROM dbo.Section
                WHERE sectionNo IN (?, ?)
            """, (
                self.section_no,
                self.second_section
            ))

            self.assertEqual(
                cursor.fetchone()[0], 0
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

                VALUES (
                    ?,
                    'Temporary Test Course',
                    'CSAI',
                    3,
                    'Temporary test data',
                    'Active'
                )
            """, (self.code,))

            conn.commit()

        self.addCleanup(self.cleanup_data)

    def cleanup_data(self):

        with closing(get_connection()) as conn:

            cursor = conn.cursor()

            cursor.execute("""
                DELETE FROM dbo.TimeSlot

                WHERE sectionNo IN (
                    SELECT sectionNo
                    FROM dbo.Section
                    WHERE courseCode = ?
                )
            """, (self.code,))

            cursor.execute("""
                DELETE FROM dbo.Section

                WHERE courseCode = ?
            """, (self.code,))

            cursor.execute("""
                DELETE FROM dbo.Course

                WHERE code = ?
            """, (self.code,))

            conn.commit()

    def section_data(self):

        return {
            'csrf_token': self.csrf_token,
            'section_no': str(self.section_no),
            'course_code': self.code,
            'semester_id': str(self.semester_id),
            'instructor': self.instructor,
            'room': self.room,
            'capacity': '40',
            'slots': (
                'Tuesday,09:00,11:00\n'
                'Thursday,13:00,15:00'
            )
        }

    def create_section(self):

        response = self.client.post(
            '/admin/sections/add',
            data=self.section_data()
        )

        self.assertEqual(response.status_code, 303)

    def test_add_section(self):

        self.create_section()

        section, slots = model.get_section(
            self.section_no
        )

        self.assertIsNotNone(section)

        self.assertEqual(section.capacity, 40)
        self.assertEqual(section.enrolledCount, 0)
        self.assertEqual(section.SectionStatus, 'Active')

        self.assertEqual(len(slots), 2)

    def test_duplicate_section(self):

        self.create_section()

        response = self.client.post(
            '/admin/sections/add',
            data=self.section_data()
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            b'Section number already exists',
            response.data
        )

    def test_edit_section(self):

        self.create_section()

        data = self.section_data()

        data['capacity'] = '35'
        data['room'] = self.room + '-NEW'

        response = self.client.post(
            f'/admin/sections/{self.section_no}/edit',
            data=data
        )

        self.assertEqual(response.status_code, 303)

        section, slots = model.get_section(
            self.section_no
        )

        self.assertEqual(section.capacity, 35)

        self.assertEqual(
            section.room,
            self.room + '-NEW'
        )

        self.assertEqual(len(slots), 2)

    def test_room_conflict(self):

        self.create_section()

        data = self.section_data()

        data['section_no'] = str(self.second_section)

        data['instructor'] = (
            self.instructor + '-OTHER'
        )

        data['slots'] = 'Tuesday,10:00,12:00'

        response = self.client.post(
            '/admin/sections/add',
            data=data
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            b'Room conflict',
            response.data
        )

        section, _ = model.get_section(
            self.second_section
        )

        self.assertIsNone(section)

    def test_instructor_conflict(self):

        self.create_section()

        data = self.section_data()

        data['section_no'] = str(self.second_section)

        data['room'] = self.room + '-OTHER'

        data['slots'] = 'Tuesday,10:00,12:00'

        response = self.client.post(
            '/admin/sections/add',
            data=data
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            b'Instructor conflict',
            response.data
        )

        section, _ = model.get_section(
            self.second_section
        )

        self.assertIsNone(section)

    def test_internal_time_conflict(self):

        data = self.section_data()

        data['slots'] = (
            'Tuesday,09:00,11:00\n'
            'Tuesday,10:00,12:00'
        )

        response = self.client.post(
            '/admin/sections/add',
            data=data
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            b'Time slots within the same section overlap',
            response.data
        )

    def test_invalid_time(self):

        data = self.section_data()

        data['slots'] = 'Tuesday,11:00,09:00'

        response = self.client.post(
            '/admin/sections/add',
            data=data
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            b'End time must be later than start time',
            response.data
        )

    def test_adjacent_time_slots(self):

        self.create_section()

        data = self.section_data()

        data['section_no'] = str(self.second_section)

        data['slots'] = 'Tuesday,11:00,13:00'

        response = self.client.post(
            '/admin/sections/add',
            data=data
        )

        self.assertEqual(response.status_code, 303)

    def test_negative_capacity(self):

        data = self.section_data()
        data['capacity'] = '-10'

        response = self.client.post(
            '/admin/sections/add',
            data=data
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            b'Capacity must be between',
            response.data
        )

        section, _ = model.get_section(
            self.section_no
        )

        self.assertIsNone(section)

    def test_capacity_below_enrollment(self):

        self.create_section()

        # Simulate five enrolled students
        # in the temporary test section only.

        with closing(get_connection()) as conn:

            cursor = conn.cursor()

            cursor.execute("""
                UPDATE dbo.Section
                SET enrolledCount = 5

                WHERE sectionNo = ?
                AND courseCode = ?
            """, (
                self.section_no,
                self.code
            ))

            conn.commit()

        data = self.section_data()
        data['capacity'] = '3'

        response = self.client.post(
            f'/admin/sections/{self.section_no}/edit',
            data=data
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            b'Capacity cannot be below current enrollment',
            response.data
        )

        section, _ = model.get_section(
            self.section_no
        )

        self.assertEqual(section.capacity, 40)
        self.assertEqual(section.enrolledCount, 5)

    def test_archive_section(self):

        self.create_section()

        response = self.client.post(
            f'/admin/sections/{self.section_no}/archive',
            data={
                'csrf_token': self.csrf_token
            }
        )

        self.assertEqual(response.status_code, 303)

        section, slots = model.get_section(
            self.section_no
        )

        self.assertEqual(
            section.SectionStatus,
            'Archived'
        )

        self.assertEqual(len(slots), 2)

        _, courses = get_catalog(self.code)

        self.assertFalse(
            any(
                c.sectionNo == self.section_no
                for c in courses
            )
        )

    def test_archived_course_visibility(self):

        self.create_section()

        _, courses = get_catalog(self.code)

        self.assertTrue(
            any(
                c.code == self.code
                for c in courses
            )
        )

        response = self.client.post(
            f'/admin/courses/{self.code}/archive',
            data={
                'csrf_token': self.csrf_token
            }
        )

        self.assertEqual(response.status_code, 303)

        _, courses = get_catalog(self.code)

        self.assertEqual(len(courses), 0)

        response = self.client.get(
            f'/courses/{self.code}'
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            b'This course has been archived',
            response.data
        )


if __name__ == '__main__':
    unittest.main()