from unittest.mock import Mock, patch
from src.app import app
from src.repositories.academic_repository import AcademicRepository
from src.repositories.academic_repository import AcademicDataRepository


@patch("src.repositories.academic_repository.course.get_catalog")
def test_catalog_repository(mock_catalog):

    mock_catalog.return_value = ("Spring 2027", [])

    repository = AcademicDataRepository()

    result = repository.get_catalog("CSAI")

    assert result == ("Spring 2027", [])

    mock_catalog.assert_called_once_with("CSAI")


@patch("src.repositories.academic_repository.course.get_course_details")
def test_course_repository(mock_details):

    mock_details.return_value = (None, [], [], None)

    repository = AcademicDataRepository()

    result = repository.get_course_details("CSAI203")

    assert result == (None, [], [], None)

    mock_details.assert_called_once_with("CSAI203")


@patch("src.repositories.academic_repository.profile_model.get_student_profile")
def test_profile_repository(mock_profile):

    mock_profile.return_value = {"studentNO": "1001"}

    repository = AcademicDataRepository()

    result = repository.get_student_profile(1)

    assert result["studentNO"] == "1001"

    mock_profile.assert_called_once_with(1)


@patch("src.repositories.academic_repository.profile_model.get_completed_courses")
def test_completed_courses_repository(mock_courses):

    mock_courses.return_value = [
        {"courseCode": "CSAI101", "grade": "B"}
    ]

    repository = AcademicDataRepository()

    result = repository.get_completed_courses("1001")

    assert result[0]["courseCode"] == "CSAI101"

    mock_courses.assert_called_once_with("1001")


def test_mock_catalog_repository():

    repository = Mock(spec=AcademicRepository)

    repository.get_catalog.return_value = (
        "Spring 2027", []
    )

    client = app.test_client()

    with patch.dict(app.config, {
        "ACADEMIC_REPOSITORY": repository
    }):

        response = client.get("/courses?q=CSAI")

    assert response.status_code == 200

    repository.get_catalog.assert_called_once_with("CSAI")


def test_mock_course_repository():

    repository = Mock(spec=AcademicRepository)

    repository.get_course_details.return_value = (
        None, [], [], None
    )

    client = app.test_client()

    with patch.dict(app.config, {
        "ACADEMIC_REPOSITORY": repository
    }):

        response = client.get("/courses/CSAI203")

    assert response.status_code == 404

    repository.get_course_details.assert_called_once_with("CSAI203")


def test_mock_progress_repository():

    repository = Mock(spec=AcademicRepository)

    repository.get_student_profile.return_value = {
        "studentNO": "1001",
        "programName": "Software Engineering",
        "earnedCredits": 30,
        "requiredCredits": 120
    }

    client = app.test_client()

    with client.session_transaction() as session:

        session["userID"] = 1
        session["role"] = "Student"

    with patch.dict(app.config, {
        "ACADEMIC_REPOSITORY": repository,
        "DEGREE_PROGRESS_PROVIDER": None
    }):

        response = client.get("/student/progress")

    assert response.status_code == 200

    assert b"25.0%" in response.data

    repository.get_student_profile.assert_called_once_with(1)


def test_registered_blueprints():

    blueprints = [
        "auth",
        "home",
        "course",
        "admin_course",
        "profile",
        "gpa",
        "admin_user",
        "timetable",
        "progress",
        "waitlist",
        "semester",
        "export"
    ]

    for name in blueprints:

        assert name in app.blueprints