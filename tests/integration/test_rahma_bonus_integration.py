import os
import sys
import unittest
from unittest.mock import MagicMock, patch
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "src")))
from models.CourseSection import CourseSection
from models.RegistrationPolicy import RegistrationPolicy
from models.ScheduleDraft import ScheduleDraft
from controllers.ScheduleController import ScheduleController
from controllers.RegistrationController import RegistrationController
from repositories.registration_repositories import (
    SqlEnrollmentRepository,
    SqlWaitlistRepository,
)
class TestRahmaBonusIntegration(unittest.TestCase):
    """Integration tests spanning ScheduleController, RegistrationController, and Repositories."""

    def test_full_registration_rollback_and_drop_transaction_flow(self):
        policy = RegistrationPolicy(min_credits=3, max_credits=18)
        sc = ScheduleController(policy=policy)
        rc = RegistrationController(policy=policy, schedule_controller=sc)
        draft = ScheduleDraft("202507533")
        s1 = CourseSection("SEC-101", "CSAI203", "Software Engineering", 3, "Sunday", "09:00", "10:30", 30, 6)
        s2_full = CourseSection("SEC-102", "CSAI204", "Algorithms", 3, "Tuesday", "11:00", "12:30", 20, 20)
        self.assertTrue(sc.add_course_to_draft(draft, s1)["added"])
        self.assertFalse(sc.add_course_to_draft(draft, s2_full)["added"])

        enrollments = []
        reg_res = rc.register_schedule(draft, enrollments)
        self.assertTrue(reg_res["success"])
        self.assertEqual(s1.enrolled_count, 7)
        self.assertEqual(len(enrollments), 1)
        self.assertEqual(len(draft.sections), 0)
        drop_res = rc.drop_course("202507533", "SEC-101", enrollments, [s1])
        self.assertTrue(drop_res["success"])
        self.assertEqual(s1.enrolled_count, 6)
        self.assertEqual(len(enrollments), 0)

    def test_enrollment_repository_rolls_back_on_full_second_section(self):
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value = mock_cursor
        mock_cursor.fetchone.side_effect = [None, None]
        rowcounts = iter([1, 0])
        def fake_execute(sql, params=None):
            if "UPDATE dbo.CourseSections" in sql:
                mock_cursor.rowcount = next(rowcounts)

        mock_cursor.execute.side_effect = fake_execute
        repo = SqlEnrollmentRepository()
        sections = [
            {"section_id": "SEC-101", "credits": 3},
            {"section_id": "SEC-102", "credits": 3},
        ]
        with patch("repositories.registration_repositories.get_connection", return_value=mock_conn):
            result = repo.enroll_with_transaction("202507533", sections)
        self.assertFalse(result["success"])
        self.assertIn("SEC-102", result["full_sections"])
        mock_conn.rollback.assert_called_once()
        mock_conn.commit.assert_not_called()
        mock_conn.close.assert_called_once()

    def test_waitlist_repository_cancel_integration(self):
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value = mock_cursor
        mock_cursor.rowcount = 1
        waitlist_repo = SqlWaitlistRepository()
        with patch("repositories.registration_repositories.get_connection", return_value=mock_conn):
            result = waitlist_repo.cancel_request("202507533", "SEC-102")
        self.assertTrue(result["success"])
        mock_conn.commit.assert_called_once()
        mock_conn.close.assert_called_once()
if __name__ == "__main__":
    unittest.main()