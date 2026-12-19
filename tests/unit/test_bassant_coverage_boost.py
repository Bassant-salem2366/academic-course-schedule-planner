import os
import sys
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "src")))

from src.app import create_app
from src.repositories.bassant_repositories import (
    SqlAccountRepository,
    SqlNotificationRepository,
    SqlFavoriteRepository,
)


def _fake_conn(fetchone_value=None, fetchall_value=None, rowcount=1):
    cur = MagicMock()
    cur.fetchone.return_value = fetchone_value
    cur.fetchall.return_value = fetchall_value or []
    cur.rowcount = rowcount
    conn = MagicMock()
    conn.cursor.return_value = cur
    return conn, cur


# --- profile_controller.py (18% -> ~100%) ---

def test_profile_redirects_when_unauthenticated():
    app = create_app("testing")
    resp = app.test_client().get("/student/profile", follow_redirects=False)
    assert resp.status_code == 302
    assert "/login" in resp.headers["Location"]


def test_profile_get_update_and_add_course():
    app = create_app("testing")
    client = app.test_client()
    with client.session_transaction() as sess:
        sess["userID"] = 202507533
        sess["role"] = "Student"
        sess["fullName"] = "Bassant Salem"

    student = {
        "studentNO": 202507533,
        "fullName": "Bassant Salem",
        "universityEmail": "s-bassant.meselhy@zewailcity.edu.eg",
        "major": "CSAI",
        "level": 2,
    }
    courses = [{"courseCode": "CSAI 203", "creditHours": 3, "grade": "A", "semester": "Fall 2026"}]

    with patch("controllers.profile_controller.get_student_profile", return_value=student), \
         patch("controllers.profile_controller.get_completed_courses", return_value=courses), \
         patch("controllers.profile_controller.update_student_profile", return_value=None) as mock_update, \
         patch("controllers.profile_controller.add_completed_course", return_value=("Added.", None)) as mock_add:
        get_resp = client.get("/student/profile")
        assert get_resp.status_code == 200

        upd_resp = client.post(
            "/student/profile",
            data={"action": "update_profile", "fullName": "Bassant Updated", "level": "3"},
        )
        assert upd_resp.status_code == 200
        assert b"Profile updated successfully" in upd_resp.data
        mock_update.assert_called_once_with(202507533, "Bassant Updated", 3)

        add_resp = client.post(
            "/student/profile",
            data={
                "action": "add_course",
                "courseCode": "CSAI 201",
                "creditHours": "3",
                "grade": "A-",
                "semester": "Spring 2027",
            },
        )
        assert add_resp.status_code == 200
        mock_add.assert_called_once_with(202507533, "CSAI 201", 3, "A-", "Spring 2027")


# --- admin_user_controller.py (23% -> ~100%) ---

def test_admin_users_redirects_for_non_admin():
    app = create_app("testing")
    resp = app.test_client().get("/admin/users", follow_redirects=False)
    assert resp.status_code == 302
    assert "/login" in resp.headers["Location"]


def test_admin_users_csrf_check_and_actions():
    app = create_app("testing")
    client = app.test_client()
    with client.session_transaction() as sess:
        sess["userID"] = 1001
        sess["role"] = "Administrator"
        sess["csrf_token"] = "valid-csrf"

    users = [
        {"userID": 202507533, "fullName": "Bassant", "universityEmail": "b@zc.edu.eg", "role": "Student", "accountStatus": "Active"}
    ]
    with patch("controllers.admin_user_controller.search_users", return_value=users), \
         patch("controllers.admin_user_controller.update_user_status", return_value=("Status updated.", None)) as mock_status, \
         patch("controllers.admin_user_controller.update_user_role", return_value=("Role updated.", None)) as mock_role, \
         patch("controllers.admin_user_controller.trigger_password_reset", return_value=("Reset done.", None)) as mock_reset:
        # GET works
        assert client.get("/admin/users").status_code == 200

        # Bad CSRF rejected
        bad_resp = client.post(
            "/admin/users",
            data={"csrf_token": "wrong", "action": "toggle_status", "userID": "202507533", "newStatus": "Deactivated"},
        )
        assert b"CSRF" in bad_resp.data
        mock_status.assert_not_called()

        # toggle_status
        ok_status = client.post(
            "/admin/users",
            data={"csrf_token": "valid-csrf", "action": "toggle_status", "userID": "202507533", "newStatus": "Deactivated"},
        )
        assert ok_status.status_code == 200
        mock_status.assert_called_once_with(202507533, "Deactivated")

        # change_role
        ok_role = client.post(
            "/admin/users",
            data={"csrf_token": "valid-csrf", "action": "change_role", "userID": "202507533", "newRole": "Administrator"},
        )
        assert ok_role.status_code == 200
        mock_role.assert_called_once_with(202507533, "Administrator")

        # reset_password
        ok_reset = client.post(
            "/admin/users",
            data={"csrf_token": "valid-csrf", "action": "reset_password", "userID": "202507533"},
        )
        assert ok_reset.status_code == 200
        mock_reset.assert_called_once_with(202507533)


# --- gpa_controller.py (41% -> ~95%) ---

def test_gpa_controller_project_save_compare_and_target_error():
    app = create_app("testing")
    client = app.test_client()
    with client.session_transaction() as sess:
        sess["userID"] = 202507533
        sess["role"] = "Student"

    student = {"studentNO": 202507533, "fullName": "Bassant Salem"}
    summary = {"cumulative_gpa": 3.0, "total_credits": 60, "semesters": [], "projected_gpa": 3.25}
    saved = {"name": "Plan A", "projected_gpa": 3.25, "added_credits": 3}
    comp = {
        "scenario_a": {"name": "Plan A", "projected_gpa": 3.25},
        "scenario_b": {"name": "Plan B", "projected_gpa": 3.00},
        "gpa_difference": 0.25,
        "higher_scenario": "Plan A",
    }

    with patch("controllers.gpa_controller.get_student_profile", return_value=student), \
         patch("controllers.gpa_controller.calculate_gpa_summary", return_value=summary), \
         patch("controllers.gpa_controller.scenario_repo.list_scenarios", return_value=[saved]), \
         patch("controllers.gpa_controller.scenario_repo.save_scenario", return_value=saved), \
         patch("controllers.gpa_controller.scenario_repo.compare_scenarios", return_value=comp):
        # GET
        assert client.get("/student/gpa").status_code == 200

        # Invalid target GPA input
        bad_target = client.post(
            "/student/gpa",
            data={"action": "target", "target_gpa": "abc", "remaining_credits": "xyz"},
        )
        assert b"valid target GPA" in bad_target.data

        # Project GPA
        proj = client.post(
            "/student/gpa",
            data={"action": "project", "exp_credits": ["3"], "exp_grade": ["A"]},
        )
        assert proj.status_code == 200
        assert b"3.25" in proj.data

        # Save scenario
        save_resp = client.post(
            "/student/gpa",
            data={"action": "save_scenario", "scenario_name": "Plan A", "exp_credits": ["3"], "exp_grade": ["A"]},
        )
        assert b"Saved scenario" in save_resp.data

        # Compare scenarios
        cmp_resp = client.post(
            "/student/gpa",
            data={"action": "compare_scenarios", "scenario_a": "Plan A", "scenario_b": "Plan B"},
        )
        assert b"0.25" in cmp_resp.data


# --- bassant_repositories.py (33% -> ~95%) ---

def test_sql_account_repository_authenticate_and_lookup():
    repo = SqlAccountRepository()
    with patch("src.repositories.bassant_repositories.user_model.authenticate_user", return_value=({"userID": 1}, None)):
        user, err = repo.authenticate("b@zc.edu.eg", "pw")
        assert user == {"userID": 1} and err is None

    conn_found, _ = _fake_conn(fetchone_value=(202507533, "Bassant", "b@zc.edu.eg", "Student", "Active"))
    with patch("src.repositories.bassant_repositories.get_connection", return_value=conn_found):
        found = repo.get_by_identifier("b@zc.edu.eg")
        assert found["userID"] == 202507533

    conn_none, _ = _fake_conn(fetchone_value=None)
    with patch("src.repositories.bassant_repositories.get_connection", return_value=conn_none):
        assert repo.get_by_identifier("missing@zc.edu.eg") is None


def test_sql_notification_repository_delegates_to_model():
    repo = SqlNotificationRepository()
    with patch("src.repositories.bassant_repositories.notification_model.create_notification", return_value=10), \
         patch("src.repositories.bassant_repositories.notification_model.get_user_notifications", return_value=[{"id": 10}]), \
         patch("src.repositories.bassant_repositories.notification_model.mark_notification_read", return_value=True):
        assert repo.add(1, "T", "M") == 10
        assert repo.list_for_user(1) == [{"id": 10}]
        assert repo.mark_read(10, 1) is True


def test_sql_favorite_repository_list_add_remove():
    repo = SqlFavoriteRepository()

    conn_list, _ = _fake_conn(fetchall_value=[("CSAI 203", "Software Engineering", 3)])
    with patch("src.repositories.bassant_repositories.get_connection", return_value=conn_list):
        favs = repo.list_favorites(202507533)
        assert favs == [{"code": "CSAI 203", "title": "Software Engineering", "creditHours": 3}]

    conn_dup, _ = _fake_conn(fetchone_value=(1,))
    with patch("src.repositories.bassant_repositories.get_connection", return_value=conn_dup):
        ok, msg = repo.add_favorite(202507533, "CSAI 203")
        assert ok is False and "already" in msg.lower()

    conn_add, _ = _fake_conn(fetchone_value=None)
    with patch("src.repositories.bassant_repositories.get_connection", return_value=conn_add):
        ok, msg = repo.add_favorite(202507533, "CSAI 203")
        assert ok is True and "added" in msg.lower()

    conn_rem_ok, _ = _fake_conn(rowcount=1)
    with patch("src.repositories.bassant_repositories.get_connection", return_value=conn_rem_ok):
        ok, msg = repo.remove_favorite(202507533, "CSAI 203")
        assert ok is True and "removed" in msg.lower()

    conn_rem_none, _ = _fake_conn(rowcount=0)
    with patch("src.repositories.bassant_repositories.get_connection", return_value=conn_rem_none):
        ok, msg = repo.remove_favorite(202507533, "CSAI 999")
        assert ok is False and "not in favorites" in msg.lower()