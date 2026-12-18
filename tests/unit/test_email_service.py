import smtplib
import pytest

from unittest.mock import patch
from src.services.email_service import send_email, EmailServiceError


@pytest.fixture(autouse=True)
def smtp_config(monkeypatch):

    monkeypatch.setenv("SMTP_HOST", "smtp.example.com")
    monkeypatch.setenv("SMTP_FROM", "coursecompass@example.com")
    monkeypatch.setenv("SMTP_USERNAME", "test-user")
    monkeypatch.setenv("SMTP_PASSWORD", "test-password")
    monkeypatch.setenv("SMTP_SECURITY", "starttls")
    monkeypatch.delenv("SMTP_PORT", raising=False)


@patch("src.services.email_service.smtplib.SMTP")
def test_send_notification(smtp):

    server = smtp.return_value.__enter__.return_value

    result = send_email(
        "student@example.com",
        "Registration confirmed",
        "Your registration was successful."
    )

    assert result is True

    smtp.assert_called_once_with(
        "smtp.example.com", 587, timeout=10
    )

    server.starttls.assert_called_once()

    server.login.assert_called_once_with(
        "test-user", "test-password"
    )

    message = server.send_message.call_args.args[0]

    assert str(message["To"]) == "student@example.com"
    assert str(message["From"]) == "coursecompass@example.com"
    assert message["Subject"] == "Registration confirmed"

    assert "Your registration was successful." in message.get_content()


@patch("src.services.email_service.smtplib.SMTP_SSL")
def test_ssl_connection(smtp_ssl, monkeypatch):

    monkeypatch.setenv("SMTP_SECURITY", "ssl")

    assert send_email("student@example.com", "Notice", "Hello")

    assert smtp_ssl.call_args.args == ("smtp.example.com", 465)

    server = smtp_ssl.return_value.__enter__.return_value

    server.starttls.assert_not_called()
    server.send_message.assert_called_once()


@patch("src.services.email_service.smtplib.SMTP")
def test_delivery_failure(smtp):

    server = smtp.return_value.__enter__.return_value

    server.send_message.side_effect = smtplib.SMTPException(
        "Failed"
    )

    with pytest.raises(EmailServiceError, match="Email delivery failed"):
        send_email("student@example.com", "Notice", "Hello")


@patch("src.services.email_service.smtplib.SMTP")
def test_missing_configuration(smtp, monkeypatch):

    monkeypatch.delenv("SMTP_HOST")

    with pytest.raises(EmailServiceError):
        send_email("student@example.com", "Notice", "Hello")

    smtp.assert_not_called()


@patch("src.services.email_service.smtplib.SMTP")
def test_invalid_port(smtp, monkeypatch):

    monkeypatch.setenv("SMTP_PORT", "invalid")

    with pytest.raises(EmailServiceError):
        send_email("student@example.com", "Notice", "Hello")

    smtp.assert_not_called()


@patch("src.services.email_service.smtplib.SMTP")
def test_reject_header_injection(smtp):

    with pytest.raises(EmailServiceError):
        send_email(
            "student@example.com",
            "Notice\nBcc: other@example.com",
            "Hello"
        )

    smtp.assert_not_called()


@patch("src.services.email_service.smtplib.SMTP")
def test_missing_password(smtp, monkeypatch):

    monkeypatch.delenv("SMTP_PASSWORD")

    with pytest.raises(EmailServiceError):
        send_email("student@example.com", "Notice", "Hello")

    smtp.assert_not_called()


@patch("src.services.email_service.smtplib.SMTP")
def test_invalid_recipient(smtp):

    with pytest.raises(EmailServiceError):
        send_email("test@", "Notice", "Hello")

    smtp.assert_not_called()
