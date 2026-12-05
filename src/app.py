import os
from flask import Flask, redirect, url_for
from extensions import db
import models  # noqa: F401
from controllers.workspace_controller import bp as workspace_bp


def create_app(test_config=None):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
        "DATABASE_URL", "sqlite:///dev.db"
    )
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    app.register_blueprint(workspace_bp)

    with app.app_context():
        db.create_all()

    @app.route("/")
    def home():
        return redirect(url_for("workspace.list_workspaces"))

    return app


if __name__ == "__main__":
    create_app().run(debug=True)