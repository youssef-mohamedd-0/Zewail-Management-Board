from datetime import date, datetime

from flask import (Blueprint, abort, flash, redirect, render_template,
                   request, session, url_for)

from app.extensions import db
from app.models.board import Board
from app.models.task import PRIORITIES
from app.models.workspace import WorkspaceMember
from app.repositories import task_repository as repo
from app.services.hooks import log_activity, notify

task_bp = Blueprint("tasks", __name__, url_prefix="/tasks")


def current_user_id():
    uid = session.get("user_id")
    if uid is None:
        abort(401)
    return uid


def require_member(workspace_id):
    """Server-side membership check."""
    member = WorkspaceMember.find(workspace_id, current_user_id())
    if member is None:
        abort(403)
    return member


def require_editor(workspace_id):
    member = require_member(workspace_id)
    if member.role == "viewer":
        abort(403)
    return member


def parse_due_date(raw):
    """Returns (date or None, error message or None)."""
    raw = (raw or "").strip()
    if not raw:
        return None, None
    try:
        return datetime.strptime(raw, "%Y-%m-%d").date(), None
    except ValueError:
        return None, "Due date must look like 2026-12-31."


def parse_labels(raw):
    names = {n.strip() for n in (raw or "").split(",") if n.strip()}
    return sorted(names)


def validate_task_form(form):
    """Shared validation for create and edit. Returns (clean, errors)."""
    errors = []
    title = form.get("title", "").strip()
    if not title:
        errors.append("Task title is required.")
    elif len(title) > 150:
        errors.append("Task title must be 150 characters or fewer.")
    priority = form.get("priority", "Medium")
    if priority not in PRIORITIES:
        errors.append("Priority must be Low, Medium, High or Urgent.")
    due, err = parse_due_date(form.get("due_date"))
    if err:
        errors.append(err)
    clean = {"title": title, "description": form.get("description", "").strip(),
             "priority": priority, "due_date": due}
    return clean, errors


def apply_assignees(task, form, actor_id):
    """Only a leader assigns, and only workspace members."""
    if "assignees" not in form and not form.getlist("assignees"):
        return []
    if not WorkspaceMember.is_leader(task.workspace_id, actor_id):
        return []
    ids = {int(i) for i in form.getlist("assignees") if i.isdigit()}
    if not ids <= repo.workspace_member_ids(task.workspace_id):
        raise ValueError("You can only assign people who are in this workspace.")
    added = repo.set_assignees(task, ids)
    for uid in added:
        notify(uid, f'You were assigned to "{task.title}"', task.id)
    return added


@task_bp.route("/board/<int:board_id>")
def show_board(board_id):
    board = db.session.get(Board, board_id) or abort(404)
    member = require_member(board.workspace_id)
    filters = {
        "q": request.args.get("q", "").strip(),
        "column_id": request.args.get("column_id", type=int),
        "priority": request.args.get("priority", ""),
        "due": request.args.get("due", ""),
        "label": request.args.get("label", ""),
    }
    tasks = repo.search_tasks(board, **filters)
    by_column = {c.id: [] for c in board.columns}
    for t in tasks:
        by_column[t.column_id].append(t)
    members = (WorkspaceMember.query
               .filter_by(workspace_id=board.workspace_id).all())
    return render_template(
        "board/kanban.html", board=board, by_column=by_column,
        filters=filters, filtered=any(filters.values()),
        priorities=PRIORITIES, members=members,
        is_leader=member.role == "leader", can_edit=member.role != "viewer")


@task_bp.route("/create", methods=["POST"])
def create_task():
    column = repo.get_column(request.form.get("column_id", type=int)) or abort(404)
    board = column.board
    uid = current_user_id()
    require_editor(board.workspace_id)

    clean, errors = validate_task_form(request.form)
    if errors:
        for e in errors:
            flash(e, "danger")
        return redirect(url_for("tasks.show_board", board_id=board.id))

    task = repo.create_task(column_id=column.id, created_by=uid, **clean)
    repo.set_labels(task, parse_labels(request.form.get("labels")))
    try:
        apply_assignees(task, request.form, uid)
    except ValueError as e:
        flash(str(e), "warning")
    log_activity(uid, "created task", "task", task.id)
    flash("Task created.", "success")
    return redirect(url_for("tasks.show_board", board_id=board.id))


@task_bp.route("/<int:task_id>")
def show_task(task_id):
    task = repo.get_task(task_id) or abort(404)
    member = require_member(task.workspace_id)
    members = (WorkspaceMember.query
               .filter_by(workspace_id=task.workspace_id).all())
    return render_template(
        "task/details.html", task=task, priorities=PRIORITIES,
        members=members, is_leader=member.role == "leader",
        can_edit=member.role != "viewer")


@task_bp.route("/<int:task_id>/edit", methods=["POST"])
def edit_task(task_id):
    task = repo.get_task(task_id) or abort(404)
    uid = current_user_id()
    require_editor(task.workspace_id)

    clean, errors = validate_task_form(request.form)
    if errors:
        for e in errors:
            flash(e, "danger")
        return redirect(url_for("tasks.show_task", task_id=task.id))

    repo.update_task(task, **clean)
    repo.set_labels(task, parse_labels(request.form.get("labels")))
    try:
        apply_assignees(task, request.form, uid)
    except ValueError as e:
        flash(str(e), "warning")
    log_activity(uid, "edited task", "task", task.id)
    flash("Task saved.", "success")
    return redirect(url_for("tasks.show_task", task_id=task.id))


@task_bp.route("/<int:task_id>/delete", methods=["POST"])
def delete_task(task_id):
    task = repo.get_task(task_id) or abort(404)
    uid = current_user_id()
    member = require_editor(task.workspace_id)
    if member.role != "leader" and task.created_by != uid:
        abort(403)
    board_id, task_title, tid = task.board.id, task.title, task.id
    repo.delete_task(task)
    log_activity(uid, f'deleted task "{task_title}"', "task", tid)
    flash("Task deleted.", "success")
    return redirect(url_for("tasks.show_board", board_id=board_id))


@task_bp.route("/<int:task_id>/assign", methods=["POST"])
def assign_task(task_id):
    task = repo.get_task(task_id) or abort(404)
    uid = current_user_id()
    require_member(task.workspace_id)
    if not WorkspaceMember.is_leader(task.workspace_id, uid):
        abort(403)
    try:
        ids = {int(i) for i in request.form.getlist("assignees") if i.isdigit()}
        if not ids <= repo.workspace_member_ids(task.workspace_id):
            raise ValueError("You can only assign people who are in this workspace.")
        added = repo.set_assignees(task, ids)
        for new_uid in added:
            notify(new_uid, f'You were assigned to "{task.title}"', task.id)
        log_activity(uid, "assigned task", "task", task.id)
        flash("Assignees updated.", "success")
    except ValueError as e:
        flash(str(e), "danger")
    return redirect(url_for("tasks.show_task", task_id=task.id))


@task_bp.route("/<int:task_id>/move", methods=["POST"])
def move_task(task_id):
    task = repo.get_task(task_id) or abort(404)
    uid = current_user_id()
    member = require_editor(task.workspace_id)
    if member.role != "leader" and uid not in task.assignee_ids:
        abort(403)
    column = repo.get_column(request.form.get("column_id", type=int))
    if column is None or column.board_id != task.board.id:
        flash("Pick a column that belongs to this board.", "danger")
    else:
        repo.move_task(task, column.id)
        log_activity(uid, f'moved task to "{column.title}"', "task", task.id)
        flash(f'Moved to "{column.title}".', "success")
    return redirect(request.referrer or
                    url_for("tasks.show_board", board_id=task.board.id))
