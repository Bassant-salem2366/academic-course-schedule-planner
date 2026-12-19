import json
import os
import sys
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "src")))

from src.app import create_app
from src.services.auth_tokens import generate_token
from src.services.email_adapter import InMemoryEmailAdapter
from services.gpa_scenarios import SqlGpaScenarioRepository  # type: ignore
from models import user_model  # type: ignore


def _fake_conn(fetchone_value=None, fetchall_value=None):
    cur = MagicMock()
    cur.fetchone.return_value = fetchone_value
    cur.fetchall.return_value = fetchall_value or []
    conn = MagicMock()
    conn.cursor.return_value = cur
    return conn, cur



def test_login_page_contains_recovery_links():
    app = create_app("testing")
    resp = app.test_client().get("/login")
    assert resp.status_code == 200
    assert b"/forgot-password" in resp.data
    assert b"/activate" in resp.data



def test_pending_account_is_blocked_from_login():
    conn, _ = _fake_conn(
        fetchone_value=(202509999, "Pending User", "pending@zewailcity.edu.eg", "hash", "Student", "Pending", 0, None)
    )
    with patch("models.user_model.ensure_seed_users"), \
         patch("models.user_model.get_connection", return_value=conn):
        user, err = user_model.authenticate_user("pending@zewailcity.edu.eg", "Password123!")
    assert user is None
    assert err is not None
    assert "not activated" in err.lower()



def test_activation_request_uses_injected_adapter_and_never_leaks_link_on_success():
    app = create_app("testing")
    adapter = InMemoryEmailAdapter(should_succeed=True)
    app.config["EMAIL_ADAPTER"] = adapter

    pending_user = {"userID": 202501111, "fullName": "Test User", "universityEmail": "t@zewailcity.edu.eg", "accountStatus": "Pending"}
    with patch("controllers.account_recovery_controller._find_user_by_email", return_value=pending_user):
        resp = app.test_client().post("/activate", data={"email": "t@zewailcity.edu.eg"})

    assert resp.status_code == 200
    assert len(adapter.sent_messages) == 1
    assert b"/activate/" not in resp.data


def test_activation_request_does_not_leak_link_when_email_fails():
    app = create_app("testing")
    app.config["EMAIL_ADAPTER"] = InMemoryEmailAdapter(should_succeed=False)

    pending_user = {"userID": 202501111, "fullName": "Test User", "universityEmail": "t@zewailcity.edu.eg", "accountStatus": "Pending"}
    with patch("controllers.account_recovery_controller._find_user_by_email", return_value=pending_user):
        resp = app.test_client().post("/activate", data={"email": "t@zewailcity.edu.eg"})

    assert resp.status_code == 200
    assert b"Unable to send activation email" in resp.data
    assert b"/activate/" not in resp.data


def test_confirm_activation_valid_and_invalid_token():
    app = create_app("testing")
    conn, cur = _fake_conn()
    valid_token = generate_token(app.secret_key, 202501111, "t@zewailcity.edu.eg", purpose="activation")

    with patch("src.repositories.account_recovery_repository.get_connection", return_value=conn):
        ok_resp = app.test_client().get(f"/activate/{valid_token}")
    assert ok_resp.status_code == 200
    assert b"now active" in ok_resp.data
    cur.execute.assert_called_once()

    bad_resp = app.test_client().get("/activate/invalid-token")
    assert bad_resp.status_code == 200
    assert b"now active" not in bad_resp.data


def test_forgot_password_does_not_leak_link_on_smtp_failure():
    app = create_app("testing")
    app.config["EMAIL_ADAPTER"] = InMemoryEmailAdapter(should_succeed=False)

    user = {"userID": 202501111, "fullName": "Test User", "universityEmail": "t@zewailcity.edu.eg", "accountStatus": "Active"}
    with patch("controllers.account_recovery_controller._find_user_by_email", return_value=user):
        resp = app.test_client().post("/forgot-password", data={"email": "t@zewailcity.edu.eg"})

    assert resp.status_code == 200
    assert b"Unable to send password reset email" in resp.data
    assert b"/reset-password/" not in resp.data


def test_reset_password_valid_mismatch_and_short():
    from src.services.auth_tokens import password_fingerprint

    app = create_app("testing")
    old_hash = "test-password-hash"

    token = generate_token(
        app.secret_key,
        202501111,
        "t@zewailcity.edu.eg",
        purpose="reset",
        token_version=password_fingerprint(old_hash),
    )

    conn, cur = _fake_conn(fetchone_value=(old_hash,))

    with patch("src.repositories.account_recovery_repository.get_connection",
               return_value=conn):

        short_resp = app.test_client().post(
            f"/reset-password/{token}",
            data={"password": "123", "confirm_password": "123"},
        )
        assert b"at least 8 characters" in short_resp.data
        conn.commit.assert_not_called()

        mismatch_resp = app.test_client().post(
            f"/reset-password/{token}",
            data={"password": "Password123!",
                  "confirm_password": "Different123!"},
        )
        assert b"do not match" in mismatch_resp.data
        conn.commit.assert_not_called()

        ok_resp = app.test_client().post(
            f"/reset-password/{token}",
            data={"password": "NewPassword123!",
                  "confirm_password": "NewPassword123!"},
        )

    assert ok_resp.status_code == 200
    assert b"updated successfully" in ok_resp.data
    assert cur.execute.call_count == 4
    conn.commit.assert_called_once()



def test_notifications_redirects_when_unauthenticated():
    app = create_app("testing")
    resp = app.test_client().get("/notifications", follow_redirects=False)
    assert resp.status_code == 302
    assert "/login" in resp.headers["Location"]


def test_notifications_view_and_mark_read():
    app = create_app("testing")
    client = app.test_client()
    with client.session_transaction() as sess:
        sess["userID"] = 202507533
        sess["role"] = "Student"

    sample = [{"notificationID": 1, "title": "Section Updated", "message": "Time changed", "notificationType": "Section", "isRead": False, "createdAt": "2026-12-19"}]
    with patch("controllers.notification_controller.get_user_notifications", return_value=sample):
        resp = client.get("/notifications")
    assert resp.status_code == 200
    assert b"Section Updated" in resp.data

    with client.session_transaction() as sess:
        token = sess["notification_csrf"]

    with patch("controllers.notification_controller.mark_notification_read") as mock_mark:
        mark_resp = client.post(
            "/notifications/1/read",
            data={"csrf_token": token},
            follow_redirects=False,
        )
    assert mark_resp.status_code == 302
    mock_mark.assert_called_once_with(1, 202507533)

    with patch("controllers.notification_controller.mark_notification_read") as mock_mark:
        missing_resp = client.post("/notifications/1/read")
        invalid_resp = client.post(
            "/notifications/1/read",
            data={"csrf_token": "invalid-token"},
        )
    assert missing_resp.status_code == 403
    assert invalid_resp.status_code == 403
    mock_mark.assert_not_called()



def test_sql_gpa_scenario_repository_save_list_compare():
    stored_rows = [
        ("Plan A", 3.25, 6, json.dumps([[3, "A"], [3, "A"]]), "2026-12-19"),
        ("Plan B", 3.00, 6, json.dumps([[3, "B"], [3, "B"]]), "2026-12-19"),
    ]

def test_reset_password_rejects_stale_hash():
    from unittest.mock import Mock
    from src.services.auth_tokens import password_fingerprint

    app = create_app("testing")
    old_hash = "original-password-hash"

    token = generate_token(
        app.secret_key,
        202501111,
        "t@zewailcity.edu.eg",
        purpose="reset",
        token_version=password_fingerprint(old_hash),
    )

    repository = Mock()
    repository.get_password_hash.return_value = old_hash
    repository.reset_password.return_value = 0

    with patch(
        "controllers.account_recovery_controller._get_repository",
        return_value=repository,
    ):
        response = app.test_client().post(
            f"/reset-password/{token}",
            data={
                "password": "NewPassword123!",
                "confirm_password": "NewPassword123!",
            },
        )

    assert response.status_code == 200
    assert b"already been used" in response.data
    assert b"updated successfully" not in response.data
    repository.reset_password.assert_called_once()
    assert repository.reset_password.call_args.args[2] == old_hash
