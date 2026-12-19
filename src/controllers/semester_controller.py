
import secrets

from flask import Blueprint, render_template
from flask import session, request, abort
from flask import redirect, url_for, flash, current_app

from src.repositories.admin_course_repository import AdminCourseRepository


def get_semesters():
    repository = current_app.config.get("ADMIN_COURSE_REPOSITORY")
    if repository is None:
        repository = AdminCourseRepository()
    return repository.get_semesters()

from src.services.semester_settings import validate_semester_settings


semester_bp = Blueprint("semester", __name__)


@semester_bp.route("/admin/semesters", methods=["GET", "POST"])
def semester_settings():

    if session.get("role") != "Administrator":
        abort(403)

    if session.get("userID") is None:
        abort(403)

    get_provider = current_app.config.get(
        "SEMESTER_SETTINGS_GET_PROVIDER"
    )

    save_provider = current_app.config.get(
        "SEMESTER_SETTINGS_SAVE_PROVIDER"
    )

    if "semester_csrf" not in session:

        session["semester_csrf"] = secrets.token_urlsafe(32)

    if request.method == "POST":

        token = request.form.get("csrf_token", "")

        if not secrets.compare_digest(
            token.encode(),
            session["semester_csrf"].encode()
        ):
            abort(403)

        semester_id = request.form.get("semester_id", type=int)

        if semester_id is None or semester_id <= 0:
            abort(400)

        settings, error = validate_semester_settings(request.form)

        if error:

            flash(error, "error")

        elif get_provider is None or save_provider is None:

            flash("Semester settings service is unavailable.", "error")

        else:

            try:

                success, message = save_provider(
                    semester_id,
                    settings
                )

                if success:
                    flash(message, "success")
                else:
                    flash(message, "error")

            except Exception:

                current_app.logger.exception(
                    "Could not save semester settings"
                )

                flash("Could not save settings.", "error")

        return redirect(
            url_for(
                "semester.semester_settings",
                semester_id=semester_id
            )
        )

    semesters = []
    settings = None
    message = None

    semester_id = request.args.get("semester_id", type=int)

    try:

        semesters = get_semesters()

        if semester_id is not None:

            semester_ids = []

            for semester in semesters:
                semester_ids.append(semester.semesterID)

            if semester_id not in semester_ids:

                message = "Invalid semester."

            elif get_provider is None:

                message = "Semester settings are not available yet."

            else:

                settings = get_provider(semester_id)

                if settings is None:

                    message = "No settings found for this semester."

    except Exception:

        current_app.logger.exception(
            "Could not load semester settings"
        )

        message = "Semester data is currently unavailable."

    return render_template(
        "semester_settings.html",
        semesters=semesters,
        semester_id=semester_id,
        settings=settings,
        message=message,
        can_save=save_provider is not None and get_provider is not None,
        csrf_token=session["semester_csrf"]
    )
