import pytest

from datetime import date
from unittest.mock import Mock, patch

from icalendar import Calendar

from src.app import app
from src.services.schedule_export import export_pdf, export_ics


def make_data():

    return {
        "sections": [
            {
                "course_code": "CSAI203",
                "section_id": 1,
                "day": "Sunday",
                "start_time": "09:00",
                "end_time": "11:00",
                "room": "Room 101",
                "instructor": "Dr. Ahmed"
            }
        ],

        "start_date": date(2027, 2, 7),
        "end_date": date(2027, 2, 21)
    }


@pytest.fixture
def client():

    app.config["TESTING"] = True

    client = app.test_client()

    with client.session_transaction() as session:

        session["userID"] = 1
        session["role"] = "Student"

    with patch(
        "src.controllers.export_controller.get_student_profile",
        return_value={"studentNO": "1001"}
    ):

        yield client


# Service Tests

def test_export_pdf():

    data = make_data()

    output = export_pdf(data["sections"], "draft")

    assert output.read(4) == b"%PDF"


def test_export_ics():

    data = make_data()

    output = export_ics(
        data["sections"],
        data["start_date"],
        data["end_date"]
    )

    calendar = Calendar.from_ical(output)

    events = calendar.walk("VEVENT")

    assert len(events) == 3

    assert str(events[0]["SUMMARY"]) == "CSAI203"
    assert str(events[0]["LOCATION"]) == "Room 101"


def test_invalid_dates():

    data = make_data()

    with pytest.raises(ValueError):

        export_ics(
            data["sections"],
            data["end_date"],
            data["start_date"]
        )


# Controller Tests

def test_guest_forbidden():

    guest = app.test_client()

    response = guest.get(
        "/student/timetable/export/draft/pdf"
    )

    assert response.status_code == 403


def test_invalid_schedule_type(client):

    response = client.get(
        "/student/timetable/export/invalid/pdf"
    )

    assert response.status_code == 404


def test_export_unavailable(client):

    with patch.dict(app.config, {
        "SCHEDULE_EXPORT_PROVIDER": None
    }):

        response = client.get(
            "/student/timetable/export/draft/pdf"
        )

    assert response.status_code == 503


def test_empty_schedule(client):

    provider = Mock(
        return_value={"sections": []}
    )

    with patch.dict(app.config, {
        "SCHEDULE_EXPORT_PROVIDER": provider
    }):

        response = client.get(
            "/student/timetable/export/draft/pdf"
        )

    assert response.status_code == 404


def test_download_pdf(client):

    provider = Mock(return_value=make_data())

    with patch.dict(app.config, {
        "SCHEDULE_EXPORT_PROVIDER": provider
    }):

        response = client.get(
            "/student/timetable/export/draft/pdf"
        )

    assert response.status_code == 200

    assert response.mimetype == "application/pdf"

    assert response.data.startswith(b"%PDF")

    provider.assert_called_once_with("1001", "draft")


def test_download_ics(client):

    provider = Mock(return_value=make_data())

    with patch.dict(app.config, {
        "SCHEDULE_EXPORT_PROVIDER": provider
    }):

        response = client.get(
            "/student/timetable/export/registered/ics"
        )

    assert response.status_code == 200

    assert response.mimetype == "text/calendar"

    assert b"BEGIN:VCALENDAR" in response.data

    provider.assert_called_once_with(
        "1001", "registered"
    )


def test_print_schedule(client):

    provider = Mock(return_value=make_data())

    with patch.dict(app.config, {
        "SCHEDULE_EXPORT_PROVIDER": provider
    }):

        response = client.get(
            "/student/timetable/export/registered/print"
        )

    assert response.status_code == 200

    assert b"CSAI203" in response.data
    assert b"Room 101" in response.data
    assert b"Print Schedule" in response.data

def test_export_missing_user_id(client):
    with client.session_transaction() as session:
        session.pop("userID", None)

    response = client.get(
        "/student/timetable/export/draft/pdf"
    )

    assert response.status_code == 403


def test_export_invalid_file_type(client):
    response = client.get(
        "/student/timetable/export/draft/csv"
    )

    assert response.status_code == 404


def test_export_missing_profile(client):
    with patch(
        "src.controllers.export_controller.get_student_profile",
        return_value=None
    ):
        response = client.get(
            "/student/timetable/export/draft/pdf"
        )

    assert response.status_code == 403


def test_export_provider_failure(client):
    provider = Mock(side_effect=RuntimeError("Unavailable"))

    with patch.dict(app.config, {
        "SCHEDULE_EXPORT_PROVIDER": provider
    }):
        response = client.get(
            "/student/timetable/export/draft/pdf"
        )

    assert response.status_code == 503


def test_export_invalid_data(client):
    data = make_data()
    data.pop("start_date")

    provider = Mock(return_value=data)

    with patch.dict(app.config, {
        "SCHEDULE_EXPORT_PROVIDER": provider
    }):
        response = client.get(
            "/student/timetable/export/draft/ics"
        )

    assert response.status_code == 503
