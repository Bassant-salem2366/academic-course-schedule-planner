
import pytest

from unittest.mock import Mock, patch
from src.app import app


@pytest.fixture
def client():

    app.config["TESTING"] = True

    return app.test_client()


def make_course():

    return Mock(
        code="CSAI201",
        title="Data Structures",
        department="CSAI",
        creditHours=3,
        description="Data Structures Course",
        CourseStatus="Active"
    )


def make_rule():

    return Mock(
        requiredCourseCode="CSAI101",
        title="Introduction to Programming",
        minimumGrade="D",
        ruleType="Prerequisite",
        groupNo=1
    )


@patch("src.repositories.academic_repository.course.get_course_details")
def test_course_not_found(mock_details, client):

    mock_details.return_value = (None, [], [], None)

    response = client.get("/courses/UNKNOWN")

    assert response.status_code == 404


@patch("src.repositories.academic_repository.course.get_course_details")
def test_guest_course_details(mock_details, client):

    mock_details.return_value = (
        make_course(), [make_rule()], [], "Spring 2027"
    )

    response = client.get("/courses/CSAI201")

    assert response.status_code == 200
    assert b"Log in as a student" in response.data


@patch("src.repositories.academic_repository.profile_model.get_completed_courses")
@patch("src.repositories.academic_repository.profile_model.get_student_profile")
@patch("src.repositories.academic_repository.course.get_course_details")
def test_eligible_student(mock_details, mock_profile,
                          mock_completed, client):

    mock_details.return_value = (
        make_course(), [make_rule()], [], "Spring 2027"
    )

    mock_profile.return_value = {"studentNO": "1001"}

    mock_completed.return_value = [
        {"courseCode": "CSAI101", "grade": "B", "isLatest": True}
    ]

    with client.session_transaction() as session:

        session["userID"] = 1
        session["role"] = "Student"

    response = client.get("/courses/CSAI201")

    assert response.status_code == 200
    assert b"You meet the academic requirements." in response.data


@patch("src.repositories.academic_repository.profile_model.get_completed_courses")
@patch("src.repositories.academic_repository.profile_model.get_student_profile")
@patch("src.repositories.academic_repository.course.get_course_details")
def test_ineligible_student(mock_details, mock_profile,
                            mock_completed, client):

    mock_details.return_value = (
        make_course(), [make_rule()], [], "Spring 2027"
    )

    mock_profile.return_value = {"studentNO": "1001"}
    mock_completed.return_value = []

    with client.session_transaction() as session:

        session["userID"] = 1
        session["role"] = "Student"

    response = client.get("/courses/CSAI201")

    assert response.status_code == 200
    assert b"Not Eligible" in response.data
    assert b"Missing" in response.data
