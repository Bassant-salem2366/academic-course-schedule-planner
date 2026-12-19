from flask import Blueprint, current_app, render_template, request, url_for
from werkzeug.security import generate_password_hash

from models.db_helper import get_connection
from src.services.auth_tokens import generate_token, password_fingerprint, verify_token
from src.services.email_adapter import SmtpEmailAdapter

account_recovery_bp = Blueprint("account_recovery", __name__)


def _get_email_adapter():
    return current_app.config.get("EMAIL_ADAPTER") or SmtpEmailAdapter()


def _find_user_by_email(email):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT userID, fullName, universityEmail, accountStatus, passwordHash FROM Users WHERE LOWER(universityEmail) = LOWER(?)",
        (email,),
    )
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    return {
        "userID": row[0],
        "fullName": row[1],
        "universityEmail": row[2],
        "accountStatus": row[3],
        "passwordHash": row[4],
    }


def _get_password_hash(user_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT passwordHash FROM Users WHERE userID = ?", (user_id,))
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


@account_recovery_bp.route("/activate", methods=["GET", "POST"])
def request_activation():
    message = None
    error = None

    if request.method == "POST":
        email = request.form.get("email", "").strip()
        user = _find_user_by_email(email)
        generic_msg = "If that email exists and needs activation, an activation link has been sent."

        if not user or user["accountStatus"] != "Pending":
            message = generic_msg
        else:
            token = generate_token(current_app.secret_key, user["userID"], user["universityEmail"], purpose="activation")
            link = url_for("account_recovery.confirm_activation", token=token, _external=True)
            sent = _get_email_adapter().send(
                user["universityEmail"],
                "CourseCompass - Activate Your Account",
                f"Hello {user['fullName']},\n\nActivate your account using this link (valid for 1 hour):\n{link}\n",
            )
            if sent:
                message = generic_msg
            else:
                error = "Unable to send activation email right now. Please try again later or contact support."

    return render_template("account_recovery.html", mode="activate_request", message=message, error=error, dev_link=None)


@account_recovery_bp.route("/activate/<token>", methods=["GET"])
def confirm_activation(token):
    data, err = verify_token(current_app.secret_key, token, purpose="activation")
    if err:
        return render_template("account_recovery.html", mode="result", error=err, message=None, dev_link=None)

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "UPDATE Users SET accountStatus = 'Active', failedAttempts = 0, lockedUntil = NULL WHERE userID = ? AND accountStatus = 'Pending'",
        (data["user_id"],),
    )
    updated = cur.rowcount
    conn.commit()
    conn.close()

    if updated == 0:
        return render_template(
            "account_recovery.html",
            mode="result",
            error="This account cannot be activated (it may already be active or deactivated).",
            message=None,
            dev_link=None,
        )

    return render_template(
        "account_recovery.html",
        mode="result",
        message="Your account is now active! You can log in.",
        error=None,
        dev_link=None,
    )


@account_recovery_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    message = None
    error = None

    if request.method == "POST":
        email = request.form.get("email", "").strip()
        user = _find_user_by_email(email)
        generic_msg = "If that email exists in our system, a password reset link has been sent."

        if not user:
            message = generic_msg
        else:
            ver = password_fingerprint(user.get("passwordHash"))
            token = generate_token(
                current_app.secret_key,
                user["userID"],
                user["universityEmail"],
                purpose="reset",
                token_version=ver,
            )
            link = url_for("account_recovery.reset_password", token=token, _external=True)
            sent = _get_email_adapter().send(
                user["universityEmail"],
                "CourseCompass - Password Reset Request",
                f"Hello {user['fullName']},\n\nReset your password using this link (valid for 1 hour):\n{link}\n",
            )
            if sent:
                message = generic_msg
            else:
                error = "Unable to send password reset email right now. Please try again later or contact support."

    return render_template("account_recovery.html", mode="reset_request", message=message, error=error, dev_link=None)


@account_recovery_bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    raw_data, err = verify_token(current_app.secret_key, token, purpose="reset")
    if err:
        return render_template("account_recovery.html", mode="result", error=err, message=None, dev_link=None)

    current_hash = _get_password_hash(raw_data["user_id"])
    expected_ver = password_fingerprint(current_hash) if current_hash else None
    if raw_data.get("ver") and expected_ver and raw_data.get("ver") != expected_ver:
        return render_template(
            "account_recovery.html",
            mode="result",
            error="This reset link has already been used. Please request a new one.",
            message=None,
            dev_link=None,
        )

    if request.method == "POST":
        new_pw = request.form.get("password", "")
        confirm_pw = request.form.get("confirm_password", "")
        if len(new_pw) < 8:
            return render_template(
                "account_recovery.html",
                mode="reset_form",
                error="Password must be at least 8 characters.",
                message=None,
                dev_link=None,
            )
        if new_pw != confirm_pw:
            return render_template(
                "account_recovery.html",
                mode="reset_form",
                error="Passwords do not match.",
                message=None,
                dev_link=None,
            )

        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "UPDATE Users SET passwordHash = ?, failedAttempts = 0, lockedUntil = NULL WHERE userID = ?",
            (generate_password_hash(new_pw), raw_data["user_id"]),
        )
        conn.commit()
        conn.close()
        return render_template(
            "account_recovery.html",
            mode="result",
            message="Password updated successfully! You can now log in.",
            error=None,
            dev_link=None,
        )

    return render_template("account_recovery.html", mode="reset_form", message=None, error=None, dev_link=None)