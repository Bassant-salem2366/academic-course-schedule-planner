from io import BytesIO
from datetime import date
from flask import Blueprint, session, abort
from flask import current_app, send_file, render_template
from models.profile_model import get_student_profile
from src.services.schedule_export import export_pdf
from src.services.schedule_export import export_ics
from src.services.schedule_export import format_time


export_bp = Blueprint("export", __name__)


@export_bp.route(
    "/student/timetable/export/<schedule_type>/<file_type>"
)
def schedule_export(schedule_type, file_type):

    if session.get("role") != "Student":

        abort(403)

    if session.get("userID") is None:

        abort(403)

    if schedule_type not in ("draft", "registered"):

        abort(404)

    if file_type not in ("pdf", "ics", "print"):

        abort(404)

    student = get_student_profile(session["userID"])

    if student is None:

        abort(403)

    provider = current_app.config.get(
        "SCHEDULE_EXPORT_PROVIDER"
    )

    if provider is None:

        abort(503, "Schedule export service is unavailable.")

    try:

        data = provider(
            student["studentNO"],
            schedule_type
        )

    except Exception:

        current_app.logger.exception(
            "Could not load schedule."
        )

        abort(503, "Could not load schedule.")

    if not data or not data.get("sections"):

        abort(404, "No schedule available.")

    sections = data["sections"]

    if file_type == "pdf":

        output = export_pdf(sections, schedule_type)

        return send_file(
            output,
            mimetype="application/pdf",
            as_attachment=True,
            download_name=schedule_type + "_schedule.pdf"
        )

    if file_type == "ics":

        start_date = date.fromisoformat(
            str(data["start_date"])
        )

        end_date = date.fromisoformat(
            str(data["end_date"])
        )

        output = export_ics(
            sections,
            start_date,
            end_date
        )

        return send_file(
            BytesIO(output),
            mimetype="text/calendar",
            as_attachment=True,
            download_name=schedule_type + "_schedule.ics"
        )

    return render_template(
        "schedule_export.html",
        sections=sections,
        schedule_type=schedule_type,
        format_time=format_time
    )


@export_bp.after_request
def prevent_cache(response):

    response.headers["Cache-Control"] = "private, no-store"

    return response