import os
import ssl
import smtplib

from email.message import EmailMessage
from email.errors import MessageError
from email.headerregistry import Address


class EmailServiceError(Exception):
    """Raised when an email cannot be configured or delivered."""


def send_email(recipient, subject, body):
    """Send a notification using the configured SMTP server."""

    host = os.getenv("SMTP_HOST", "").strip()
    sender = os.getenv("SMTP_FROM", "").strip()
    username = os.getenv("SMTP_USERNAME", "")
    password = os.getenv("SMTP_PASSWORD", "")
    security = os.getenv("SMTP_SECURITY", "starttls").lower()

    if not host or not sender:
        raise EmailServiceError("SMTP_HOST and SMTP_FROM are required.")

    if security not in ("starttls", "ssl"):
        raise EmailServiceError("SMTP_SECURITY must be starttls or ssl.")

    if bool(username) != bool(password):
        raise EmailServiceError("SMTP credentials must be provided together.")

    try:

        default_port = "465" if security == "ssl" else "587"

        port = int(os.getenv("SMTP_PORT", default_port))

        if not 1 <= port <= 65535:
            raise ValueError

        message = EmailMessage()

        message["From"] = Address(addr_spec=sender)
        message["To"] = Address(addr_spec=recipient)
        message["Subject"] = subject

        message.set_content(body)

    except (TypeError, ValueError, MessageError):
        raise EmailServiceError(
            "Invalid SMTP port or email message."
        ) from None

    try:

        context = ssl.create_default_context()

        if security == "ssl":
            connection = smtplib.SMTP_SSL(
                host, port, timeout=10, context=context
            )
        else:
            connection = smtplib.SMTP(
                host, port, timeout=10
            )

        with connection as server:

            if security == "starttls":
                server.starttls(context=context)

            if username:
                server.login(username, password)

            server.send_message(message)

    except (smtplib.SMTPException, OSError):
        raise EmailServiceError("Email delivery failed.") from None

    return True
