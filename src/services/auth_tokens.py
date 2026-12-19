import hashlib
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


def password_fingerprint(password_hash):
    """Short SHA-256 fingerprint of current passwordHash to invalidate reset tokens after use."""
    if not password_hash:
        return None
    return hashlib.sha256(password_hash.encode("utf-8")).hexdigest()[:16]


def generate_token(secret_key, user_id, email, purpose="reset", token_version=None):
    salt = ACTIVATION_SALT if purpose == "activation" else RESET_SALT
    payload = {"user_id": user_id, "email": email}
    if token_version:
        payload["ver"] = token_version
    return _serializer(secret_key).dumps(payload, salt=salt)


def verify_token(secret_key, token, purpose="reset", max_age=DEFAULT_MAX_AGE_SECONDS, expected_version=None):
    salt = ACTIVATION_SALT if purpose == "activation" else RESET_SALT
    try:
        data = _serializer(secret_key).loads(token, salt=salt, max_age=max_age)
    except SignatureExpired:
        return None, "This link has expired. Please request a new one."
    except BadSignature:
        return None, "Invalid verification link."

    if expected_version is not None and data.get("ver") != expected_version:
        return None, "This link has already been used. Please request a new one."
    return data, None


def send_auth_email(recipient, subject, body):
    """Send activation/reset email; returns (sent: bool, error: str|None)."""
    try:
        send_email(recipient, subject, body)
        return True, None
    except EmailServiceError as exc:
        return False, str(exc)