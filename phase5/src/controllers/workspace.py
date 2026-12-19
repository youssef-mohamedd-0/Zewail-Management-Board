"""Workspace and task management pages."""

from datetime import datetime, timezone

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from ..extensions import db
from ..models import Notification, Stage, Task, User, WorkspaceMember
from ..services.collaboration import assign_task_to_user
from ..services.workspace import add_member, delete_task, log_task, member_task, member_workspace, remove_member

workspace_bp = Blueprint("workspace", __name__)


def _task_fields(workspace):
    title = request.form.get("title", "").strip()
    stage = db.session.get(Stage, request.form.get("stage_id", type=int)) if request.form.get("stage_id", type=int) else None
    if not title or len(title) > 200 or stage is None or stage.board.workspace_id != workspace.id:
        return None
    raw_due = request.form.get("due_date", "").strip()
    try:
        due = datetime.fromisoformat(raw_due).replace(tzinfo=timezone.utc) if raw_due else None
    except ValueError:
        return None
    return title, stage, due


@workspace_bp.get("/workspaces/<int:workspace_id>")
def overview(workspace_id):
    workspace, _ = member_workspace(workspace_id)
    return render_template("overview.html", workspace=workspace)


@workspace_bp.post("/workspaces/<int:workspace_id>/tasks")
def create_task(workspace_id):
    workspace, user = member_workspace(workspace_id)
    fields = _task_fields(workspace)
    if fields is None:
        flash("Enter a valid title, stage and UTC due date.", "error")
    else:
        title, stage, due = fields
        task = Task(title=title, stage_id=stage.id, due_date=due)
        db.session.add(task)
        db.session.flush()
        log_task(workspace, user, task, "created", f"Created task: {title}")
        db.session.commit()
        flash("Task created.", "success")
    return redirect(url_for("workspace.overview", workspace_id=workspace_id))


@workspace_bp.post("/tasks/<int:task_id>/update")
def update_task(task_id):
    task, workspace, user = member_task(task_id)
    fields = _task_fields(workspace)
    if fields is None:
        flash("Enter a valid title, stage and UTC due date.", "error")
    else:
        title, stage, due = fields
        if task.stage_id != stage.id:
            task.stage_id = stage.id
            log_task(workspace, user, task, "moved", f"Moved task to {stage.name}: {title}")
        old_due = task.due_date
        if old_due is not None:
            old_due = old_due.replace(tzinfo=timezone.utc) if old_due.tzinfo is None else old_due
        if old_due != due:
            Notification.query.filter_by(task_id=task.id, kind="due_soon").delete(synchronize_session=False)
        task.title, task.due_date = title, due
        log_task(workspace, user, task, "edited", f"Edited task: {title}")
        db.session.commit()
        flash("Task updated.", "success")
    return redirect(url_for("workspace.overview", workspace_id=workspace.id))


@workspace_bp.post("/tasks/<int:task_id>/assign")
def assign(task_id):
    task, workspace, actor = member_task(task_id)
    user_id = request.form.get("user_id", type=int)
    membership = WorkspaceMember.query.filter_by(workspace_id=workspace.id, user_id=user_id).first()
    if membership is None:
        flash("Select a workspace member.", "error")
    elif assign_task_to_user(task, actor, membership.user):
        db.session.commit()
        flash("Task assigned.", "success")
    else:
        flash("This member is already assigned.", "error")
    return redirect(url_for("workspace.overview", workspace_id=workspace.id))


@workspace_bp.post("/tasks/<int:task_id>/delete")
def remove_task(task_id):
    task, workspace, user = member_task(task_id)
    delete_task(workspace, user, task)
    db.session.commit()
    flash("Task deleted.", "success")
    return redirect(url_for("workspace.overview", workspace_id=workspace.id))


@workspace_bp.post("/workspaces/<int:workspace_id>/members")
def add_workspace_member(workspace_id):
    workspace, actor = member_workspace(workspace_id)
    user = User.query.filter_by(email=request.form.get("email", "").strip()).first()
    if user is None:
        flash("No registered user with that email.", "error")
    elif add_member(workspace, actor, user):
        db.session.commit()
        flash("Member added.", "success")
    else:
        flash("Already a workspace member.", "error")
    return redirect(url_for("workspace.overview", workspace_id=workspace_id))


@workspace_bp.post("/workspaces/<int:workspace_id>/members/<int:member_id>/remove")
def remove_workspace_member(workspace_id, member_id):
    workspace, actor = member_workspace(workspace_id)
    membership = db.session.get(WorkspaceMember, member_id)
    if membership is None or membership.workspace_id != workspace.id:
        abort(404)
    remove_member(workspace, actor, membership)
    db.session.commit()
    flash("Member removed.", "success")
    return redirect(url_for("home"))
