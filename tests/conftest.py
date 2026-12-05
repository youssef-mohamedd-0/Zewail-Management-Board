import sys
from pathlib import Path

# let the tests import our code from /src
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pytest
import auth_stub
from app import create_app
from extensions import db
from models import User, Workspace, WorkspaceMember


@pytest.fixture
def app():
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "WTF_CSRF_ENABLED": False,
    })
    auth_stub.FAKE_USER_ID = 1

    with app.app_context():
        db.drop_all()
        db.create_all()

        for i in range(1, 4):
            db.session.add(User(name=f"User{i}", email=f"u{i}@t.com", password_hash="x"))
        db.session.flush()

        ws = Workspace.create("Team A", "desc", owner=db.session.get(User, 1))
        ws.members.append(WorkspaceMember(user_id=2, role="member"))
        db.session.commit()

    yield app

    with app.app_context():
        db.session.remove()
        db.drop_all()
    auth_stub.FAKE_USER_ID = 1


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def login_as():
    def _login(user_id):
        auth_stub.FAKE_USER_ID = user_id
    yield _login
    auth_stub.FAKE_USER_ID = 1