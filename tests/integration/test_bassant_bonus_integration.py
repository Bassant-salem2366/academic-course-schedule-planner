import os
import sys
from unittest.mock import patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "src")))

from src.db import build_connection_string
from src.app import create_app


def test_build_connection_string_uses_isolated_test_db(monkeypatch):
    monkeypatch.delenv("COURSECOMPASS_DB_CONNECTION", raising=False)
    monkeypatch.setenv("DB_NAME", "CourseCompassTestDB")
    conn_str = build_connection_string()
    assert "DATABASE=CourseCompassTestDB;" in conn_str


def test_testing_app_factory_serves_login_and_protects_gpa():
    app = create_app("testing")
    client = app.test_client()

    # Unauthenticated access to /student/gpa redirects to /login
    resp = client.get("/student/gpa", follow_redirects=False)
    assert resp.status_code == 302
    assert "/login" in resp.headers["Location"]


def test_authenticated_student_can_calculate_target_gpa():
    app = create_app("testing")
    client = app.test_client()

    with client.session_transaction() as sess:
        sess["userID"] = 202507533
        sess["fullName"] = "Bassant Salem"
        sess["role"] = "Student"

    fake_student = {"studentNO": 202507533, "fullName": "Bassant Salem"}
    fake_summary = {
        "cumulative_gpa": 3.0,
        "total_credits": 60,
        "semesters": [],
        "projected_gpa": None,
    }

    with patch("controllers.gpa_controller.get_student_profile", return_value=fake_student), \
         patch("controllers.gpa_controller.calculate_gpa_summary", return_value=fake_summary), \
         patch("controllers.gpa_controller.scenario_repo.list_scenarios", return_value=[]):
        resp = client.post(
            "/student/gpa",
            data={"action": "target", "target_gpa": "3.3", "remaining_credits": "30"},
        )
        assert resp.status_code == 200
        assert b"3.90" in resp.data