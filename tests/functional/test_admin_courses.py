import os
import unittest
import uuid

from contextlib import closing

from src.app import app
from src.models.database import get_connection
from src.models import admin_course as model



@unittest.skipUnless(
    os.name == 'nt'
    and 'COURSECOMPASS_DB_CONNECTION' not in os.environ,
    'Requires local Windows test database'
)
class AdminCourseTests(unittest.TestCase):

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

        self.invalid_code = (
            self.code[:4] + ' ' + self.code[4:]
        )

        self.assertIsNone(
            model.get_course_by_code(self.code)
        )

        self.assertIsNone(
            model.get_course_by_code(self.invalid_code)
        )

        self.addCleanup(self.cleanup_course)

    def cleanup_course(self):

        with closing(get_connection()) as conn:

            cursor = conn.cursor()

            cursor.execute("""
                DELETE FROM dbo.Course
                WHERE code IN (?, ?)
            """, (self.code, self.invalid_code))

            conn.commit()

    def course_data(self):

        return {
            'csrf_token': self.csrf_token,
            'code': self.code,
            'title': 'Automated Test Course',
            'department': 'CSAI',
            'credits': '3',
            'description': 'Temporary test data'
        }

    def create_course(self):

        response = self.client.post(
            '/admin/courses/add',
            data=self.course_data()
        )

        self.assertEqual(response.status_code, 303)

    def test_admin_dashboard(self):

        response = self.client.get(
            '/admin/courses'
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            b'Manage Courses',
            response.data
        )

    def test_add_course(self):

        self.create_course()

        course = model.get_course_by_code(self.code)

        self.assertIsNotNone(course)

        self.assertEqual(
            course.title,
            'Automated Test Course'
        )

        self.assertEqual(course.CourseStatus, 'Active')

    def test_duplicate_course(self):

        self.create_course()

        response = self.client.post(
            '/admin/courses/add',
            data=self.course_data()
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            b'Course code already exists',
            response.data
        )

    def test_invalid_course_code(self):

        data = self.course_data()
        data['code'] = self.invalid_code

        response = self.client.post(
            '/admin/courses/add',
            data=data
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            b'without spaces',
            response.data
        )

        self.assertIsNone(
            model.get_course_by_code(
                self.invalid_code
            )
        )

    def test_invalid_credit_hours(self):

        data = self.course_data()
        data['credits'] = '-3'

        response = self.client.post(
            '/admin/courses/add',
            data=data
        )

        self.assertEqual(response.status_code, 200)

        self.assertIsNone(
            model.get_course_by_code(self.code)
        )

    def test_edit_course(self):

        self.create_course()

        data = self.course_data()

        data['title'] = 'Updated Test Course'
        data['credits'] = '4'

        response = self.client.post(
            f'/admin/courses/{self.code}/edit',
            data=data
        )

        self.assertEqual(response.status_code, 303)

        course = model.get_course_by_code(self.code)

        self.assertEqual(
            course.title,
            'Updated Test Course'
        )

        self.assertEqual(course.creditHours, 4)

    def test_archive_course(self):

        self.create_course()

        response = self.client.post(
            f'/admin/courses/{self.code}/archive',
            data={
                'csrf_token': self.csrf_token
            }
        )

        self.assertEqual(response.status_code, 303)

        course = model.get_course_by_code(self.code)

        self.assertIsNotNone(course)

        self.assertEqual(
            course.CourseStatus,
            'Archived'
        )

    def test_admin_access_denied(self):

        with self.client.session_transaction() as session:
            session["role"] = "Student"

        response = self.client.get(
            '/admin/courses'
        )

        self.assertEqual(response.status_code, 403)

    def test_invalid_csrf_token(self):

        data = self.course_data()
        data['csrf_token'] = 'invalid-token'

        response = self.client.post(
            '/admin/courses/add',
            data=data
        )

        self.assertEqual(response.status_code, 403)

        self.assertIsNone(
            model.get_course_by_code(self.code)
        )


if __name__ == '__main__':
    unittest.main()