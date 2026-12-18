import pytest

from unittest.mock import Mock, patch
from src.app import app


class MemoryFavorites:

    def __init__(self):

        self.courses = {}

    def list_favorites(self, student_id):

        return self.courses.get(student_id, [])

    def add_favorite(self, student_id, code):

        if student_id not in self.courses:

            self.courses[student_id] = []

        self.courses[student_id].append({
            "code": code,
            "title": "Software Engineering",
            "creditHours": 3
        })

        return True, "Course added."

    def remove_favorite(self, student_id, code):

        for course in self.courses[student_id]:

            if course["code"] == code:

                self.courses[student_id].remove(course)

                break

        return True, "Course removed."


@pytest.fixture
def setup():

    app.config["TESTING"] = True

    favorites = MemoryFavorites()

    academic = Mock()

    academic.get_student_profile.side_effect = (
        lambda user_id: {"studentNO": str(user_id)}
    )

    academic.get_course_details.return_value = (
        Mock(CourseStatus="Active"),
        [],
        [],
        None
    )

    with patch.dict(app.config, {
        "FAVORITES_REPOSITORY": favorites,
        "ACADEMIC_REPOSITORY": academic
    }):

        yield favorites


def login_student(user_id):

    client = app.test_client()

    with patch(
        "controllers.auth_controller.authenticate_user",
        return_value=(
            {
                "userID": user_id,
                "fullName": "Test Student",
                "role": "Student"
            },
            None
        )
    ):

        response = client.post(
            "/login",
            data={
                "identifier": "student",
                "password": "password"
            },
            follow_redirects=True
        )

    assert response.status_code == 200
    assert b"Student Dashboard" in response.data

    return client


def get_token(client):

    response = client.get("/student/favorites")

    assert response.status_code == 200

    with client.session_transaction() as session:

        return session["favorites_csrf"]


def test_favorites_flow(setup):

    client = login_student(1)

    token = get_token(client)

    form = {
        "action": "add",
        "course_code": "CSAI203",
        "csrf_token": token
    }

    response = client.post(
        "/student/favorites",
        data=form,
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"CSAI203" in response.data
    assert b"Course added." in response.data

    response = client.post(
        "/student/favorites",
        data=form,
        follow_redirects=True
    )

    assert b"Course is already in favorites." in response.data

    assert len(setup.list_favorites("1")) == 1

    form["action"] = "remove"

    response = client.post(
        "/student/favorites",
        data=form,
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Course removed." in response.data
    assert setup.list_favorites("1") == []

    response = client.get("/logout")

    assert response.status_code == 302

    response = client.get("/student/favorites")

    assert response.status_code == 403


def test_student_isolation(setup):

    first_student = login_student(1)

    token = get_token(first_student)

    first_student.post(
        "/student/favorites",
        data={
            "action": "add",
            "course_code": "CSAI203",
            "csrf_token": token
        }
    )

    second_student = login_student(2)

    response = second_student.get("/student/favorites")

    assert response.status_code == 200

    assert b"CSAI203" not in response.data

    assert len(setup.list_favorites("1")) == 1

    assert setup.list_favorites("2") == []