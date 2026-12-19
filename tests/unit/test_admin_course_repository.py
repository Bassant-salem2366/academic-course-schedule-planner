import pytest
from unittest.mock import Mock, patch, sentinel

from src.app import create_app
from src.repositories.admin_course_repository import AdminCourseRepository


@pytest.mark.parametrize("method,args,kwargs", [
    ("get_all_courses", (), {}),
    ("get_all_sections", (), {}),
    ("get_course_by_code", ("CSAI203",), {}),
    ("add_course", ("CSAI203", "Software Engineering", "CSAI", 3, ""), {}),
    ("update_course", ("CSAI203", "Software Engineering", "CSAI", 3, ""), {}),
    ("archive_course", ("CSAI203",), {}),
    ("get_semesters", (), {}),
    ("get_section", (101,), {}),
    ("save_section", (101, "CSAI203", 1, "Instructor", "A101", 30, []), {"editing": True}),
    ("archive_section", (101,), {}),
])
def test_repository_delegation(method, args, kwargs):
    repository = AdminCourseRepository()

    with patch(
        f"src.repositories.admin_course_repository.admin_course.{method}"
    ) as model_method:
        model_method.return_value = sentinel.result

        result = getattr(repository, method)(*args, **kwargs)

        assert result is sentinel.result
        model_method.assert_called_once_with(*args, **kwargs)


def test_injected_admin_repository():
    repository = Mock(spec=AdminCourseRepository)

    repository.get_all_courses.return_value = []
    repository.get_all_sections.return_value = ([], {})

    app = create_app("testing", service_overrides={
        "ADMIN_COURSE_REPOSITORY": repository
    })

    client = app.test_client()

    with client.session_transaction() as session:
        session["role"] = "Administrator"
        session["userID"] = 1

    response = client.get("/admin/courses")

    assert response.status_code == 200
    repository.get_all_courses.assert_called_once()
    repository.get_all_sections.assert_called_once()
