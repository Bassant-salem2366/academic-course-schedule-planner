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

    assert len(app.blueprints) == 14

    with app.test_client() as client:
        response = client.get("/faq")
        assert response.status_code == 200


def test_environment_configuration(monkeypatch):

    monkeypatch.setenv("APP_CONFIG", "testing")

    app = create_app()

    assert app.config["TESTING"] is True