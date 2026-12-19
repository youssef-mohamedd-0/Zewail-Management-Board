"""Current-user adapter. Test-only fallback preserves the original project tests."""
from flask import current_app
from flask_login import current_user
from extensions import db
from models import User
FAKE_USER_ID=1
def get_current_user():
    if getattr(current_user,'is_authenticated',False): return current_user
    if current_app.testing: return db.session.get(User,FAKE_USER_ID)
    return None
