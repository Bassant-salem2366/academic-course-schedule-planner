import pytest

from datetime import time
from unittest.mock import Mock, patch

from src.app import app
from src.models.admin_course import ValidationError
from src.services.section_changes import get_section_changes


def make_section():

    return Mock(
        sectionNo=1,
        courseCode="CSAI203",
        semesterID=1,
        instructor="Dr. Ahmed",
        room="Room 101",
        capacity=30,
        SectionStatus="Active"
    )


def make_slots():

    return [
        Mock(
            dayOfWeek="Sunday",
            startTime=time(9, 0),
            endTime=time(11, 0)
        )
    ]


def make_form():

    return {
        "course_code": "CSAI203",
        "semester_id": "1",
        "instructor": "Dr. Ahmed",
        "room": "Room 101",
        "capacity": "30",
        "slots": "Sunday,09:00,11:00",
        "csrf_token": "test-token"
    }


@pytest.fixture
def client():

    app.config["TESTING"] = True

    client = app.test_client()

    with client.session_transaction() as session:

        session["userID"] = 1
        session["role"] = "Administrator"
        session["admin_csrf"] = "test-token"

    return client


@pytest.fixture
def section_model():

    with patch(
        "src.controllers.admin_course_controller.default_repository"
    ) as model:

        model.ValidationError = ValidationError

        model.get_section.return_value = (
            make_section(),
            make_slots()
        )

        model.get_all_courses.return_value = []
        model.get_semesters.return_value = []

        yield model


# Service Tests

def test_no_changes():

    changes = get_section_changes(
        make_section(),
        make_slots(),
        "Dr. Ahmed",
        "Room 101",
        [("Sunday", "09:00", "11:00")]
    )

    assert changes == {}


def test_room_change():

    changes = get_section_changes(
        make_section(),
        make_slots(),
        "Dr. Ahmed",
        "Room 202",
        [("Sunday", "09:00", "11:00")]
    )

    assert changes["room"]["old"] == "Room 101"
    assert changes["room"]["new"] == "Room 202"


def test_instructor_change():

    changes = get_section_changes(
        make_section(),
        make_slots(),
        "Dr. Ali",
        "Room 101",
        [("Sunday", "09:00", "11:00")]
    )

    assert changes["instructor"]["old"] == "Dr. Ahmed"
    assert changes["instructor"]["new"] == "Dr. Ali"


def test_schedule_change():

    changes = get_section_changes(
        make_section(),
        make_slots(),
        "Dr. Ahmed",
        "Room 101",
        [("Monday", "12:00", "14:00")]
    )

    assert "schedule" in changes


def test_schedule_order():

    slots = make_slots()

    slots.append(
        Mock(
            dayOfWeek="Monday",
            startTime=time(12, 0),
            endTime=time(14, 0)
        )
    )

    changes = get_section_changes(
        make_section(),
        slots,
        "Dr. Ahmed",
        "Room 101",
        [
            ("Monday", "12:00", "14:00"),
            ("Sunday", "09:00", "11:00")
        ]
    )

    assert changes == {}


# Controller Tests

def test_send_notification(client, section_model):

    form = make_form()
    form["room"] = "Room 202"

    provider = Mock()

    with patch.dict(app.config, {
        "SECTION_CHANGE_PROVIDER": provider
    }):

        response = client.post(
            "/admin/sections/1/edit",
            data=form
        )

    assert response.status_code == 303

    section_model.save_section.assert_called_once()

    provider.assert_called_once_with(
        1,
        {
            "room": {
                "old": "Room 101",
                "new": "Room 202"
            }
        }
    )


def test_no_notification(client, section_model):

    provider = Mock()

    with patch.dict(app.config, {
        "SECTION_CHANGE_PROVIDER": provider
    }):

        response = client.post(
            "/admin/sections/1/edit",
            data=make_form()
        )

    assert response.status_code == 303

    provider.assert_not_called()


def test_notification_failure(client, section_model):

    form = make_form()
    form["room"] = "Room 202"

    provider = Mock(
        side_effect=Exception("Notification failed")
    )

    with patch.dict(app.config, {
        "SECTION_CHANGE_PROVIDER": provider
    }):

        response = client.post(
            "/admin/sections/1/edit",
            data=form
        )

    assert response.status_code == 303

    section_model.save_section.assert_called_once()

    provider.assert_called_once()


def test_save_failure(client, section_model):

    form = make_form()
    form["room"] = "Room 202"

    provider = Mock()

    section_model.save_section.side_effect = (
        ValidationError("Room conflict")
    )

    with patch.dict(app.config, {
        "SECTION_CHANGE_PROVIDER": provider
    }):

        with patch(
            "src.controllers.admin_course_controller.render_template",
            return_value="Room conflict"
        ):

            response = client.post(
                "/admin/sections/1/edit",
                data=form
            )

    assert response.status_code == 200

    provider.assert_not_called()


def test_notification_unavailable(client, section_model):

    form = make_form()
    form["room"] = "Room 202"

    with patch.dict(app.config, {
        "SECTION_CHANGE_PROVIDER": None
    }):

        response = client.post(
            "/admin/sections/1/edit",
            data=form
        )

    assert response.status_code == 303

    section_model.save_section.assert_called_once()

def test_section_notification_recipient_integration(client, section_model):
    form = make_form()
    form["room"] = "Room 202"

    recipients = Mock(return_value=[
        {"userID": 10, "universityEmail": "student@example.com"}
    ])

    notify = Mock(return_value={"notificationID": 1})

    with patch.dict(app.config, {
        "SECTION_CHANGE_PROVIDER": None,
        "SECTION_CHANGE_RECIPIENTS_PROVIDER": recipients,
        "SECTION_CHANGE_NOTIFICATION_PROVIDER": notify
    }):
        response = client.post(
            "/admin/sections/1/edit",
            data=form
        )

    assert response.status_code == 303
    recipients.assert_called_once_with(1)
    notify.assert_called_once()
    assert notify.call_args.kwargs["user_id"] == 10
