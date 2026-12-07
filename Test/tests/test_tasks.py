from datetime import date, timedelta

import pytest

from app import create_app
from app.extensions import db
from app.models.board import Board, BoardColumn
from app.models.task import Task
from app.models.user import User
from app.models.workspace import Workspace, WorkspaceMember
from config import TestConfig


@pytest.fixture
def app():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        users = [User(name=n, email=f"{n}@z.edu") for n in
                 ("lead", "member", "other", "viewer", "outsider")]
        db.session.add_all(users)
        db.session.flush()
        ws = Workspace(name="WS", owner_id=users[0].id)
        db.session.add(ws)
        db.session.flush()
        for u, role in zip(users[:4], ["leader", "member", "member", "viewer"]):
            db.session.add(WorkspaceMember(workspace_id=ws.id, user_id=u.id, role=role))
        board = Board(name="B", workspace_id=ws.id)
        db.session.add(board)
        db.session.flush()
        cols = [BoardColumn(title=t, position=i, board_id=board.id)
                for i, t in enumerate(("To Do", "In Progress", "Done"))]
        db.session.add_all(cols)
        db.session.commit()
        yield app
        db.session.remove()
        db.drop_all()


def as_user(app, user_id):
    c = app.test_client()
    with c.session_transaction() as s:
        s["user_id"] = user_id
    return c


@pytest.fixture
def ids(app):
    cols = BoardColumn.query.order_by(BoardColumn.position).all()
    return {"todo": cols[0].id, "doing": cols[1].id, "done": cols[2].id,
            "board": Board.query.first().id,
            "lead": 1, "member": 2, "other": 3, "viewer": 4, "outsider": 5}


from app.models.task import Task, TaskAssignee


def make_task(ids, **kw):
    t = Task(title=kw.pop("title", "T"), column_id=kw.pop("column_id", ids["todo"]),
             created_by=kw.pop("created_by", ids["lead"]), **kw)
    db.session.add(t)
    db.session.commit()
    return t


def test_create_task_requires_title(app, ids):
    c = as_user(app, ids["lead"])
    c.post("/tasks/create", data={"title": " ", "column_id": ids["todo"]})
    assert Task.query.count() == 0
    c.post("/tasks/create", data={"title": "Write SRS", "column_id": ids["todo"],
                                  "priority": "High"})
    assert Task.query.one().title == "Write SRS"


def test_viewer_and_outsider_cannot_create(app, ids):
    for who in ("viewer", "outsider"):
        r = as_user(app, ids[who]).post(
            "/tasks/create", data={"title": "x", "column_id": ids["todo"]})
        assert r.status_code == 403
    assert Task.query.count() == 0


def test_delete_task_removes_assignees(app, ids):
    t = make_task(ids)
    db.session.add(TaskAssignee(task_id=t.id, user_id=ids["member"]))
    db.session.commit()
    as_user(app, ids["lead"]).post(f"/tasks/{t.id}/delete")
    assert Task.query.count() == 0
    assert TaskAssignee.query.count() == 0


def test_assign_only_workspace_members_and_only_leader(app, ids):
    t = make_task(ids)
    assert as_user(app, ids["member"]).post(
        f"/tasks/{t.id}/assign", data={"assignees": [ids["other"]]}).status_code == 403
    as_user(app, ids["lead"]).post(
        f"/tasks/{t.id}/assign", data={"assignees": [ids["member"], ids["outsider"]]})
    assert t.assignee_ids == []
    as_user(app, ids["lead"]).post(
        f"/tasks/{t.id}/assign", data={"assignees": [ids["member"], ids["other"]]})
    assert sorted(t.assignee_ids) == [ids["member"], ids["other"]]


def test_priority_validation_and_overdue(app, ids):
    c = as_user(app, ids["lead"])
    c.post("/tasks/create", data={"title": "bad", "column_id": ids["todo"],
                                  "priority": "Critical"})
    assert Task.query.count() == 0
    late = make_task(ids, due_date=date.today() - timedelta(days=1))
    done = make_task(ids, due_date=date.today() - timedelta(days=1),
                     column_id=ids["done"])
    assert late.is_overdue is True
    assert done.is_overdue is False


def test_move_permissions(app, ids):
    t = make_task(ids)
    db.session.add(TaskAssignee(task_id=t.id, user_id=ids["member"]))
    db.session.commit()
    assert as_user(app, ids["other"]).post(
        f"/tasks/{t.id}/move", data={"column_id": ids["doing"]}).status_code == 403
    as_user(app, ids["member"]).post(
        f"/tasks/{t.id}/move", data={"column_id": ids["doing"]})
    assert db.session.get(Task, t.id).column_id == ids["doing"]


def test_labels(app, ids):
    as_user(app, ids["lead"]).post("/tasks/create", data={
        "title": "Fix login", "column_id": ids["todo"], "labels": "Bug, Urgent, Bug"})
    assert sorted(l.name for l in Task.query.one().labels) == ["Bug", "Urgent"]


def test_search_and_filter(app, ids):
    make_task(ids, title="Write report", priority="High")
    make_task(ids, title="Draw diagram", priority="Low",
              due_date=date.today() - timedelta(days=3))
    c = as_user(app, ids["lead"])
    body = c.get(f"/tasks/board/{ids['board']}?q=report").get_data(as_text=True)
    assert "Write report" in body and "Draw diagram" not in body
    body = c.get(f"/tasks/board/{ids['board']}?due=overdue").get_data(as_text=True)
    assert "Draw diagram" in body and "Write report" not in body
    body = c.get(f"/tasks/board/{ids['board']}?priority=High").get_data(as_text=True)
    assert "Write report" in body and "Draw diagram" not in body
    assert as_user(app, ids["outsider"]).get(
        f"/tasks/board/{ids['board']}").status_code == 403
