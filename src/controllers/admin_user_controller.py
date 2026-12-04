from flask import Blueprint, render_template, request, redirect, url_for, session
from models.admin_user_model import (
    search_users, update_user_status, update_user_role, trigger_password_reset
)

admin_user_bp = Blueprint("admin_user", __name__)

@admin_user_bp.route("/admin/users", methods=["GET", "POST"])
def manage_users():
    if session.get("role") != "Administrator":
        return redirect(url_for("auth.login"))

    message, error = None, None
    query = request.args.get("q", "")

    if request.method == "POST":
        action = request.form.get("action")
        target_id = int(request.form.get("userID", 0))
        if action == "toggle_status":
            new_status = request.form.get("newStatus")
            message, error = update_user_status(target_id, new_status)
        elif action == "change_role":
            new_role = request.form.get("newRole")
            message, error = update_user_role(target_id, new_role)
        elif action == "reset_password":
            message, error = trigger_password_reset(target_id)

    users = search_users(query)
    return render_template("admin_users.html", users=users, query=query, message=message, error=error)