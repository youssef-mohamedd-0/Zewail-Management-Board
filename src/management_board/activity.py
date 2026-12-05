"""Workspace activity history for the temporary demo user."""

from flask import Blueprint, abort, render_template
from sqlalchemy import select

from .extensions import db
from .models import ActivityLog, User, WorkspaceMember

activity_bp = Blueprint("activity", __name__)


@activity_bp.get("/workspaces/<int:workspace_id>/activity")
def workspace_activity(workspace_id: int):
    user = User.query.filter_by(email="demo@example.com").first()
    if user is None:
        abort(500, "Run the seed-demo command first.")

    membership = WorkspaceMember.query.filter_by(
        workspace_id=workspace_id,
        user_id=user.id,
    ).first()
    if membership is None:
        abort(403)

    entries = db.session.scalars(
        select(ActivityLog)
        .where(ActivityLog.workspace_id == workspace_id)
        .order_by(ActivityLog.created_at.desc(), ActivityLog.id.desc())
        .limit(100)
    ).all()
    return render_template("activity/workspace_activity.html", entries=entries)
