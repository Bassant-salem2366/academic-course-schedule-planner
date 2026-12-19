from types import SimpleNamespace
from unittest.mock import Mock, patch

from src.app import create_app


def submit_registration(repository):
    app = create_app(
        "testing",
        service_overrides={"ACADEMIC_REPOSITORY": repository},
    )
    client = app.test_client()

    with client.session_transaction() as session:
        session["role"] = "Student"
        session["userID"] = 1
        session["timetable_csrf"] = "test-token"

    student = {
        "studentNO": 202500001,
        "universityEmail": "student@example.com",
    }

    section = SimpleNamespace(course_code="CSAI203")
    draft = SimpleNamespace(sections=[section])

    registration = Mock()
    registration.register_schedule_db.return_value = {
        "success": True,
        "message": "Registered successfully",
    }

    with patch(
        "controllers.timetable_controller.get_student_profile",
        return_value=student,
    ), patch(
        "controllers.timetable_controller.load_state_from_db",
        return_value=(None, draft, []),
    ), patch(
        "controllers.timetable_controller.RegistrationController",
        return_value=registration,
    ):
        response = client.post(
            "/register",
            data={"csrf_token": "test-token"},
        )

    assert response.status_code == 302

    return registration


def test_registration_passes_prerequisites():
    repository = Mock()

    rules = [SimpleNamespace(requiredCourseCode="CSAI101")]
    completed = [{"courseCode": "CSAI101", "grade": "A"}]

    repository.get_completed_courses.return_value = completed
    repository.get_course_details.return_value = (
        SimpleNamespace(CourseStatus="Active"),
        rules,
        [],
        None,
    )

    registration = submit_registration(repository)

    registration.register_schedule_db.assert_called_once_with(
        "202500001",
        prerequisites_by_course={"CSAI203": rules},
        completed_courses=completed,
        user_id=1,
        recipient_email="student@example.com",
    )


def test_registration_blocks_missing_course():
    repository = Mock()
    repository.get_completed_courses.return_value = []
    repository.get_course_details.return_value = (
        None, [], [], None
    )

    registration = submit_registration(repository)

    registration.register_schedule_db.assert_not_called()


def test_registration_blocks_unavailable_requirements():
    repository = Mock()
    repository.get_completed_courses.return_value = []
    repository.get_course_details.side_effect = RuntimeError(
        "Data unavailable"
    )

    registration = submit_registration(repository)

    registration.register_schedule_db.assert_not_called()
