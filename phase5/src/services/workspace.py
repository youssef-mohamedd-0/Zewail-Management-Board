"""Workspace operations used by the board controllers."""

from datetime import timedelta

from flask import abort

from ..extensions import db
from ..models import Comment, Notification, Task, User, Workspace, WorkspaceMember, utc_now
from .collaboration import create_notification, record_activity


def demo_user():
    user = User.query.filter_by(email="demo@example.com").first()
    if user is None:
        abort(500, "Run the seed-demo command first.")
    return user


def member_workspace(workspace_id):
    workspace = db.session.get(Workspace, workspace_id)
    if workspace is None:
        abort(404)
    user = demo_user()
    if not WorkspaceMember.query.filter_by(workspace_id=workspace.id, user_id=user.id).first():
        abort(403)
    return workspace, user


def member_task(task_id):
    task = db.session.get(Task, task_id)
    if task is None:
        abort(404)
    workspace, user = member_workspace(task.stage.board.workspace_id)
    return task, workspace, user


def log_task(workspace, actor, task, action, detail):
    record_activity(workspace_id=workspace.id, actor_id=actor.id, action=action,
                    entity_type="task", entity_id=task.id, detail=detail)


def add_member(workspace, actor, user):
    if WorkspaceMember.query.filter_by(workspace_id=workspace.id, user_id=user.id).first():
        return False
    db.session.add(WorkspaceMember(workspace_id=workspace.id, user_id=user.id))
    record_activity(workspace_id=workspace.id, actor_id=actor.id, action="added",
                    entity_type="workspace_member", entity_id=user.id,
                    detail=f"Added {user.name} to workspace: {workspace.name}")
    return True


def remove_member(workspace, actor, membership):
    user = membership.user
    for board in workspace.boards:
        for stage in board.stages:
            for task in stage.tasks:
                if user in task.assignees:
                    task.assignees.remove(user)
                    log_task(workspace, actor, task, "unassigned", f"Removed {user.name} from task: {task.title}")
    record_activity(workspace_id=workspace.id, actor_id=actor.id, action="removed",
                    entity_type="workspace_member", entity_id=user.id,
                    detail=f"Removed {user.name} from workspace: {workspace.name}")
    db.session.delete(membership)


def delete_task(workspace, actor, task):
    log_task(workspace, actor, task, "deleted", f"Deleted task: {task.title}")
    Notification.query.filter_by(task_id=task.id).delete(synchronize_session=False)
    Comment.query.filter_by(task_id=task.id).delete(synchronize_session=False)
    db.session.flush()
    db.session.delete(task)


def send_due_reminders():
    now = utc_now()
    tasks = Task.query.filter(Task.due_date.isnot(None), Task.due_date >= now,
                              Task.due_date <= now + timedelta(hours=24)).all()
    count = 0
    for task in tasks:
        for assignee in task.assignees:
            if not Notification.query.filter_by(recipient_id=assignee.id, task_id=task.id, kind="due_soon").first():
                create_notification(recipient=assignee, task=task, kind="due_soon",
                                    message=f"Task '{task.title}' is due within 24 hours.")
                count += 1
    return count
