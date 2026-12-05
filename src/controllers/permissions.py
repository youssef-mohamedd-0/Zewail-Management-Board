from functools import wraps
from flask import abort, g
from extensions import db
from auth_stub import get_current_user
from models import Workspace, WorkspaceMember


def _load_workspace_context(workspace_id):
    user = get_current_user()
    if user is None:
        abort(401)

    ws = db.session.get(Workspace, workspace_id)
    membership = WorkspaceMember.find(workspace_id, user.id) if ws else None

    if ws is None or membership is None:
        abort(404)

    g.user = user
    g.workspace = ws
    g.membership = membership


def require_member(view):
    @wraps(view)
    def wrapper(workspace_id, *args, **kwargs):
        _load_workspace_context(workspace_id)
        return view(workspace_id, *args, **kwargs)
    return wrapper


def require_leader(view):
    @wraps(view)
    def wrapper(workspace_id, *args, **kwargs):
        _load_workspace_context(workspace_id)
        if not g.membership.is_leader():
            abort(403)
        return view(workspace_id, *args, **kwargs)
    return wrapper