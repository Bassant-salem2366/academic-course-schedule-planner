from flask import Blueprint, current_app, render_template, request, url_for
from werkzeug.security import generate_password_hash

from models.db_helper import get_connection
from src.services.auth_tokens import generate_token, verify_token
from src.services.email_adapter import SmtpEmailAdapter

account_recovery_bp = Blueprint("account_recovery", __name__)


def _find_user_by_email(email):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT userID, fullName, universityEmail, accountStatus FROM Users WHERE LOWER(universityEmail) = LOWER(?)",
        (email,),
    )
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    return {"userID": row[0], "fullName": row[1], "universityEmail": row[2], "accountStatus": row[3]}


@account_recovery_bp.route("/activate", methods=["GET", "POST"])
def request_activation():
    message = None
    error = None
    dev_link = None

    if request.method == "POST":
        email = request.form.get("email", "").strip()
        user = _find_user_by_email(email)
        if not user:
            message = "If that email exists in our system, an activation link has been prepared."
        elif user["accountStatus"] == "Active":
            message = "This account is already active. You can log in."
        else:
            token = generate_token(current_app.secret_key, user["userID"], user["universityEmail"], purpose="activation")
            link = url_for("account_recovery.confirm_activation", token=token, _external=True)
            sent = SmtpEmailAdapter().send(
                user["universityEmail"],
                "CourseCompass - Activate Your Account",
                f"Hello {user['fullName']},\n\nActivate your account using this link (valid for 1 hour):\n{link}\n",
            )
            if sent:
                message = "Activation email sent! Check your inbox."
            else:
                message = "SMTP is not configured locally. Use the activation link below:"
                dev_link = link

    return render_template("account_recovery.html", mode="activate_request", message=message, error=error, dev_link=dev_link)


@account_recovery_bp.route("/activate/<token>", methods=["GET"])
def confirm_activation(token):
    data, err = verify_token(current_app.secret_key, token, purpose="activation")
    if err:
        return render_template("account_recovery.html", mode="result", error=err, message=None, dev_link=None)

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "UPDATE Users SET accountStatus = 'Active', failedAttempts = 0, lockedUntil = NULL WHERE userID = ?",
        (data["user_id"],),
    )
    conn.commit()
    conn.close()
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
    dev_link = None

    if request.method == "POST":
        email = request.form.get("email", "").strip()
        user = _find_user_by_email(email)
        if not user:
            message = "If that email exists in our system, a password reset link has been prepared."
        else:
            token = generate_token(current_app.secret_key, user["userID"], user["universityEmail"], purpose="reset")
            link = url_for("account_recovery.reset_password", token=token, _external=True)
            sent = SmtpEmailAdapter().send(
                user["universityEmail"],
                "CourseCompass - Password Reset Request",
                f"Hello {user['fullName']},\n\nReset your password using this link (valid for 1 hour):\n{link}\n",
            )
            if sent:
                message = "Password reset email sent! Check your inbox."
            else:
                message = "SMTP is not configured locally. Use the reset link below:"
                dev_link = link

    return render_template("account_recovery.html", mode="reset_request", message=message, error=error, dev_link=dev_link)


@account_recovery_bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    data, err = verify_token(current_app.secret_key, token, purpose="reset")
    if err:
        return render_template("account_recovery.html", mode="result", error=err, message=None, dev_link=None)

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
            (generate_password_hash(new_pw), data["user_id"]),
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