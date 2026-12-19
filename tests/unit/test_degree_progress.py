
import pytest

from unittest.mock import Mock, patch

from src.app import app

from src.services.degree_progress import (
    calculate_credit_progress,
    get_degree_progress,
    get_missing_chain
)


def make_rule(code):

    return Mock(
        requiredCourseCode=code,
        title=code,
        minimumGrade="D",
        ruleType="Prerequisite",
        groupNo=1
    )


def make_course(code):

    return {
        "code": code,
        "title": code,
        "creditHours": 3
    }


def make_student():

    return {
        "studentNO": "1001",
        "programName": "Software Engineering",
        "earnedCredits": 30,
        "requiredCredits": 120
    }


def test_credit_progress():

    result = calculate_credit_progress(30, 120)

    assert result["earned"] == 30
    assert result["remaining"] == 90
    assert result["percentage"] == 25


def test_completed_degree():

    result = calculate_credit_progress(120, 120)

    assert result["percentage"] == 100
    assert result["remaining"] == 0


def test_course_statuses():

    courses = [
        make_course("CSAI101"),
        make_course("CSAI201"),
        make_course("CSAI203"),
        make_course("CSAI301")
    ]

    completed = [
        {"courseCode": "CSAI101", "grade": "B", "isLatest": True}
    ]

    current = ["CSAI201"]

    rules = {
        "CSAI101": [],
        "CSAI201": [],
        "CSAI203": [make_rule("CSAI101")],
        "CSAI301": [make_rule("CSAI205")]
    }

    result = get_degree_progress(
        make_student(), courses, completed, current, rules
    )

    assert result["courses"][0]["status"] == "Completed"
    assert result["courses"][1]["status"] == "In Progress"
    assert result["courses"][2]["status"] == "Eligible"
    assert result["courses"][3]["status"] == "Locked"


def test_missing_chain():

    rules = {
        "CSAI301": [make_rule("CSAI201")],
        "CSAI201": [make_rule("CSAI101")],
        "CSAI101": []
    }

    result = get_missing_chain(
        "CSAI301", rules["CSAI301"], rules, [], []
    )

    assert result == ["CSAI201", "CSAI101"]


def test_login_required():

    app.config["TESTING"] = True

    client = app.test_client()

    response = client.get("/student/progress")

    assert response.status_code == 403


@patch("src.repositories.academic_repository.profile_model.get_student_profile")
def test_credit_progress_page(mock_profile):

    app.config["TESTING"] = True

    mock_profile.return_value = make_student()

    client = app.test_client()

    with client.session_transaction() as session:

        session["userID"] = 1
        session["role"] = "Student"

    with patch.dict(app.config, {"DEGREE_PROGRESS_PROVIDER": None}):

        response = client.get("/student/progress")

    assert response.status_code == 200
    assert b"Degree Progress" in response.data
    assert b"Software Engineering" in response.data
    assert b"25.0%" in response.data


@patch("src.repositories.academic_repository.profile_model.get_completed_courses")
@patch("src.repositories.academic_repository.profile_model.get_student_profile")
def test_program_courses_page(mock_profile, mock_completed):

    app.config["TESTING"] = True

    mock_profile.return_value = make_student()

    mock_completed.return_value = []

    provider = Mock(
        return_value=(
            [make_course("CSAI201")],
            [],
            {"CSAI201": [make_rule("CSAI101")]}
        )
    )

    client = app.test_client()

    with client.session_transaction() as session:

        session["userID"] = 1
        session["role"] = "Student"

    with patch.dict(app.config, {"DEGREE_PROGRESS_PROVIDER": provider}):

        response = client.get("/student/progress")

    assert response.status_code == 200
    assert b"Locked" in response.data
    assert b"CSAI101" in response.data


def test_progress_missing_user_id():
    client = app.test_client()

    with client.session_transaction() as session:
        session["role"] = "Student"

    response = client.get("/student/progress")

    assert response.status_code == 403


def test_progress_missing_profile():
    repository = Mock()
    repository.get_student_profile.return_value = None

    client = app.test_client()

    with client.session_transaction() as session:
        session["role"] = "Student"
        session["userID"] = 1

    with patch.dict(app.config, {
        "ACADEMIC_REPOSITORY": repository
    }):
        response = client.get("/student/progress")

    assert response.status_code == 200
    assert b"Student profile is unavailable." in response.data


def test_progress_provider_failure():
    repository = Mock()
    repository.get_student_profile.return_value = make_student()

    provider = Mock(side_effect=RuntimeError("Unavailable"))

    client = app.test_client()

    with client.session_transaction() as session:
        session["role"] = "Student"
        session["userID"] = 1

    with patch.dict(app.config, {
        "ACADEMIC_REPOSITORY": repository,
        "DEGREE_PROGRESS_PROVIDER": provider
    }):
        response = client.get("/student/progress")

    assert response.status_code == 200
    assert b"Degree progress data is currently unavailable." in response.data
    assert b"25.0%" in response.data
