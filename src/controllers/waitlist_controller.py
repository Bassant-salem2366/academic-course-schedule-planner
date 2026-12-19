
import secrets

from flask import Blueprint, render_template
from flask import session, request, abort
from flask import redirect, url_for, flash, current_app

from models.profile_model import get_student_profile


waitlist_bp = Blueprint("waitlist", __name__)


@waitlist_bp.route("/student/waitlist", methods=["GET", "POST"])
def waitlist():

    if session.get("role") != "Student":
        abort(403)

    if session.get("userID") is None:
        abort(403)

    list_provider = current_app.config.get(
        "WAITLIST_LIST_PROVIDER"
    )

    join_provider = current_app.config.get(
        "WAITLIST_JOIN_PROVIDER"
    )

    cancel_provider = current_app.config.get(
        "WAITLIST_CANCEL_PROVIDER"
    )

    if "waitlist_csrf" not in session:

        session["waitlist_csrf"] = secrets.token_urlsafe(32)

    if request.method == "POST":

        token = request.form.get("csrf_token", "")

        if not secrets.compare_digest(
        token.encode(),
        session["waitlist_csrf"].encode()
    ):
         abort(403)

        section_no = request.form.get("section_no", type=int)

        if section_no is None or section_no <= 0:
            abort(400)

        action = request.form.get("action", "join")

        if action not in ("join", "cancel"):
            abort(400)

        if action == "cancel":
            if cancel_provider is None:
                flash("Cancellation service is unavailable.", "error")
            else:
                try:
                    student = get_student_profile(session["userID"])

                    if student is None:
                        flash("Student profile is unavailable.", "error")
                    else:
                        result = cancel_provider(
                            student["studentNO"],
                            section_no
                        )
                        flash(
                            result["message"],
                            "success" if result["success"] else "error"
                        )
                except Exception:
                    current_app.logger.exception(
                        "Could not cancel waitlist request"
                    )
                    flash("Could not cancel waitlist request.", "error")

            return redirect(url_for("waitlist.waitlist"))

        if join_provider is None:

            flash("Waitlist service is unavailable.", "error")

        else:

            try:

                student = get_student_profile(session["userID"])

                if student is None:

                    flash("Student profile is unavailable.", "error")

                else:

                    success, message = join_provider(
                        student["studentNO"],
                        section_no
                    )

                    if success:
                        flash(message, "success")
                    else:
                        flash(message, "error")

            except Exception:

                current_app.logger.exception(
                    "Could not join waitlist"
                )

                flash("Could not join waitlist.", "error")

        return redirect(url_for("waitlist.waitlist"))

    selected_section = request.args.get("section", type=int)

    entries = None
    message = None

    if list_provider is None:

        message = "Waitlist data is currently unavailable."

    else:

        try:

            student = get_student_profile(session["userID"])

            if student is not None:

                entries = list_provider(student["studentNO"])

            else:

                message = "Student profile is unavailable."

        except Exception:

            current_app.logger.exception(
                "Could not load waitlist"
            )

            message = "Could not load waitlist data."

    return render_template(
        "waitlist.html",
        entries=entries,
        message=message,
        selected_section=selected_section,
        join_available=join_provider is not None,
        cancel_available=cancel_provider is not None,
        csrf_token=session["waitlist_csrf"]
    )
