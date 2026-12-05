"""Task checklist routes using the temporary demo identity."""

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from .extensions import db
from .models import ChecklistItem, Task, User, WorkspaceMember
from .services.collaboration import record_activity

checklists_bp = Blueprint("checklists", __name__)
MAX_ITEM_LENGTH = 300


def _demo_user() -> User:
    user = User.query.filter_by(email="demo@example.com").first()
    if user is None:
        abort(500, "Run the seed-demo command first.")
    return user


def _member_task(task_id: int) -> tuple[Task, User]:
    task = db.session.get(Task, task_id)
    if task is None:
        abort(404)

    user = _demo_user()
    membership = WorkspaceMember.query.filter_by(
        workspace_id=task.stage.board.workspace_id,
        user_id=user.id,
    ).first()
    if membership is None:
        abort(403)
    return task, user


def _item_and_task(item_id: int) -> tuple[ChecklistItem, Task, User]:
    item = db.session.get(ChecklistItem, item_id)
    if item is None:
        abort(404)
    task, user = _member_task(item.task_id)
    return item, task, user


@checklists_bp.route("/tasks/<int:task_id>/checklist", methods=["GET", "POST"])
def task_checklist(task_id: int):
    task, user = _member_task(task_id)

    if request.method == "POST":
        text = request.form.get("text", "").strip()
        if not text:
            flash("Checklist item cannot be empty.", "error")
        elif len(text) > MAX_ITEM_LENGTH:
            flash("Checklist item cannot be longer than 300 characters.", "error")
        else:
            item = ChecklistItem(
                task_id=task.id,
                created_by_id=user.id,
                text=text,
                position=len(task.checklist_items) + 1,
            )
            db.session.add(item)
            db.session.flush()
            record_activity(
                workspace_id=task.stage.board.workspace_id,
                actor_id=user.id,
                action="created",
                entity_type="checklist_item",
                entity_id=item.id,
                detail=f"Added checklist item to task: {task.title}",
            )
            db.session.commit()
            flash("Checklist item added.", "success")
            return redirect(url_for("checklists.task_checklist", task_id=task.id))

    items = sorted(task.checklist_items, key=lambda item: (item.position, item.id))
    return render_template(
        "checklists/task_checklist.html",
        task=task,
        items=items,
    )


@checklists_bp.post("/checklist-items/<int:item_id>/edit")
def edit_checklist_item(item_id: int):
    item, task, user = _item_and_task(item_id)
    text = request.form.get("text", "").strip()

    if not text:
        flash("Checklist item cannot be empty.", "error")
    elif len(text) > MAX_ITEM_LENGTH:
        flash("Checklist item cannot be longer than 300 characters.", "error")
    else:
        item.text = text
        record_activity(
            workspace_id=task.stage.board.workspace_id,
            actor_id=user.id,
            action="edited",
            entity_type="checklist_item",
            entity_id=item.id,
            detail=f"Edited a checklist item on task: {task.title}",
        )
        db.session.commit()
        flash("Checklist item updated.", "success")

    return redirect(url_for("checklists.task_checklist", task_id=task.id))


@checklists_bp.post("/checklist-items/<int:item_id>/toggle")
def toggle_checklist_item(item_id: int):
    item, task, user = _item_and_task(item_id)
    item.is_completed = not item.is_completed
    action = "completed" if item.is_completed else "reopened"
    record_activity(
        workspace_id=task.stage.board.workspace_id,
        actor_id=user.id,
        action=action,
        entity_type="checklist_item",
        entity_id=item.id,
        detail=f"{action.capitalize()} checklist item on task: {task.title}",
    )
    db.session.commit()
    return redirect(url_for("checklists.task_checklist", task_id=task.id))
