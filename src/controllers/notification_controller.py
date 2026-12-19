from flask import Blueprint, redirect, render_template, session, url_for
from models.notification_model import get_user_notifications, mark_notification_read

notification_bp = Blueprint("notifications", __name__)


@notification_bp.route("/notifications", methods=["GET"])
def view_notifications():
    user_id = session.get("userID")
    if not user_id:
        return redirect(url_for("auth.login"))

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

    mark_notification_read(notification_id, user_id)
    return redirect(url_for("notifications.view_notifications"))