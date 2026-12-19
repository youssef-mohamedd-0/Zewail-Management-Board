from flask import Flask, redirect, url_for

from config import CONFIGS, DEFAULT_CONFIG
from extensions import db, login_manager, csrf
from controllers import register_blueprints
import os


def create_app(config_name=None, overrides=None):
    """Application factory.

    config_name: "development" | "testing" | "production". Defaults to the
                 APP_ENV environment variable, then to "development".
    overrides:   optional dict applied last (handy for one-off test settings).
    """
    # Backward compatibility: create_app({...}) used to pass overrides only.
    if isinstance(config_name, dict):
        config_name, overrides = None, config_name

    name = config_name or os.environ.get("APP_ENV", DEFAULT_CONFIG)
    try:
        config_class = CONFIGS[name]
    except KeyError:
        raise ValueError(
            f"Unknown config '{name}'. Choose one of: {', '.join(CONFIGS)}"
        ) from None

    config_class.validate()  # fail fast, e.g. production without SECRET_KEY

    app = Flask(__name__)
    app.config.from_object(config_class)
    if overrides:
        app.config.update(overrides)

    _init_extensions(app)

    import models  # noqa: F401  (registers the models on db.metadata)

    register_blueprints(app)

    with app.app_context():
        db.create_all()

    @app.route("/")
    def home():
        # Keep the landing URL stable. The workspace endpoint remains protected
        # and enforces authentication, redirecting/denying access at that boundary.
        return redirect(url_for("workspace.list_workspaces"))

    return app


def _init_extensions(app):
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    from models import User
    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))


if __name__ == "__main__":
    create_app().run()
