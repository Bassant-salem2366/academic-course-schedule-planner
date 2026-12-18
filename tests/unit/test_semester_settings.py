
import pytest

from unittest.mock import Mock, patch

from src.app import app
from src.services.semester_settings import validate_semester_settings


def make_settings():

    return {
        "startDate": "2027-02-07",
        "endDate": "2027-06-15",
        "dropDeadline": "2027-03-01",
        "registrationStart": "2027-01-20",
        "registrationEnd": "2027-02-05",
        "minCredits": "12",
        "maxCredits": "18"
    }


@pytest.fixture
def client():

    app.config["TESTING"] = True

    client = app.test_client()

    with client.session_transaction() as session:

        session["userID"] = 1
        session["role"] = "Administrator"
        session["semester_csrf"] = "test-token"

    return client


def test_valid_settings():

    settings, error = validate_semester_settings(make_settings())

    assert error is None
    assert settings["minCredits"] == 12
    assert settings["maxCredits"] == 18


def test_invalid_semester_dates():

    form = make_settings()
    form["endDate"] = "2027-01-01"

    settings, error = validate_semester_settings(form)

    assert settings is None
    assert error is not None


def test_invalid_drop_deadline():

    form = make_settings()
    form["dropDeadline"] = "2027-07-01"

    settings, error = validate_semester_settings(form)

    assert settings is None
    assert error is not None


def test_invalid_registration_window():

    form = make_settings()
    form["registrationEnd"] = "2027-01-01"

    settings, error = validate_semester_settings(form)

    assert settings is None
    assert error is not None


def test_invalid_credit_limits():

    form = make_settings()
    form["minCredits"] = "20"

    settings, error = validate_semester_settings(form)

    assert settings is None
    assert error is not None


def test_student_forbidden():

    client = app.test_client()

    with client.session_transaction() as session:

        session["userID"] = 2
        session["role"] = "Student"

    response = client.get("/admin/semesters")

    assert response.status_code == 403


@patch("src.controllers.semester_controller.get_semesters")
def test_semester_settings_page(mock_semesters, client):

    mock_semesters.return_value = [
        Mock(semesterID=1, name="Spring 2027")
    ]

    settings, error = validate_semester_settings(make_settings())

    provider = Mock(return_value=settings)

    with patch.dict(app.config, {
        "SEMESTER_SETTINGS_GET_PROVIDER": provider,
        "SEMESTER_SETTINGS_SAVE_PROVIDER": Mock()
    }):

        response = client.get("/admin/semesters?semester_id=1")

    assert response.status_code == 200
    assert b"Spring 2027" in response.data
    assert b"Credit Hour Limits" in response.data

    provider.assert_called_once_with(1)


def test_save_settings(client):

    form = make_settings()

    form["semester_id"] = "1"
    form["csrf_token"] = "test-token"

    settings, error = validate_semester_settings(form)

    provider = Mock(return_value=(True, "Settings saved"))

    with patch.dict(app.config, {
        "SEMESTER_SETTINGS_GET_PROVIDER": Mock(),
        "SEMESTER_SETTINGS_SAVE_PROVIDER": provider
    }):

        response = client.post("/admin/semesters", data=form)

    assert response.status_code == 302

    provider.assert_called_once_with(1, settings)


def test_invalid_csrf(client):

    response = client.post(
        "/admin/semesters",
        data={"csrf_token": "wrong-token"}
    )

    assert response.status_code == 403
