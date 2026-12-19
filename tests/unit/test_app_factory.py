import pytest

from src.app import create_app


def test_development_configuration():

    app = create_app("development")

    assert app.config["DEBUG"] is True
    assert app.config["TESTING"] is False


def test_testing_configuration():

    app = create_app("testing")

    assert app.config["TESTING"] is True
    assert app.config["DEBUG"] is False


def test_production_configuration(monkeypatch):

    monkeypatch.setenv("SECRET_KEY", "test-only-secret")

    app = create_app("production")

    assert app.config["DEBUG"] is False
    assert app.config["TESTING"] is False
    assert app.config["SECRET_KEY"] == "test-only-secret"


def test_production_requires_secret_key(monkeypatch):

    monkeypatch.delenv("SECRET_KEY", raising=False)

    with pytest.raises(RuntimeError):
        create_app("production")


def test_invalid_configuration():

    with pytest.raises(ValueError):
        create_app("invalid")


def test_application_isolation():

    app1 = create_app("development")
    app2 = create_app("testing")

    app1.config["CUSTOM_VALUE"] = 100

    assert app1 is not app2
    assert "CUSTOM_VALUE" not in app2.config


def test_blueprints_registration():

    app = create_app("testing")

    expected_blueprints = {
        "auth", "home", "course", "admin_course",
        "profile", "gpa", "admin_user", "timetable",
        "progress", "waitlist", "semester", "export",
        "favorites", "comparison",
        "account_recovery", "notifications"
    }

    assert expected_blueprints.issubset(app.blueprints)

    with app.test_client() as client:
        response = client.get("/faq")
        assert response.status_code == 200


def test_environment_configuration(monkeypatch):

    monkeypatch.setenv("APP_CONFIG", "testing")

    app = create_app()

    assert app.config["TESTING"] is True

def test_service_override_isolation():
    from unittest.mock import Mock

    repository = Mock()

    app1 = create_app("testing", service_overrides={
        "ACADEMIC_REPOSITORY": repository
    })

    app2 = create_app("testing")

    assert app1.config["ACADEMIC_REPOSITORY"] is repository
    assert app2.config.get("ACADEMIC_REPOSITORY") is not repository


def test_injected_repository_http_flow():
    from unittest.mock import Mock

    repository = Mock()
    repository.get_catalog.return_value = ("Spring 2027", [])

    app = create_app("testing", service_overrides={
        "ACADEMIC_REPOSITORY": repository
    })

    with app.test_client() as client:
        response = client.get("/courses?q=CSAI")

    assert response.status_code == 200
    repository.get_catalog.assert_called_once_with("CSAI")


def test_invalid_service_override():
    with pytest.raises(ValueError):
        create_app("testing", service_overrides={
            "DEBUG": True
        })


def test_provider_override_isolation():
    app1 = create_app("testing", service_overrides={
        "WAITLIST_LIST_PROVIDER": None,
        "WAITLIST_JOIN_PROVIDER": None
    })

    def mock_provider(student_no, section_no):
        return True, "Joined"

    app2 = create_app("testing", service_overrides={
        "WAITLIST_JOIN_PROVIDER": mock_provider
    })

    assert app1.config["WAITLIST_JOIN_PROVIDER"] is None
    assert app2.config["WAITLIST_JOIN_PROVIDER"] is mock_provider
