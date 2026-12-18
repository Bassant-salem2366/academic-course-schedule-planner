import pytest

from src.app import app


@pytest.fixture
def client():

    app.config["TESTING"] = True

    return app.test_client()


def login_as(client, role):

    with client.session_transaction() as session:

        session["userID"] = 1
        session["role"] = role
        session["fullName"] = "Test User"


def test_student_dashboard(client):

    login_as(client, "Student")

    response = client.get("/student/dashboard")

    assert response.status_code == 200

    assert b"Student Dashboard" in response.data
    assert b"Degree Progress" in response.data
    assert b"Waitlist" in response.data
    assert b"Timetable" in response.data

    assert b"/admin/users" not in response.data


def test_admin_dashboard(client):

    login_as(client, "Administrator")

    response = client.get("/admin/dashboard")

    assert response.status_code == 200

    assert b"Admin Dashboard" in response.data
    assert b"Manage Users" in response.data
    assert b"Manage Courses" in response.data
    assert b"Semester Settings" in response.data

    assert b"/student/waitlist" not in response.data


def test_guest_student_dashboard(client):

    response = client.get("/student/dashboard")

    assert response.status_code == 302


def test_guest_admin_dashboard(client):

    response = client.get("/admin/dashboard")

    assert response.status_code == 302


def test_student_admin_dashboard(client):

    login_as(client, "Student")

    response = client.get("/admin/dashboard")

    assert response.status_code == 302


def test_admin_student_dashboard(client):

    login_as(client, "Administrator")

    response = client.get("/student/dashboard")

    assert response.status_code == 302


def test_faq_page(client):

    response = client.get("/faq")

    assert response.status_code == 200

    assert b"Frequently Asked Questions" in response.data
    assert b"prerequisites" in response.data
    assert b"timetable" in response.data


def test_student_navigation(client):

    login_as(client, "Student")

    response = client.get("/faq")

    assert response.status_code == 200

    assert b"/student/dashboard" in response.data
    assert b"/student/progress" in response.data
    assert b"/student/waitlist" in response.data

    assert b"/admin/users" not in response.data
