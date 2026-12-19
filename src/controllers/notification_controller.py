import secrets

from flask import Blueprint, abort, redirect, render_template, request, session, url_for
from models.notification_model import get_user_notifications, mark_notification_read

notification_bp = Blueprint("notifications", __name__)


@notification_bp.route("/notifications", methods=["GET"])
def view_notifications():
    user_id = session.get("userID")
    if not user_id:
        return redirect(url_for("auth.login"))

    if "notification_csrf" not in session:
        session["notification_csrf"] = secrets.token_urlsafe(32)

    items = get_user_notifications(user_id)
    unread_count = sum(1 for item in items if not item["isRead"])
    return render_template(
        "notifications.html",
        notifications=items,
        unread_count=unread_count,
    )


@notification_bp.route("/notifications/<int:notification_id>/read", methods=["POST"])
def mark_read(notification_id):
    user_id = session.get("userID")
    if not user_id:
        return redirect(url_for("auth.login"))

    token = request.form.get("csrf_token", "")
    expected = session.get("notification_csrf", "")
    if not expected or not secrets.compare_digest(token, expected):
        abort(403)

    mark_notification_read(notification_id, user_id)
    return redirect(url_for("notifications.view_notifications"))