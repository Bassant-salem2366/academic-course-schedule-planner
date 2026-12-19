from unittest.mock import patch

import os
import sys

sys.path.insert(
    0,
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "src"))
)

from controllers.RegistrationController import RegistrationController


def test_drop_db_success_sends_notification():
    with patch(
        "src.repositories.registration_repositories."
        "SqlEnrollmentRepository.drop_with_transaction",
        return_value={"success": True, "message": "Dropped successfully"},
    ) as mock_drop, patch(
        "controllers.RegistrationController._send_notification_safely"
    ) as mock_notify:
        result = RegistrationController().drop_course_db(
            "202500001", "CS101-1",
            user_id=1,
            recipient_email="student@example.com",
        )

    assert result["success"] is True
    mock_drop.assert_called_once_with("202500001", "CS101-1")
    mock_notify.assert_called_once()


def test_drop_db_failure_does_not_notify():
    with patch(
        "src.repositories.registration_repositories."
        "SqlEnrollmentRepository.drop_with_transaction",
        return_value={"success": False, "message": "Enrollment not found"},
    ), patch(
        "controllers.RegistrationController._send_notification_safely"
    ) as mock_notify:
        result = RegistrationController().drop_course_db(
            "202500001", "CS101-1"
        )

    assert result["success"] is False
    mock_notify.assert_not_called()


def test_drop_db_unexpected_repository_exception():
    with patch(
        "src.repositories.registration_repositories."
        "SqlEnrollmentRepository.drop_with_transaction",
        side_effect=RuntimeError("Unexpected failure"),
    ):
        try:
            result = RegistrationController().drop_course_db(
                "202500001", "CS101-1"
            )
        except RuntimeError:
            result = None

    assert result is not None, "Controller should handle repository exceptions"
    assert result["success"] is False


def test_drop_db_notification_failure_does_not_undo_success():
    with patch(
        "src.repositories.registration_repositories."
        "SqlEnrollmentRepository.drop_with_transaction",
        return_value={"success": True, "message": "Dropped successfully"},
    ), patch(
        "controllers.RegistrationController._send_notification_safely",
        side_effect=RuntimeError("Email failure"),
    ):
        result = RegistrationController().drop_course_db(
            "202500001", "CS101-1"
        )

    assert result["success"] is True
