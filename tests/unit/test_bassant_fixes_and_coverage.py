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
from services.gpa_scenarios import SqlGpaScenarioRepository
from models import user_model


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

    with patch("controllers.account_recovery_controller.get_connection", return_value=conn):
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
    app = create_app("testing")
    token = generate_token(app.secret_key, 202501111, "t@zewailcity.edu.eg", purpose="reset")

    short_resp = app.test_client().post(f"/reset-password/{token}", data={"password": "123", "confirm_password": "123"})
    assert b"at least 8 characters" in short_resp.data

    mismatch_resp = app.test_client().post(f"/reset-password/{token}", data={"password": "Password123!", "confirm_password": "Different123!"})
    assert b"do not match" in mismatch_resp.data

    conn, cur = _fake_conn()
    with patch("controllers.account_recovery_controller.get_connection", return_value=conn):
        ok_resp = app.test_client().post(f"/reset-password/{token}", data={"password": "NewPassword123!", "confirm_password": "NewPassword123!"})
    assert ok_resp.status_code == 200
    assert b"updated successfully" in ok_resp.data
    cur.execute.assert_called_once()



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

    with patch("controllers.notification_controller.mark_notification_read") as mock_mark:
        mark_resp = client.post("/notifications/1/read", follow_redirects=False)
    assert mark_resp.status_code == 302
    mock_mark.assert_called_once_with(1, 202507533)



def test_sql_gpa_scenario_repository_save_list_compare():
    stored_rows = [
        ("Plan A", 3.25, 6, json.dumps([[3, "A"], [3, "A"]]), "2026-12-19"),
        ("Plan B", 3.00, 6, json.dumps([[3, "B"], [3, "B"]]), "2026-12-19"),
    ]
    conn, cur = _fake_conn(fetchall_value=stored_rows)
    repo = SqlGpaScenarioRepository(connection_factory=lambda: conn)

    saved = repo.save_scenario(202507533, "Plan A", 3.0, 60, [(3, "A"), (3, "A")])
    assert saved["name"] == "Plan A"
    assert saved["projected_gpa"] > 3.0
    cur.execute.assert_called()

    items = repo.list_scenarios(202507533)
    assert len(items) == 2

    comp = repo.compare_scenarios(202507533, "Plan A", "Plan B")
    assert comp["higher_scenario"] == "Plan A"
    assert comp["gpa_difference"] == 0.25

    with pytest.raises(KeyError):
        repo.compare_scenarios(202507533, "Plan A", "Missing")