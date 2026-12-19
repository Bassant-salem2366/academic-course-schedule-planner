import pytest
from unittest.mock import Mock, patch
from src.app import app
from src.models.admin_course import ValidationError


@pytest.fixture
def client():

    app.config["TESTING"] = True

    return app.test_client()


@pytest.fixture
def admin(client):

    user = {
        "userID": 1,
        "fullName": "Test Admin",
        "role": "Administrator"
    }

    with patch(
        "controllers.auth_controller.authenticate_user",
        return_value=(user, None)
    ):

        response = client.post(
            "/login",
            data={
                "identifier": "admin",
                "password": "password"
            },
            follow_redirects=True
        )

    assert response.status_code == 200
    assert b"Admin Dashboard" in response.data

    return client


@pytest.fixture
def model():

    with patch(
        "src.controllers.admin_course_controller.default_repository"
    ) as model:

        model.ValidationError = ValidationError

        model.get_all_courses.return_value = []
        model.get_all_sections.return_value = ([], {})
        model.get_semesters.return_value = []

        model.get_course_by_code.return_value = Mock(
            code="CSAI203",
            title="Software Engineering",
            department="CS",
            creditHours=3,
            description="Software course",
            CourseStatus="Active"
        )

        model.get_section.return_value = (
            Mock(
                sectionNo=1,
                courseCode="CSAI203",
                SectionStatus="Active"
            ),
            []
        )

        yield model


def get_token(client):

    with client.session_transaction() as session:

        return session["admin_csrf"]


def course_form(token):

    return {
        "code": "CSAI203",
        "title": "Software Engineering",
        "department": "CS",
        "credits": "3",
        "description": "Software course",
        "csrf_token": token
    }


def section_form(token):

    return {
        "section_no": "1",
        "course_code": "CSAI203",
        "semester_id": "1",
        "instructor": "Dr. Ahmed",
        "room": "Room 101",
        "capacity": "30",
        "slots": "Sunday,09:00,11:00",
        "csrf_token": token
    }


def test_course_management_flow(admin, model):

    response = admin.get("/admin/courses/add")

    assert response.status_code == 200

    token = get_token(admin)
    form = course_form(token)

    response = admin.post(
        "/admin/courses/add",
        data=form,
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Course saved successfully" in response.data

    model.add_course.assert_called_once_with(
        "CSAI203",
        "Software Engineering",
        "CS",
        3,
        "Software course"
    )

    response = admin.get("/admin/courses/CSAI203/edit")

    assert response.status_code == 200

    form["title"] = "Updated Software Engineering"

    response = admin.post(
        "/admin/courses/CSAI203/edit",
        data=form
    )

    assert response.status_code == 303

    model.update_course.assert_called_once_with(
        "CSAI203",
        "Updated Software Engineering",
        "CS",
        3,
        "Software course"
    )

    response = admin.get("/admin/courses/CSAI203/archive")

    assert response.status_code == 200

    response = admin.post(
        "/admin/courses/CSAI203/archive",
        data={"csrf_token": token}
    )

    assert response.status_code == 303

    model.archive_course.assert_called_once_with("CSAI203")


def test_section_management_flow(admin, model):

    response = admin.get("/admin/sections/add")

    assert response.status_code == 200

    token = get_token(admin)

    response = admin.post(
        "/admin/sections/add",
        data=section_form(token)
    )

    assert response.status_code == 303

    model.save_section.assert_called_once_with(
        1,
        "CSAI203",
        1,
        "Dr. Ahmed",
        "Room 101",
        30,
        [("Sunday", "09:00", "11:00")],
        editing=False
    )

    response = admin.get("/admin/sections/1/archive")

    assert response.status_code == 200

    response = admin.post(
        "/admin/sections/1/archive",
        data={"csrf_token": token}
    )

    assert response.status_code == 303

    model.archive_section.assert_called_once_with(1)


@pytest.mark.parametrize("field, value", [
    ("code", "CS 203"),
    ("title", ""),
    ("department", ""),
    ("credits", "abc"),
    ("credits", "-1")
])
def test_invalid_course_data(admin, model, field, value):

    admin.get("/admin/courses/add")

    form = course_form(get_token(admin))
    form[field] = value

    response = admin.post(
        "/admin/courses/add",
        data=form
    )

    assert response.status_code == 200

    model.add_course.assert_not_called()


@pytest.mark.parametrize("slots", [
    "",
    "InvalidDay,09:00,11:00",
    "Sunday,9:00,11:00",
    "Sunday,25:00,26:00",
    "Sunday,11:00,09:00",
    "Sunday,09:00,11:00\nSunday,10:00,12:00"
])
def test_invalid_section_slots(admin, model, slots):

    admin.get("/admin/sections/add")

    form = section_form(get_token(admin))
    form["slots"] = slots

    response = admin.post(
        "/admin/sections/add",
        data=form
    )

    assert response.status_code == 200

    model.save_section.assert_not_called()


def test_course_not_found(admin, model):

    model.get_course_by_code.return_value = None

    response = admin.get("/admin/courses/UNKNOWN/edit")

    assert response.status_code == 404


def test_admin_invalid_csrf(admin, model):

    admin.get("/admin/courses/add")

    response = admin.post(
        "/admin/courses/add",
        data=course_form("invalid-token")
    )

    assert response.status_code == 403

    model.add_course.assert_not_called()


def test_guest_access(client):

    response = client.get("/admin/courses")

    assert response.status_code == 403


def test_logout_flow(admin):

    response = admin.get("/logout")

    assert response.status_code == 302

    response = admin.get("/admin/dashboard")

    assert response.status_code == 302