from extensions import db
from models import Workspace, WorkspaceMember


def _count(app):
    with app.app_context():
        return WorkspaceMember.query.filter_by(workspace_id=1).count()


def _has(app, user_id):
    with app.app_context():
        return WorkspaceMember.find(1, user_id) is not None


# ---------- FR-05: workspace management ----------
def test_create_workspace_makes_creator_leader(client, app, login_as):
    login_as(3)
    r = client.post("/workspaces/new", data={"name": "Mine", "description": "x"})
    assert r.status_code == 302

    with app.app_context():
        ws = Workspace.query.filter_by(name="Mine").one()
        assert WorkspaceMember.find(ws.id, 3).is_leader()


def test_create_rejects_empty_name(client, app):
    r = client.post("/workspaces/new", data={"name": "   ", "description": ""})
    assert r.status_code == 200
    assert b"Name is required" in r.data

    with app.app_context():
        assert Workspace.query.count() == 1


def test_list_shows_only_my_workspaces(client, login_as):
    login_as(3)
    assert b"Team A" not in client.get("/workspaces/").data

    login_as(2)
    assert b"Team A" in client.get("/workspaces/").data


def test_non_member_gets_404(client, login_as):
    login_as(3)
    assert client.get("/workspaces/1").status_code == 404
    assert client.post("/workspaces/1/delete").status_code == 404


def test_member_can_view_but_not_edit_or_delete(client, app, login_as):
    login_as(2)
    assert client.get("/workspaces/1").status_code == 200
    assert client.post("/workspaces/1/edit", data={"name": "Hack"}).status_code == 403
    assert client.post("/workspaces/1/delete").status_code == 403

    with app.app_context():
        assert db.session.get(Workspace, 1).name == "Team A"


def test_leader_can_edit(client, app):
    r = client.post("/workspaces/1/edit", data={"name": "Renamed", "description": "d"})
    assert r.status_code == 302

    with app.app_context():
        assert db.session.get(Workspace, 1).name == "Renamed"


def test_edit_rejects_empty_name(client, app):
    r = client.post("/workspaces/1/edit", data={"name": "", "description": "d"})
    assert r.status_code == 200
    assert b"Name is required" in r.data

    with app.app_context():
        assert db.session.get(Workspace, 1).name == "Team A"


def test_delete_needs_confirmation_then_deletes(client, app):
    # GET only shows the confirmation page, nothing is deleted
    assert client.get("/workspaces/1/delete").status_code == 200
    with app.app_context():
        assert db.session.get(Workspace, 1) is not None

    # POST (clicking "Yes, delete it") deletes it and its memberships
    assert client.post("/workspaces/1/delete").status_code == 302
    with app.app_context():
        assert db.session.get(Workspace, 1) is None
        assert WorkspaceMember.query.count() == 0


# ---------- FR-06: add member ----------
def test_leader_adds_registered_user(client, app):
    client.post("/workspaces/1/members/add", data={"email": "u3@t.com"})
    assert _has(app, 3)
    with app.app_context():
        assert WorkspaceMember.find(1, 3).role == "member"


def test_add_email_is_case_insensitive(client, app):
    client.post("/workspaces/1/members/add", data={"email": "  U3@T.com "})
    assert _has(app, 3)


def test_add_unknown_email_creates_nothing(client, app):
    client.post("/workspaces/1/members/add", data={"email": "nobody@t.com"})
    assert _count(app) == 2


def test_add_duplicate_member_rejected(client, app):
    client.post("/workspaces/1/members/add", data={"email": "u2@t.com"})
    assert _count(app) == 2


def test_add_empty_email_rejected(client, app):
    client.post("/workspaces/1/members/add", data={"email": ""})
    assert _count(app) == 2


def test_regular_member_cannot_add(client, app, login_as):
    login_as(2)
    r = client.post("/workspaces/1/members/add", data={"email": "u3@t.com"})
    assert r.status_code == 403
    assert not _has(app, 3)


def test_non_member_cannot_add(client, app, login_as):
    login_as(3)
    r = client.post("/workspaces/1/members/add", data={"email": "u3@t.com"})
    assert r.status_code == 404


# ---------- FR-06: remove member ----------
def test_leader_removes_member(client, app):
    client.post("/workspaces/1/members/2/remove")
    assert not _has(app, 2)


def test_removed_member_loses_access(client, app, login_as):
    client.post("/workspaces/1/members/2/remove")
    login_as(2)
    assert client.get("/workspaces/1").status_code == 404


def test_owner_cannot_be_removed(client, app):
    client.post("/workspaces/1/members/1/remove")
    assert _has(app, 1)


def test_regular_member_cannot_remove(client, app, login_as):
    login_as(2)
    r = client.post("/workspaces/1/members/1/remove")
    assert r.status_code == 403
    assert _has(app, 1)


def test_remove_nonmember_changes_nothing(client, app):
    client.post("/workspaces/1/members/3/remove")
    assert _count(app) == 2