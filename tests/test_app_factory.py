"""Unit tests for the application factory and the config classes (Bonus 1A / 1B)."""
import pytest

from app import create_app
from config import ProductionConfig


def test_named_configs_are_applied_and_apps_are_independent():
    testing = create_app("testing")
    development = create_app(
        "development", {"SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"}
    )

    assert testing.config["TESTING"] is True
    assert testing.config["WTF_CSRF_ENABLED"] is False
    assert testing.config["SQLALCHEMY_DATABASE_URI"] == "sqlite:///:memory:"
    assert development.config["DEBUG"] is True
    assert development.config["TESTING"] is False
    # no shared global state: changing one app's config leaves the other untouched
    testing.config["SECRET_KEY"] = "changed"
    assert development.config["SECRET_KEY"] != "changed"


def test_factory_registers_all_blueprints_and_home_redirects():
    app = create_app("testing")

    assert {"workspace", "board"} <= set(app.blueprints)
    response = app.test_client().get("/")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/workspaces/")


def test_production_requires_secrets_and_unknown_config_is_rejected(monkeypatch):
    monkeypatch.setattr(ProductionConfig, "SECRET_KEY", None)
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app("production")

    monkeypatch.setattr(ProductionConfig, "SECRET_KEY", "a-real-secret")
    monkeypatch.setattr(ProductionConfig, "SQLALCHEMY_DATABASE_URI", "sqlite:///:memory:")
    assert create_app("production").config["SESSION_COOKIE_SECURE"] is True

    with pytest.raises(ValueError, match="Unknown config"):
        create_app("staging")
