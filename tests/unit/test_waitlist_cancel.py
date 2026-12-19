from unittest.mock import Mock, patch

from src.app import create_app
from src.repositories.registration_repositories import SqlWaitlistRepository


def make_client(cancel_provider):
    app = create_app(
        "testing",
        service_overrides={
            "WAITLIST_CANCEL_PROVIDER": cancel_provider,
            "WAITLIST_LIST_PROVIDER": Mock(return_value=[]),
        },
    )
    client = app.test_client()

    with client.session_transaction() as session:
        session["role"] = "Student"
        session["userID"] = 1
        session["waitlist_csrf"] = "test-token"

    return app, client


def test_cancel_waitlist_request():
    provider = Mock(return_value={
        "success": True,
        "message": "Request cancelled.",
    })

    app, client = make_client(provider)

    with patch(
        "src.controllers.waitlist_controller.get_student_profile",
        return_value={"studentNO": 1001},
    ):
        response = client.post(
            "/student/waitlist",
            data={
                "action": "cancel",
                "section_no": 201,
                "csrf_token": "test-token",
                "studentNO": 9999,
            },
        )

    assert response.status_code == 302
    provider.assert_called_once_with(1001, 201)


def test_cancel_rejects_invalid_csrf():
    provider = Mock()
    app, client = make_client(provider)

    response = client.post(
        "/student/waitlist",
        data={
            "action": "cancel",
            "section_no": 201,
            "csrf_token": "invalid-token",
        },
    )

    assert response.status_code == 403
    provider.assert_not_called()


def test_waiting_entry_shows_cancel_button():
    app, client = make_client(Mock())

    app.config["WAITLIST_LIST_PROVIDER"] = Mock(return_value=[
        {
            "courseCode": "CSAI203",
            "title": "Software Engineering",
            "sectionNo": 201,
            "position": 2,
            "status": "Waiting",
        }
    ])

    with patch(
        "src.controllers.waitlist_controller.get_student_profile",
        return_value={"studentNO": 1001},
    ):
        response = client.get("/student/waitlist")

    assert response.status_code == 200
    assert b"Cancel Request" in response.data


def test_cancel_repository_limits_update_to_owner():
    conn = Mock()
    cursor = conn.cursor.return_value
    cursor.rowcount = 1

    with patch(
        "src.repositories.registration_repositories.get_connection",
        return_value=conn,
    ):
        result = SqlWaitlistRepository().cancel_request(1001, 201)

    assert result["success"] is True

    query, parameters = cursor.execute.call_args.args

    assert "dbo.WaitlistEntries" in query
    assert "studentNO = ?" in query
    assert "sectionNo = ?" in query
    assert parameters == (1001, 201)

    conn.commit.assert_called_once()
    conn.close.assert_called_once()
