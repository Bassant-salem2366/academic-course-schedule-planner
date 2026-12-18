try:
    from src.services.email_service import send_email, EmailServiceError
except ImportError:
    from services.email_service import send_email, EmailServiceError


class EmailSender:
    """Target interface for sending emails (Adapter Pattern)."""

    def send(self, recipient, subject, body):
        raise NotImplementedError


class SmtpEmailAdapter(EmailSender):
    """Adapts CourseCompass's SMTP email_service to the EmailSender interface."""

    def send(self, recipient, subject, body):
        try:
            return bool(send_email(recipient, subject, body))
        except EmailServiceError:
            return False


class InMemoryEmailAdapter(EmailSender):
    """Test double adapter that records sent emails in memory without SMTP."""

    def __init__(self, should_succeed=True):
        self.should_succeed = should_succeed
        self.sent_messages = []

    def send(self, recipient, subject, body):
        if not self.should_succeed:
            return False
        self.sent_messages.append(
            {"recipient": recipient, "subject": subject, "body": body}
        )
        return True