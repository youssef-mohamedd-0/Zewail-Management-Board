"""Application factory and local prototype commands."""

import os
from datetime import timedelta

from flask import Flask, render_template

from .extensions import csrf, db


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get(
            "SECRET_KEY", "development-only-change-before-deployment"
        ),
        SQLALCHEMY_DATABASE_URI="sqlite:///management_board_phase4.db",
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SMTP_HOST=os.environ.get("SMTP_HOST"),
        SMTP_PORT=int(os.environ.get("SMTP_PORT", "587")),
        SMTP_USERNAME=os.environ.get("SMTP_USERNAME"),
        SMTP_PASSWORD=os.environ.get("SMTP_PASSWORD"),
        SMTP_FROM=os.environ.get("SMTP_FROM"),
    )
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    csrf.init_app(app)

    # Importing models registers every table with SQLAlchemy.
    from . import models
    from .activity import activity_bp
    from .checklists import checklists_bp
    from .comments import comments_bp
    from .notifications import notifications_bp

    app.register_blueprint(checklists_bp)
    app.register_blueprint(comments_bp)
    app.register_blueprint(notifications_bp)
    app.register_blueprint(activity_bp)

    @app.cli.command("init-db")
    def init_db_command():
        db.create_all()
        print("Database tables created.")

    @app.cli.command("seed-demo")
    def seed_demo_command():
        from .models import (
            Board,
            Stage,
            Task,
            User,
            Workspace,
            WorkspaceMember,
            utc_now,
        )

        if User.query.filter_by(email="demo@example.com").first():
            print("Demo data already exists.")
            return

        demo_user = User(
            name="Demo User",
            email="demo@example.com",
            password_hash="demo-only",
        )
        assignee = User(
            name="Demo Assignee",
            email="assignee@example.com",
            password_hash="demo-only",
        )
        db.session.add_all([demo_user, assignee])
        db.session.flush()

        workspace = Workspace(name="Demo Workspace")
        db.session.add(workspace)
        db.session.flush()
        db.session.add_all(
            [
                WorkspaceMember(
                    workspace_id=workspace.id,
                    user_id=demo_user.id,
                    role="member",
                ),
                WorkspaceMember(
                    workspace_id=workspace.id,
                    user_id=assignee.id,
                    role="member",
                ),
            ]
        )

        board = Board(workspace_id=workspace.id, name="Demo Board")
        db.session.add(board)
        db.session.flush()
        stage = Stage(board_id=board.id, name="To Do", position=1)
        db.session.add(stage)
        db.session.flush()

        task = Task(
            stage_id=stage.id,
            title="Try the comments feature",
            due_date=utc_now() + timedelta(hours=12),
        )
        task.assignees.append(assignee)
        db.session.add(task)
        db.session.commit()
        print("Demo data created.")

    @app.cli.command("send-due-reminders")
    def send_due_reminders_command():
        from .models import Notification, Task, utc_now
        from .services.collaboration import create_notification

        now = utc_now()
        due_tasks = Task.query.filter(
            Task.due_date.isnot(None),
            Task.due_date >= now,
            Task.due_date <= now + timedelta(hours=24),
        ).all()
        created = 0
        for task in due_tasks:
            for assignee in task.assignees:
                existing = Notification.query.filter_by(
                    recipient_id=assignee.id,
                    task_id=task.id,
                    kind="due_soon",
                ).first()
                if existing is None:
                    create_notification(
                        recipient=assignee,
                        task=task,
                        kind="due_soon",
                        message=f"Task '{task.title}' is due within 24 hours.",
                    )
                    created += 1
        db.session.commit()
        print(f"Created {created} due-date notification(s).")

    @app.get("/")
    def home():
        return render_template("home.html")

    return app
