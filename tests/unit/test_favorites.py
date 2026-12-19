import pytest
from unittest.mock import Mock, patch
from src.app import app

from src.repositories.favorite_repository import FavoriteRepository
from src.repositories.academic_repository import AcademicRepository

from src.services.favorites import validate_course_code, is_favorite


def make_favorites():

    return [
        {
            "code": "CSAI101",
            "title": "Programming",
            "creditHours": 3
        }
    ]


@pytest.fixture
def favorites_setup():

    app.config["TESTING"] = True

    client = app.test_client()

    with client.session_transaction() as session:

        session["userID"] = 1
        session["role"] = "Student"
        session["favorites_csrf"] = "test-token"

    repository = Mock(spec=FavoriteRepository)

    repository.list_favorites.return_value = make_favorites()

    repository.add_favorite.return_value = (
        True, "Course added."
    )

    repository.remove_favorite.return_value = (
        True, "Course removed."
    )

    academic = Mock(spec=AcademicRepository)

    academic.get_student_profile.return_value = {
        "studentNO": "1001"
    }

    academic.get_course_details.return_value = (
        Mock(CourseStatus="Active"),
        [],
        [],
        None
    )

    with patch.dict(app.config, {
        "FAVORITES_REPOSITORY": repository,
        "ACADEMIC_REPOSITORY": academic
    }):

        yield client, repository, academic


def test_valid_course_code():

    assert validate_course_code(" csai203 ") == "CSAI203"


def test_invalid_course_code():

    assert validate_course_code("Invalid Code!") is None


def test_existing_favorite():

    assert is_favorite(make_favorites(), "CSAI101") is True

    assert is_favorite(make_favorites(), "CSAI203") is False


def test_guest_forbidden():

    client = app.test_client()

    response = client.get("/student/favorites")

    assert response.status_code == 403


def test_favorites_unavailable(favorites_setup):

    client, repository, academic = favorites_setup

    with patch.dict(app.config, {
        "FAVORITES_REPOSITORY": None
    }):

        response = client.get("/student/favorites")

    assert response.status_code == 200

    assert b"Favorites service is currently unavailable." in response.data


def test_list_favorites(favorites_setup):

    client, repository, academic = favorites_setup

    response = client.get("/student/favorites")

    assert response.status_code == 200

    assert b"CSAI101" in response.data

    repository.list_favorites.assert_called_once_with("1001")


def test_add_favorite(favorites_setup):

    client, repository, academic = favorites_setup

    response = client.post(
        "/student/favorites",
        data={
            "action": "add",
            "course_code": "CSAI203",
            "csrf_token": "test-token"
        }
    )

    assert response.status_code == 302

    repository.add_favorite.assert_called_once_with(
        "1001", "CSAI203"
    )


def test_duplicate_favorite(favorites_setup):

    client, repository, academic = favorites_setup

    response = client.post(
        "/student/favorites",
        data={
            "action": "add",
            "course_code": "CSAI101",
            "csrf_token": "test-token"
        }
    )

    assert response.status_code == 302

    repository.add_favorite.assert_not_called()


def test_remove_favorite(favorites_setup):

    client, repository, academic = favorites_setup

    response = client.post(
        "/student/favorites",
        data={
            "action": "remove",
            "course_code": "CSAI101",
            "csrf_token": "test-token"
        }
    )

    assert response.status_code == 302

    repository.remove_favorite.assert_called_once_with(
        "1001", "CSAI101"
    )


def test_invalid_csrf(favorites_setup):

    client, repository, academic = favorites_setup

    response = client.post(
        "/student/favorites",
        data={
            "action": "add",
            "course_code": "CSAI203",
            "csrf_token": "wrong-token"
        }
    )

    assert response.status_code == 403

    repository.add_favorite.assert_not_called()


def test_course_not_found(favorites_setup):

    client, repository, academic = favorites_setup

    academic.get_course_details.return_value = (
        None, [], [], None
    )

    response = client.post(
        "/student/favorites",
        data={
            "action": "add",
            "course_code": "CSAI999",
            "csrf_token": "test-token"
        }
    )

    assert response.status_code == 302

    repository.add_favorite.assert_not_called()


def test_invalid_action(favorites_setup):

    client, repository, academic = favorites_setup

    response = client.post(
        "/student/favorites",
        data={
            "action": "invalid",
            "course_code": "CSAI203",
            "csrf_token": "test-token"
        }
    )

    assert response.status_code == 400

    repository.add_favorite.assert_not_called()
    repository.remove_favorite.assert_not_called()


def test_profile_unavailable(favorites_setup):

    client, repository, academic = favorites_setup

    academic.get_student_profile.side_effect = (
        Exception("Profile unavailable")
    )

    response = client.get("/student/favorites")

    assert response.status_code == 503    

def test_favorites_missing_user(favorites_setup):
    client, repository, academic = favorites_setup

    with client.session_transaction() as session:
        session.pop("userID", None)

    assert client.get("/student/favorites").status_code == 403


def test_favorites_token_generation(favorites_setup):
    client, repository, academic = favorites_setup

    with client.session_transaction() as session:
        session.pop("favorites_csrf", None)

    assert client.get("/student/favorites").status_code == 200

    with client.session_transaction() as session:
        assert session.get("favorites_csrf")


def test_favorites_post_unavailable(favorites_setup):
    client, repository, academic = favorites_setup

    with patch.dict(app.config, {"FAVORITES_REPOSITORY": None}):
        response = client.post(
            "/student/favorites",
            data={"csrf_token": "test-token"}
        )

    assert response.status_code == 503


def test_favorites_default_academic_repository(favorites_setup):
    client, repository, academic = favorites_setup

    with patch.dict(app.config, {"ACADEMIC_REPOSITORY": None}):
        with patch(
            "src.controllers.favorites_controller.AcademicDataRepository",
            return_value=academic
        ):
            response = client.get("/student/favorites")

    assert response.status_code == 200


def test_favorites_missing_profile(favorites_setup):
    client, repository, academic = favorites_setup

    academic.get_student_profile.return_value = None

    assert client.get("/student/favorites").status_code == 403


def test_favorites_list_failure(favorites_setup):
    client, repository, academic = favorites_setup

    repository.list_favorites.side_effect = RuntimeError("Unavailable")

    assert client.get("/student/favorites").status_code == 503


def test_favorites_list_unavailable(favorites_setup):
    client, repository, academic = favorites_setup

    repository.list_favorites.return_value = None

    assert client.get("/student/favorites").status_code == 503


def test_favorites_invalid_course_code(favorites_setup):
    client, repository, academic = favorites_setup

    response = client.post("/student/favorites", data={
        "action": "add",
        "course_code": "Invalid Code!",
        "csrf_token": "test-token"
    })

    assert response.status_code == 400


def test_remove_missing_favorite(favorites_setup):
    client, repository, academic = favorites_setup

    response = client.post("/student/favorites", data={
        "action": "remove",
        "course_code": "CSAI203",
        "csrf_token": "test-token"
    }, follow_redirects=True)

    assert b"Course is not in favorites." in response.data
    repository.remove_favorite.assert_not_called()


def test_favorite_operation_failure(favorites_setup):
    client, repository, academic = favorites_setup

    repository.add_favorite.side_effect = RuntimeError("Unavailable")

    response = client.post("/student/favorites", data={
        "action": "add",
        "course_code": "CSAI203",
        "csrf_token": "test-token"
    }, follow_redirects=True)

    assert b"Could not update favorites." in response.data
