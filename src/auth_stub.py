from extensions import db
from models import User

FAKE_USER_ID = 1


def get_current_user():
    return db.session.get(User, FAKE_USER_ID)