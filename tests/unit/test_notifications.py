import sys
import os
from unittest.mock import patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "src")))

from models.notification_model import notify_and_email, EmailServiceError

def test_notify_and_email_succeeds_when_smtp_works():
    with patch("models.notification_model.send_email", return_value=True) as mock_send, \
         patch("models.notification_model.create_notification", return_value=42) as mock_create:
        result = notify_and_email(202507533, "student@zewailcity.edu.eg", "Section Update", "Room changed.")
        assert result == {"notificationID": 42, "emailSent": True}
        mock_send.assert_called_once()
        mock_create.assert_called_once()


def test_notify_and_email_persists_even_when_smtp_fails():
    with patch("models.notification_model.send_email", side_effect=EmailServiceError("No SMTP")), \
         patch("models.notification_model.create_notification", return_value=7) as mock_create:
        result = notify_and_email(202507533, "student@zewailcity.edu.eg", "Section Update", "Room changed.")
        assert result == {"notificationID": 7, "emailSent": False}
        mock_create.assert_called_once()