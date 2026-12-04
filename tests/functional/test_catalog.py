import unittest

from src.app import app
from src.models.course import get_catalog


class CatalogTests(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()

    def test_catalog_page(self):

        response = self.client.get('/courses')

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Course Catalog', response.data)

    def test_upcoming_semester(self):

        semester, courses = get_catalog()

        self.assertEqual(semester, 'Spring 2027')
        self.assertGreater(len(courses), 0)

    def test_search_by_code(self):

        semester, courses = get_catalog('CSAI101')

        self.assertGreater(len(courses), 0)

        for course in courses:

            self.assertEqual(course.code, 'CSAI101')

    def test_search_by_title(self):

        semester, courses = get_catalog('Data Structures')

        self.assertGreater(len(courses), 0)

        for course in courses:

            self.assertIn(
                'data structures',
                course.title.lower()
            )

    def test_search_by_department(self):

        semester, courses = get_catalog('Mathematics')

        self.assertGreater(len(courses), 0)

        for course in courses:

            self.assertEqual(
                course.department,
                'Mathematics'
            )

    def test_case_insensitive_search(self):

        _, upper = get_catalog('CSAI101')
        _, lower = get_catalog('csai101')

        self.assertGreater(len(upper), 0)

        self.assertEqual(
            [c.sectionNo for c in upper],
            [c.sectionNo for c in lower]
        )

    def test_partial_search(self):

        _, courses = get_catalog('CSAI')

        self.assertGreater(len(courses), 0)

        for course in courses:

            self.assertIn('CSAI', course.code)

    def test_no_search_results(self):

        response = self.client.get(
            '/courses?q=XYZ123NOTFOUND'
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            b'No courses match your search',
            response.data
        )

    def test_search_page(self):

        response = self.client.get(
            '/courses?q=CSAI101'
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(b'CSAI101', response.data)

        self.assertNotIn(
            b'Database Systems',
            response.data
        )


if __name__ == '__main__':
    unittest.main()