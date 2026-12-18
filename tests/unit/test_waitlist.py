
import pytest
from unittest.mock import Mock, patch
from src.app import app, create_app


@pytest.fixture
def client():

    app.config["TESTING"] = True

    client = app.test_client()

    with client.session_transaction() as session:

        session["userID"] = 1
        session["role"] = "Student"
        session["waitlist_csrf"] = "test-token"

    return client


def test_guest_forbidden():

    client = app.test_client()

    response = client.get("/student/waitlist")

    assert response.status_code == 403


def test_waitlist_unavailable(client):

    with patch.dict(app.config, {
        "WAITLIST_LIST_PROVIDER": None,
        "WAITLIST_JOIN_PROVIDER": None
    }):

        response = client.get("/student/waitlist?section=201")

    assert response.status_code == 200
    assert b"Waitlist data is currently unavailable." in response.data


@patch("src.controllers.waitlist_controller.get_student_profile")
def test_waitlist_requests(mock_profile, client):

    mock_profile.return_value = {"studentNO": "1001"}

    provider = Mock(return_value=[
        {
            "courseCode": "CSAI201",
            "title": "Data Structures",
            "sectionNo": 201,
            "position": 3,
            "status": "Waiting"
        }
    ])

    with patch.dict(app.config, {
        "WAITLIST_LIST_PROVIDER": provider
    }):

        response = client.get("/student/waitlist")

    assert response.status_code == 200
    assert b"CSAI201" in response.data
    assert b"Waiting" in response.data

    provider.assert_called_once_with("1001")


@patch("src.controllers.waitlist_controller.get_student_profile")
def test_join_waitlist(mock_profile, client):

    mock_profile.return_value = {"studentNO": "1001"}

    provider = Mock(return_value=(True, "Joined waitlist"))

    with patch.dict(app.config, {
        "WAITLIST_JOIN_PROVIDER": provider
    }):

        response = client.post(
            "/student/waitlist",
            data={
                "section_no": 201,
                "csrf_token": "test-token"
            }
        )

    assert response.status_code == 302

    provider.assert_called_once_with("1001", 201)


def test_invalid_csrf(client):

    provider = Mock()

    with patch.dict(app.config, {
        "WAITLIST_JOIN_PROVIDER": provider
    }):

        response = client.post(
            "/student/waitlist",
            data={
                "section_no": 201,
                "csrf_token": "wrong-token"
            }
        )

    assert response.status_code == 403

    provider.assert_not_called()


def test_invalid_section(client):

    response = client.post(
        "/student/waitlist",
        data={
            "section_no": -1,
            "csrf_token": "test-token"
        }
    )

    assert response.status_code == 400


@pytest.fixture
def isolated_waitlist_client():

    test_app = create_app("testing")

    client = test_app.test_client()

    with client.session_transaction() as session:
        session["role"] = "Student"
        session["userID"] = 1
        session["waitlist_csrf"] = "test-token"

    return test_app, client


def test_waitlist_missing_user_id():

    client = create_app("testing").test_client()

    with client.session_transaction() as session:
        session["role"] = "Student"

    response = client.get("/student/waitlist")

    assert response.status_code == 403


def test_waitlist_csrf_generation():

    client = create_app("testing").test_client()

    with client.session_transaction() as session:
        session["role"] = "Student"
        session["userID"] = 1

    response = client.get("/student/waitlist")

    assert response.status_code == 200

    with client.session_transaction() as session:
        assert session.get("waitlist_csrf")


def test_join_provider_unavailable(isolated_waitlist_client):

    test_app, client = isolated_waitlist_client

    response = client.post(
        "/student/waitlist",
        data={
            "section_no": 201,
            "csrf_token": "test-token"
        },
        follow_redirects=True
    )

    assert b"Waitlist service is unavailable." in response.data


@patch("src.controllers.waitlist_controller.get_student_profile")
def test_join_missing_profile(mock_profile, isolated_waitlist_client):

    test_app, client = isolated_waitlist_client

    mock_profile.return_value = None

    provider = Mock()
    test_app.config["WAITLIST_JOIN_PROVIDER"] = provider

    response = client.post(
        "/student/waitlist",
        data={
            "section_no": 201,
            "csrf_token": "test-token"
        },
        follow_redirects=True
    )

    assert b"Student profile is unavailable." in response.data
    provider.assert_not_called()


@patch("src.controllers.waitlist_controller.get_student_profile")
def test_join_rejected(mock_profile, isolated_waitlist_client):

    test_app, client = isolated_waitlist_client

    mock_profile.return_value = {"studentNO": "1001"}

    test_app.config["WAITLIST_JOIN_PROVIDER"] = Mock(
        return_value=(False, "Request rejected")
    )

    response = client.post(
        "/student/waitlist",
        data={
            "section_no": 201,
            "csrf_token": "test-token"
        },
        follow_redirects=True
    )

    assert b"Request rejected" in response.data


@patch("src.controllers.waitlist_controller.get_student_profile")
def test_join_service_failure(mock_profile, isolated_waitlist_client):

    test_app, client = isolated_waitlist_client

    mock_profile.return_value = {"studentNO": "1001"}

    test_app.config["WAITLIST_JOIN_PROVIDER"] = Mock(
        side_effect=RuntimeError("Service failure")
    )

    response = client.post(
        "/student/waitlist",
        data={
            "section_no": 201,
            "csrf_token": "test-token"
        },
        follow_redirects=True
    )

    assert b"Could not join waitlist." in response.data


@patch("src.controllers.waitlist_controller.get_student_profile")
def test_list_missing_profile(mock_profile, isolated_waitlist_client):

    test_app, client = isolated_waitlist_client

    mock_profile.return_value = None

    provider = Mock()
    test_app.config["WAITLIST_LIST_PROVIDER"] = provider

    response = client.get("/student/waitlist")

    assert b"Student profile is unavailable." in response.data
    provider.assert_not_called()


@patch("src.controllers.waitlist_controller.get_student_profile")
def test_list_service_failure(mock_profile, isolated_waitlist_client):

    test_app, client = isolated_waitlist_client

    mock_profile.return_value = {"studentNO": "1001"}

    test_app.config["WAITLIST_LIST_PROVIDER"] = Mock(
        side_effect=RuntimeError("Service failure")
    )

    response = client.get("/student/waitlist")

    assert b"Could not load waitlist data." in response.data