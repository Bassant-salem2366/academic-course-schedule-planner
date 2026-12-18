from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired

try:
    from src.services.email_service import send_email, EmailServiceError
except ImportError:
    from services.email_service import send_email, EmailServiceError


ACTIVATION_SALT = "coursecompass-account-activation"
RESET_SALT = "coursecompass-password-reset"
DEFAULT_MAX_AGE_SECONDS = 3600  # 1 hour


def _serializer(secret_key):
    return URLSafeTimedSerializer(secret_key)


def generate_token(secret_key, user_id, email, purpose="reset"):
    salt = ACTIVATION_SALT if purpose == "activation" else RESET_SALT
    return _serializer(secret_key).dumps({"user_id": user_id, "email": email}, salt=salt)


def verify_token(secret_key, token, purpose="reset", max_age=DEFAULT_MAX_AGE_SECONDS):
    salt = ACTIVATION_SALT if purpose == "activation" else RESET_SALT
    try:
        data = _serializer(secret_key).loads(token, salt=salt, max_age=max_age)
        return data, None
    except SignatureExpired:
        return None, "This link has expired. Please request a new one."
    except BadSignature:
        return None, "Invalid verification link."


def send_auth_email(recipient, subject, body):
    """Send activation/reset email; returns (sent: bool, error: str|None)."""
    try:
        send_email(recipient, subject, body)
        return True, None
    except EmailServiceError as exc:
        return False, str(exc)