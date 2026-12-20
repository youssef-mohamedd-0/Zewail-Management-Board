from datetime import timedelta

import pytest

from management_board import create_app
from management_board.extensions import db
from management_board.models import (
    Board,
    Stage,
    Task,
    User,
    Workspace,
    WorkspaceMember,
    utc_now,
)


@pytest.fixture
def app():
    app = create_app(
        {
            "TESTING": True,
            "WTF_CSRF_ENABLED": False,
            "SQLALCHEMY_DATABASE_URI": "sqlite://",
        }
    )
    with app.app_context():
        db.create_all()
        demo = User(
            name="Demo User",
            email="demo@example.com",
            password_hash="test-only",
        )
        assignee = User(
            name="Assignee",
            email="assignee@example.com",
            password_hash="test-only",
        )
        db.session.add_all([demo, assignee])
        db.session.flush()
        workspace = Workspace(name="Test Workspace")
        db.session.add(workspace)
        db.session.flush()
        db.session.add_all(
            [
                WorkspaceMember(
                    workspace_id=workspace.id,
                    user_id=demo.id,
                    role="member",
                ),
                WorkspaceMember(
                    workspace_id=workspace.id,
                    user_id=assignee.id,
                    role="member",
                ),
            ]
        )
        board = Board(workspace_id=workspace.id, name="Test Board")
        db.session.add(board)
        db.session.flush()
        stage = Stage(board_id=board.id, name="To Do", position=1)
        db.session.add(stage)
        db.session.flush()
        task = Task(
            stage_id=stage.id,
            title="Test task",
            due_date=utc_now() + timedelta(hours=12),
        )
        task.assignees.append(assignee)
        db.session.add(task)
        db.session.commit()
        app.config["TEST_TASK_ID"] = task.id
        app.config["TEST_WORKSPACE_ID"] = workspace.id

    yield app

    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()
