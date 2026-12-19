
import pytest

from unittest.mock import Mock, patch
from src.app import app, create_app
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
@pytest.fixture
def isolated_semester_client():

    test_app = create_app("testing")

    client = test_app.test_client()

    with client.session_transaction() as session:
        session["role"] = "Administrator"
        session["userID"] = 1
        session["semester_csrf"] = "test-token"

    with patch(
        "src.controllers.semester_controller.get_semesters"
    ) as semesters:

        semesters.return_value = [
            Mock(semesterID=1, name="Spring 2027")
        ]

        yield test_app, client


def test_admin_missing_user_id():

    client = create_app("testing").test_client()

    with client.session_transaction() as session:
        session["role"] = "Administrator"

    response = client.get("/admin/semesters")

    assert response.status_code == 403


@patch("src.controllers.semester_controller.get_semesters")
def test_semester_csrf_generation(mock_semesters):

    mock_semesters.return_value = []

    client = create_app("testing").test_client()

    with client.session_transaction() as session:
        session["role"] = "Administrator"
        session["userID"] = 1

    response = client.get("/admin/semesters")

    assert response.status_code == 200

    with client.session_transaction() as session:
        assert session.get("semester_csrf")


def test_invalid_semester_id(isolated_semester_client):

    test_app, client = isolated_semester_client

    response = client.post(
        "/admin/semesters",
        data={
            "semester_id": -1,
            "csrf_token": "test-token"
        }
    )

    assert response.status_code == 400


def test_invalid_settings_submission(isolated_semester_client):

    test_app, client = isolated_semester_client

    form = make_settings()

    form.update({
        "semester_id": "1",
        "csrf_token": "test-token",
        "minCredits": "20"
    })

    _, error = validate_semester_settings(form)

    response = client.post(
        "/admin/semesters",
        data=form,
        follow_redirects=True
    )

    assert error.encode() in response.data


@pytest.mark.parametrize(
    "semester_id, provider, expected_message",
    [
        (99, None, "Invalid semester."),
        (
            1,
            None,
            "Semester settings are not available yet."
        ),
        (
            1,
            Mock(return_value=None),
            "No settings found for this semester."
        ),
        (
            1,
            Mock(side_effect=RuntimeError("Service failure")),
            "Semester data is currently unavailable."
        )
    ]
)
def test_semester_loading_errors(
    isolated_semester_client,
    semester_id,
    provider,
    expected_message
):

    test_app, client = isolated_semester_client

    test_app.config["SEMESTER_SETTINGS_GET_PROVIDER"] = provider

    response = client.get(
        f"/admin/semesters?semester_id={semester_id}"
    )

    assert response.status_code == 200
    assert expected_message.encode() in response.data


@pytest.mark.parametrize(
    "provider, expected_message",
    [
        (
            None,
            "Semester settings service is unavailable."
        ),
        (
            Mock(return_value=(False, "Settings rejected")),
            "Settings rejected"
        ),
        (
            Mock(side_effect=RuntimeError("Save failed")),
            "Could not save settings."
        )
    ]
)
def test_semester_save_errors(
    isolated_semester_client,
    provider,
    expected_message
):

    test_app, client = isolated_semester_client

    test_app.config["SEMESTER_SETTINGS_GET_PROVIDER"] = Mock(
        return_value=None
    )

    test_app.config["SEMESTER_SETTINGS_SAVE_PROVIDER"] = provider

    form = make_settings()

    form.update({
        "semester_id": "1",
        "csrf_token": "test-token"
    })

    response = client.post(
        "/admin/semesters",
        data=form,
        follow_redirects=True
    )

    assert expected_message.encode() in response.data

def test_injected_semester_repository():
    repository = Mock()
    repository.get_semesters.return_value = [
        Mock(semesterID=1, name="Spring 2027")
    ]

    test_app = create_app("testing", service_overrides={
        "ADMIN_COURSE_REPOSITORY": repository
    })

    client = test_app.test_client()

    with client.session_transaction() as session:
        session["role"] = "Administrator"
        session["userID"] = 1

    response = client.get("/admin/semesters")

    assert response.status_code == 200
    assert b"Spring 2027" in response.data
    repository.get_semesters.assert_called_once()
