
import pytest
from unittest.mock import Mock, patch
from src.app import app, create_app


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


@pytest.fixture
def isolated_course_client():

    test_app = create_app("testing")

    repository = Mock()

    repository.get_course_details.return_value = (
        make_course(),
        [make_rule()],
        [],
        "Spring 2027"
    )

    repository.get_student_profile.return_value = {
        "studentNO": "1001"
    }

    repository.get_completed_courses.return_value = []

    test_app.config["ACADEMIC_REPOSITORY"] = repository

    client = test_app.test_client()

    with client.session_transaction() as session:
        session["role"] = "Student"
        session["userID"] = 1

    return client, repository


def test_archived_course(isolated_course_client):

    client, repository = isolated_course_client

    course = make_course()
    course.CourseStatus = "Archived"

    repository.get_course_details.return_value = (
        course, [], [], "Spring 2027"
    )

    response = client.get("/courses/CSAI201")

    assert response.status_code == 200
    assert b"This course has been archived." in response.data


def test_corequisite_pending(isolated_course_client):

    client, repository = isolated_course_client

    rule = make_rule()
    rule.ruleType = "Corequisite"
    rule.minimumGrade = None

    repository.get_course_details.return_value = (
        make_course(), [rule], [], "Spring 2027"
    )

    response = client.get("/courses/CSAI201")

    assert response.status_code == 200
    assert b"Corequisite schedule check is pending." in response.data


def test_missing_student_profile(isolated_course_client):

    client, repository = isolated_course_client

    repository.get_student_profile.return_value = None

    response = client.get("/courses/CSAI201")

    assert response.status_code == 200
    assert b"Student profile is unavailable." in response.data


def test_eligibility_service_failure(isolated_course_client):

    client, repository = isolated_course_client

    repository.get_student_profile.side_effect = RuntimeError(
        "Service unavailable"
    )

    response = client.get("/courses/CSAI201")

    assert response.status_code == 200
    assert b"Eligibility check is currently unavailable." in response.data


@patch("src.controllers.course_controller.AcademicDataRepository")
def test_catalog_default_repository(mock_repository):

    test_app = create_app("testing")

    mock_repository.return_value.get_catalog.return_value = (
        "Spring 2027", []
    )

    with test_app.test_client() as client:

        response = client.get("/courses?q=CSAI")

        assert response.status_code == 200

    mock_repository.return_value.get_catalog.assert_called_once_with(
        "CSAI"
    )