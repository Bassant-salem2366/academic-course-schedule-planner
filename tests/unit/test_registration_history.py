from unittest.mock import Mock, patch

from src.app import create_app


def make_client(repository):
    app = create_app(
        "testing",
        service_overrides={
            "ENROLLMENT_REPOSITORY": repository,
        },
    )
    client = app.test_client()

    with client.session_transaction() as session:
        session["role"] = "Student"
        session["userID"] = 1

    return client


def test_guest_cannot_access_history():
    app = create_app("testing")

    response = app.test_client().get(
        "/student/registration-history"
    )

    assert response.status_code == 403


def test_student_views_own_registration_history():
    repository = Mock()

    repository.get_registration_history.return_value = [
        {
            "section_id": "201",
            "course_code": "CSAI203",
            "course_name": "Software Engineering",
            "credits": 3,
            "status": "CONFIRMED",
        },
    ]

    client = make_client(repository)

    with patch(
        "controllers.timetable_controller.get_student_profile",
        return_value={"studentNO": 1001},
    ):
        response = client.get(
            "/student/registration-history?student_id=9999"
        )

    assert response.status_code == 200
    assert b"CSAI203" in response.data
    assert b"CONFIRMED" in response.data

    repository.get_registration_history.assert_called_once_with(
        "1001"
    )


def test_empty_registration_history():
    repository = Mock()
    repository.get_registration_history.return_value = []

    client = make_client(repository)

    with patch(
        "controllers.timetable_controller.get_student_profile",
        return_value={"studentNO": 1001},
    ):
        response = client.get("/student/registration-history")

    assert response.status_code == 200
    assert b"No registration records available." in response.data


def test_registration_history_service_failure():
    repository = Mock()
    repository.get_registration_history.side_effect = RuntimeError(
        "Data unavailable"
    )

    client = make_client(repository)

    with patch(
        "controllers.timetable_controller.get_student_profile",
        return_value={"studentNO": 1001},
    ):
        response = client.get("/student/registration-history")

    assert response.status_code == 200
    assert b"Registration history is currently unavailable." in response.data
