import unittest

from src.app import app
from src.models.course import get_course_details


class CourseDetailsTests(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()

    def test_course_details_page(self):

        response = self.client.get(
            '/courses/CSAI201'
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            b'Data Structures',
            response.data
        )

    def test_course_information(self):

        course, rules, sections, semester = \
            get_course_details('CSAI201')

        self.assertIsNotNone(course)

        self.assertEqual(course.code, 'CSAI201')
        self.assertEqual(course.title, 'Data Structures')
        self.assertEqual(course.creditHours, 3)

    def test_course_description(self):

        course, _, _, _ = get_course_details('CSAI201')

        self.assertTrue(course.description)

    def test_prerequisites(self):

        _, rules, _, _ = get_course_details('CSAI201')

        self.assertTrue(
            any(
                rule.requiredCourseCode == 'CSAI101'
                and rule.ruleType == 'Prerequisite'
                and rule.minimumGrade == 'D'
                for rule in rules
            )
        )

    def test_no_prerequisites(self):

        _, rules, _, _ = get_course_details('CSAI101')

        self.assertEqual(len(rules), 0)

    def test_section_information(self):

        _, _, sections, _ = \
            get_course_details('CSAI201')

        section = next(
            s for s in sections
            if s.sectionNo == 201
        )

        self.assertEqual(section.instructor, 'Instructor C')
        self.assertEqual(section.room, 'B101')

    def test_section_time(self):

        _, _, sections, _ = \
            get_course_details('CSAI201')

        section = next(
            s for s in sections
            if s.sectionNo == 201
        )

        self.assertEqual(section.dayOfWeek, 'Tuesday')

        self.assertEqual(
            section.startTime.strftime('%H:%M'),
            '09:00'
        )

        self.assertEqual(
            section.endTime.strftime('%H:%M'),
            '11:00'
        )

    def test_available_seats(self):

        _, _, sections, _ = \
            get_course_details('CSAI201')

        self.assertGreater(len(sections), 0)

        for section in sections:

            self.assertGreaterEqual(
                section.availableSeats, 0
            )

            self.assertLessEqual(
                section.availableSeats,
                section.capacity
            )

    def test_course_not_found(self):

        response = self.client.get(
            '/courses/NOTFOUND123'
        )

        self.assertEqual(response.status_code, 404)


if __name__ == '__main__':
    unittest.main()