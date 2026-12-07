"""All task-related database queries live here, so the controller never
touches SQLAlchemy directly."""
from datetime import date, timedelta

from sqlalchemy import or_

from app.extensions import db
from app.models.board import BoardColumn
from app.models.task import Label, Task, TaskAssignee
from app.models.workspace import WorkspaceMember


def get_task(task_id):
    return db.session.get(Task, task_id)


def get_column(column_id):
    return db.session.get(BoardColumn, column_id)


def create_task(title, description, priority, due_date, column_id, created_by):
    task = Task(title=title, description=description, priority=priority,
                due_date=due_date, column_id=column_id, created_by=created_by)
    db.session.add(task)
    db.session.commit()
    return task


def update_task(task, title, description, priority, due_date):
    task.title = title
    task.description = description
    task.priority = priority
    task.due_date = due_date
    db.session.commit()
    return task


def delete_task(task):
    db.session.delete(task)
    db.session.commit()


def move_task(task, column_id):
    task.change_status(column_id)
    db.session.commit()


def set_assignees(task, user_ids):
    """Replace the task's assignees. Returns the list of newly added ids."""
    old = set(task.assignee_ids)
    new = set(user_ids)
    for link in list(task.assignee_links):
        if link.user_id not in new:
            db.session.delete(link)
    for uid in new - old:
        db.session.add(TaskAssignee(task_id=task.id, user_id=uid))
    db.session.commit()
    return sorted(new - old)


def workspace_member_ids(workspace_id):
    rows = WorkspaceMember.query.filter_by(workspace_id=workspace_id).all()
    return {r.user_id for r in rows}


def set_labels(task, names):
    """Attach labels by name, creating the ones that do not exist yet."""
    labels = []
    for name in names:
        label = Label.query.filter_by(
            workspace_id=task.workspace_id, name=name).first()
        if label is None:
            label = Label(workspace_id=task.workspace_id, name=name)
            db.session.add(label)
        labels.append(label)
    task.labels = labels
    db.session.commit()


def search_tasks(board, q=None, column_id=None, priority=None,
                 due=None, label=None, assignee_id=None):
    """Text search plus filters, limited to one board."""
    query = (Task.query.join(BoardColumn, Task.column_id == BoardColumn.id)
             .filter(BoardColumn.board_id == board.id))
    if q:
        like = f"%{q}%"
        query = query.filter(or_(Task.title.ilike(like),
                                 Task.description.ilike(like)))
    if column_id:
        query = query.filter(Task.column_id == column_id)
    if priority:
        query = query.filter(Task.priority == priority)
    if label:
        query = query.filter(Task.labels.any(Label.name == label))
    if assignee_id:
        query = query.filter(Task.assignee_links.any(
            TaskAssignee.user_id == assignee_id))
    today = date.today()
    if due == "overdue":
        query = query.filter(Task.due_date < today,
                             db.func.lower(BoardColumn.title) != "done")
    elif due == "today":
        query = query.filter(Task.due_date == today)
    elif due == "week":
        query = query.filter(Task.due_date >= today,
                             Task.due_date <= today + timedelta(days=7))
    elif due == "none":
        query = query.filter(Task.due_date.is_(None))
    return query.order_by(Task.due_date.is_(None), Task.due_date,
                          Task.id).all()
