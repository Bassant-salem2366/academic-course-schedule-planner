
from datetime import date


def validate_semester_settings(form):

    try:

        start_date = date.fromisoformat(
            form.get("startDate", "")
        )

        end_date = date.fromisoformat(
            form.get("endDate", "")
        )

        drop_deadline = date.fromisoformat(
            form.get("dropDeadline", "")
        )

        registration_start = date.fromisoformat(
            form.get("registrationStart", "")
        )

        registration_end = date.fromisoformat(
            form.get("registrationEnd", "")
        )

        min_credits = int(form.get("minCredits", ""))

        max_credits = int(form.get("maxCredits", ""))

    except (ValueError, TypeError):

        return None, "Enter valid dates and credit hours."

    if end_date <= start_date:

        return None, "Semester end date must be after start date."

    if drop_deadline < start_date or drop_deadline > end_date:

        return None, "Drop deadline must be within the semester."

    if registration_end < registration_start:

        return None, "Invalid registration window."

    if min_credits < 0 or max_credits <= 0:

        return None, "Invalid credit hours."

    if min_credits > max_credits:

        return None, "Minimum credits cannot exceed maximum credits."

    settings = {
        "startDate": start_date,
        "endDate": end_date,
        "dropDeadline": drop_deadline,
        "registrationStart": registration_start,
        "registrationEnd": registration_end,
        "minCredits": min_credits,
        "maxCredits": max_credits
    }

    return settings, None
