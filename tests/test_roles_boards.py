import pytest
from extensions import db
from models import Workspace, WorkspaceMember, Board, BoardColumn, Task, User


def _role(app, user_id):
    with app.app_context():
        return WorkspaceMember.find(1, user_id).role


def _titles(app, board_id=1):
    with app.app_context():
        return [c.title for c in db.session.get(Board, board_id).ordered_columns()]


@pytest.fixture
def board(app):
    """A board in workspace 1 (leader = user 1, member = user 2)."""
    with app.app_context():
        b = Board.create(db.session.get(Workspace, 1), "Sprint", "d")
        db.session.commit()
        return b.id


# ---------- FR-07: workspace roles ----------
def test_leader_changes_member_role(client, app):
    r = client.post("/workspaces/1/members/2/role", data={"role": "viewer"})
    assert r.status_code == 302
    assert _role(app, 2) == "viewer"


def test_leader_can_promote_to_leader(client, app):
    client.post("/workspaces/1/members/2/role", data={"role": "leader"})
    assert _role(app, 2) == "leader"


def test_new_permissions_apply_on_next_request(client, app, login_as):
    client.post("/workspaces/1/members/2/role", data={"role": "leader"})
    login_as(2)
    assert client.post("/workspaces/1/edit", data={"name": "By2", "description": ""}).status_code == 302


def test_invalid_role_rejected(client, app):
    client.post("/workspaces/1/members/2/role", data={"role": "admin"})
    assert _role(app, 2) == "member"


def test_member_cannot_elevate_self(client, app, login_as):
    login_as(2)
    r = client.post("/workspaces/1/members/2/role", data={"role": "leader"})
    assert r.status_code == 403
    assert _role(app, 2) == "member"


def test_non_member_cannot_change_roles(client, login_as):
    login_as(3)
    assert client.post("/workspaces/1/members/2/role", data={"role": "viewer"}).status_code == 404


def test_owner_role_cannot_change(client, app):
    client.post("/workspaces/1/members/1/role", data={"role": "viewer"})
    assert _role(app, 1) == "leader"


def test_role_change_for_nonmember_changes_nothing(client, app):
    client.post("/workspaces/1/members/3/role", data={"role": "viewer"})
    with app.app_context():
        assert WorkspaceMember.find(1, 3) is None


# ---------- FR-08: boards ----------
def test_leader_creates_board_with_default_columns(client, app):
    r = client.post("/workspaces/1/boards/new", data={"name": "Sprint 1", "description": "x"})
    assert r.status_code == 302
    with app.app_context():
        b = Board.query.one()
        assert b.workspace_id == 1
        assert [c.title for c in b.ordered_columns()] == ["To Do", "In Progress", "Done"]


def test_create_board_rejects_empty_name(client, app):
    r = client.post("/workspaces/1/boards/new", data={"name": "  ", "description": ""})
    assert r.status_code == 200
    assert b"Name is required" in r.data
    with app.app_context():
        assert Board.query.count() == 0


def test_member_cannot_create_board(client, app, login_as):
    login_as(2)
    assert client.post("/workspaces/1/boards/new", data={"name": "X"}).status_code == 403
    with app.app_context():
        assert Board.query.count() == 0


def test_non_member_cannot_see_board(client, board, login_as):
    login_as(3)
    assert client.get(f"/workspaces/1/boards/{board}").status_code == 404


def test_member_can_view_board_and_workspace_lists_it(client, board, login_as):
    login_as(2)
    assert client.get(f"/workspaces/1/boards/{board}").status_code == 200
    assert b"Sprint" in client.get("/workspaces/1").data


def test_board_from_other_workspace_is_404(client, app, board):
    with app.app_context():
        from models import User
        other = Workspace.create("Other", "", owner=db.session.get(User, 3))
        db.session.commit()
        wid = other.id
    # user 1 leads workspace 1 but is not a member of workspace `wid`
    assert client.get(f"/workspaces/{wid}/boards/{board}").status_code == 404


def test_board_url_with_wrong_workspace_is_404(client, app, board, login_as):
    with app.app_context():
        from models import User
        other = Workspace.create("Other", "", owner=db.session.get(User, 1))
        db.session.commit()
        wid = other.id
    # user 1 IS a member of `wid`, but the board belongs to workspace 1
    assert client.get(f"/workspaces/{wid}/boards/{board}").status_code == 404


def test_leader_edits_board(client, app, board):
    r = client.post(f"/workspaces/1/boards/{board}/edit", data={"name": "Renamed", "description": "n"})
    assert r.status_code == 302
    with app.app_context():
        assert db.session.get(Board, board).name == "Renamed"


def test_edit_board_rejects_empty_name(client, app, board):
    r = client.post(f"/workspaces/1/boards/{board}/edit", data={"name": "", "description": ""})
    assert r.status_code == 200
    with app.app_context():
        assert db.session.get(Board, board).name == "Sprint"


def test_member_cannot_edit_or_delete_board(client, app, board, login_as):
    login_as(2)
    assert client.post(f"/workspaces/1/boards/{board}/edit", data={"name": "H"}).status_code == 403
    assert client.post(f"/workspaces/1/boards/{board}/delete").status_code == 403
    with app.app_context():
        assert db.session.get(Board, board) is not None


def test_delete_board_needs_confirmation_then_deletes_columns(client, app, board):
    assert client.get(f"/workspaces/1/boards/{board}/delete").status_code == 200
    with app.app_context():
        assert db.session.get(Board, board) is not None
    assert client.post(f"/workspaces/1/boards/{board}/delete").status_code == 302
    with app.app_context():
        assert db.session.get(Board, board) is None
        assert BoardColumn.query.count() == 0


def test_deleting_workspace_deletes_boards(client, app, board):
    client.post("/workspaces/1/delete")
    with app.app_context():
        assert Board.query.count() == 0
        assert BoardColumn.query.count() == 0


# ---------- FR-09: stages ----------
def test_add_column_goes_last(client, app, board):
    client.post(f"/workspaces/1/boards/{board}/columns/add", data={"title": "Review"})
    assert _titles(app) == ["To Do", "In Progress", "Done", "Review"]


def test_add_column_rejects_empty(client, app, board):
    client.post(f"/workspaces/1/boards/{board}/columns/add", data={"title": " "})
    assert len(_titles(app)) == 3


def test_rename_column(client, app, board):
    client.post(f"/workspaces/1/boards/{board}/columns/1/rename", data={"title": "Backlog"})
    assert _titles(app)[0] == "Backlog"


def test_rename_rejects_empty(client, app, board):
    client.post(f"/workspaces/1/boards/{board}/columns/1/rename", data={"title": ""})
    assert _titles(app)[0] == "To Do"


def test_move_column_down_and_up(client, app, board):
    client.post(f"/workspaces/1/boards/{board}/columns/1/move/down")
    assert _titles(app) == ["In Progress", "To Do", "Done"]
    client.post(f"/workspaces/1/boards/{board}/columns/1/move/up")
    assert _titles(app) == ["To Do", "In Progress", "Done"]


def test_move_first_column_up_is_noop(client, app, board):
    client.post(f"/workspaces/1/boards/{board}/columns/1/move/up")
    assert _titles(app) == ["To Do", "In Progress", "Done"]


def test_move_with_bad_direction_404(client, board):
    assert client.post(f"/workspaces/1/boards/{board}/columns/1/move/sideways").status_code == 404


def test_member_cannot_change_stages(client, app, board, login_as):
    login_as(2)
    assert client.post(f"/workspaces/1/boards/{board}/columns/add", data={"title": "X"}).status_code == 403
    assert client.post(f"/workspaces/1/boards/{board}/columns/1/rename", data={"title": "X"}).status_code == 403
    assert client.post(f"/workspaces/1/boards/{board}/columns/1/move/down").status_code == 403
    assert client.post(f"/workspaces/1/boards/{board}/columns/1/delete").status_code == 403
    assert _titles(app) == ["To Do", "In Progress", "Done"]


def test_delete_empty_column_renumbers(client, app, board):
    assert client.post(f"/workspaces/1/boards/{board}/columns/2/delete").status_code == 302
    assert _titles(app) == ["To Do", "Done"]
    with app.app_context():
        assert [c.position for c in db.session.get(Board, board).ordered_columns()] == [0, 1]


def test_cannot_delete_last_column(client, app, board):
    client.post(f"/workspaces/1/boards/{board}/columns/1/delete")
    client.post(f"/workspaces/1/boards/{board}/columns/2/delete")
    r = client.post(f"/workspaces/1/boards/{board}/columns/3/delete")
    assert r.status_code == 200
    assert _titles(app) == ["Done"]


def test_column_of_another_board_is_404(client, app, board):
    with app.app_context():
        b2 = Board.create(db.session.get(Workspace, 1), "Other", "")
        db.session.commit()
        foreign = b2.columns[0].id
    assert client.post(f"/workspaces/1/boards/{board}/columns/{foreign}/rename", data={"title": "X"}).status_code == 404


# Stage deletion uses the production Task model. A second relationship/backref
# named `tasks` would collide with BoardColumn.tasks during mapper configuration.
@pytest.fixture
def board_with_task(app, board):
    with app.app_context():
        db.session.add(Task(title="Keep me", column_id=1, created_by=1))
        db.session.commit()
    return board


def test_delete_column_with_tasks_requires_destination(client, app, board_with_task):
    r = client.post(f"/workspaces/1/boards/{board_with_task}/columns/1/delete", data={})
    assert r.status_code == 200
    assert b"contains tasks" in r.data
    assert _titles(app)[0] == "To Do"
    with app.app_context():
        assert Task.query.one().column_id == 1


def test_delete_column_with_tasks_moves_them(client, app, board_with_task):
    r = client.post(f"/workspaces/1/boards/{board_with_task}/columns/1/delete", data={"destination": 2})
    assert r.status_code == 302
    assert _titles(app) == ["In Progress", "Done"]
    with app.app_context():
        assert Task.query.one().column_id == 2


def test_cannot_move_tasks_to_same_or_foreign_column(client, app, board_with_task):
    client.post(f"/workspaces/1/boards/{board_with_task}/columns/1/delete", data={"destination": 1})
    client.post(f"/workspaces/1/boards/{board_with_task}/columns/1/delete", data={"destination": 999})
    assert _titles(app)[0] == "To Do"
    with app.app_context():
        assert Task.query.one().column_id == 1

def test_board_column_tasks_relationship_uses_production_task_model(app, board):
    with app.app_context():
        column=db.session.get(Board,board).ordered_columns()[0]
        task=Task(title='Mapped task',column=column,creator=db.session.get(User,1))
        db.session.add(task); db.session.commit()
        assert column.tasks == [task]
