import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "src")))

from models.CourseSection import CourseSection
from models.Enrollment import Enrollment
from models.RegistrationPolicy import RegistrationPolicy
from models.ScheduleDraft import ScheduleDraft
from controllers.ScheduleController import ScheduleController
from controllers.RegistrationController import RegistrationController


class TestRegistrationWorkflow(unittest.TestCase):
    """4 unit tests covering FR-07, FR-10, FR-13, FR-14, algorithm integration, and notifications."""

    def test_add_course_to_draft_and_duplicate_or_full_rejection(self):
        controller = ScheduleController()
        draft = ScheduleDraft(student_id="202500001")
        open_section = CourseSection(
            "CS101-1", "CS101", "Intro to CS", 3, "Monday", "09:00", "10:30", capacity=30, enrolled_count=10
        )
        full_section = CourseSection(
            "CS102-1", "CS102", "Data Structures", 3, "Tuesday", "11:00", "12:30", capacity=20, enrolled_count=20
        )

        # First add succeeds
        res1 = controller.add_course_to_draft(draft, open_section)
        self.assertTrue(res1["added"])
        self.assertEqual(res1["total_credits"], 3)

        # Duplicate add rejected
        res2 = controller.add_course_to_draft(draft, open_section)
        self.assertFalse(res2["added"])
        self.assertIn("already in your draft", res2["message"])

        # Full section rejected with waitlist flag
        res3 = controller.add_course_to_draft(draft, full_section)
        self.assertFalse(res3["added"])
        self.assertTrue(res3.get("full"))

    def test_register_blocks_conflict_credit_and_ineligible_courses(self):
        policy = RegistrationPolicy(min_credits=3, max_credits=12)
        controller = RegistrationController(policy=policy)

        # 1. Conflict check (FR-09)
        sec_a = CourseSection("CS101-1", "CS101", "Intro", 3, "Monday", "09:00", "10:30", 30, 5)
        sec_b = CourseSection("MATH101-1", "MATH101", "Calculus", 3, "Monday", "10:00", "11:30", 30, 5)
        conflict_draft = ScheduleDraft("202500001", [sec_a, sec_b])
        conflict_res = controller.register_schedule(conflict_draft, [])
        self.assertFalse(conflict_res["success"])
        self.assertIn("time conflicts", conflict_res["message"])

        # 2. Credit limit check (FR-12)
        small_draft = ScheduleDraft(
            "202500001",
            [CourseSection("LAB101-1", "LAB101", "Lab", 1, "Wednesday", "09:00", "10:00", 20, 0)],
        )
        credit_res = controller.register_schedule(small_draft, [])
        self.assertFalse(credit_res["success"])
        self.assertIn("below the minimum", credit_res["message"])

        # 3. Prerequisite eligibility check (Habiba's check_eligibility)
        prereq_rule = SimpleNamespace(
            groupNo=1,
            ruleType="Prerequisite",
            requiredCourseCode="CS101",
            minimumGrade="C",
        )
        ineligible_draft = ScheduleDraft(
            "202500001",
            [CourseSection("CS201-1", "CS201", "Algorithms", 3, "Thursday", "09:00", "10:30", 30, 5)],
        )
        elig_res = controller.register_schedule(
            ineligible_draft,
            [],
            prerequisites_by_course={"CS201": [prereq_rule]},
            completed_courses=[],
        )
        self.assertFalse(elig_res["success"])
        self.assertIn("unmet prerequisites", elig_res["message"])

    def test_register_rolls_back_atomically_when_second_section_is_full(self):
        policy = RegistrationPolicy(min_credits=3, max_credits=18)
        controller = RegistrationController(policy=policy)

        open_sec = CourseSection("CS101-1", "CS101", "Intro", 3, "Monday", "09:00", "10:30", 30, 10)
        full_sec = CourseSection("CS102-1", "CS102", "OOP", 3, "Tuesday", "11:00", "12:30", 20, 20)
        draft = ScheduleDraft("202500001", [open_sec, full_sec])
        enrollments = []

        result = controller.register_schedule(draft, enrollments)

        self.assertFalse(result["success"])
        self.assertIn("rolled back", result["message"])
        self.assertIn("CS102-1", result["full_sections"])
        # Open section seat must be released back to 10
        self.assertEqual(open_sec.enrolled_count, 10)
        # No partial enrollments persisted
        self.assertEqual(len(enrollments), 0)
        # Draft preserved
        self.assertEqual(len(draft.sections), 2)

    def test_drop_course_releases_seat_and_sends_notification(self):
        controller = RegistrationController()
        sec = CourseSection("CS101-1", "CS101", "Intro", 3, "Monday", "09:00", "10:30", 30, 15)
        enrollments = [Enrollment("202500001", "CS101-1", 3, status="Confirmed")]

        with patch("controllers.RegistrationController.notify_and_email") as mock_notify:
            result = controller.drop_course(
                student_id="202500001",
                section_id="CS101-1",
                enrollments=enrollments,
                sections=[sec],
                user_id=202500001,
                recipient_email="student@zewailcity.edu.eg",
            )

        self.assertTrue(result["success"])
        self.assertEqual(len(enrollments), 0)
        self.assertEqual(sec.enrolled_count, 14)
        mock_notify.assert_called_once()
        self.assertEqual(mock_notify.call_args.kwargs["notification_type"], "Drop")


if __name__ == "__main__":
    unittest.main()