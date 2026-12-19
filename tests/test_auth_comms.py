"""Tests for profile/password/admin pages, notifications, reminders, SMTP retry, seed script
and the remaining task-controller paths. Added to raise coverage of previously untested code."""
import os
import smtplib
import sqlite3
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

import notifications
import reminders
from extensions import db
from models import (ActivityLog, Board, Comment, Notification, Task, User,
                    Workspace, WorkspaceMember)

PASSWORD = "StrongPass123!"
SRC = Path(__file__).resolve().parents[1] / "src"


def real_login(client, app, user_id=1, password=PASSWORD):
    """Log in through the real /login route (not the test stub)."""
    with app.app_context():
        user = db.session.get(User, user_id)
        user.set_password(password)
        db.session.commit()
        email = user.email
    return client.post("/login", data={"email": email, "password": password})


def make_task(app, title="Task", assignees=(), due=None, creator_id=1):
    with app.app_context():
        board = Board.create(db.session.get(Workspace, 1), "B", "")
        db.session.flush()
        task = Task(title=title, column=board.ordered_columns()[0],
                    creator=db.session.get(User, creator_id), due_date=due)
        for uid in assignees:
            task.assignees.append(db.session.get(User, uid))
        db.session.add(task)
        db.session.commit()
        return task.id, board.id


# ---------------------------------------------------------------- authentication
def test_register_rejects_short_password_and_mismatch(client, app):
    r = client.post("/register", data={"name": "Short", "email": "s@example.com",
                                       "password": "abc", "confirm": "abc"})
    assert r.status_code == 200
    r = client.post("/register", data={"name": "Mismatch", "email": "m@example.com",
                                       "password": PASSWORD, "confirm": "different123"})
    assert r.status_code == 200
    with app.app_context():
        assert User.find_by_email("s@example.com") is None
        assert User.find_by_email("m@example.com") is None


def test_register_rejects_invalid_email(client, app):
    r = client.post("/register", data={"name": "Bad Email", "email": "not-an-email",
                                       "password": PASSWORD, "confirm": PASSWORD})
    assert r.status_code == 200
    with app.app_context():
        assert User.query.filter_by(name="Bad Email").count() == 0


def test_registered_password_is_stored_hashed(client, app):
    client.post("/register", data={"name": "Hashed", "email": "hashed@example.com",
                                   "password": PASSWORD, "confirm": PASSWORD})
    with app.app_context():
        user = User.find_by_email("hashed@example.com")
        assert user.password_hash != PASSWORD
        assert user.password_hash.count("$") >= 2  # method$salt$hash format
        assert user.check_password(PASSWORD)


def test_login_with_wrong_password_and_unknown_email_fail(client, app):
    with app.app_context():
        u = db.session.get(User, 1); u.set_password(PASSWORD); db.session.commit()
    r = client.post("/login", data={"email": "u1@t.com", "password": "wrong-password"})
    assert r.status_code == 200 and b"incorrect" in r.data
    r = client.post("/login", data={"email": "nobody@t.com", "password": PASSWORD})
    assert r.status_code == 200 and b"incorrect" in r.data


def test_logged_in_user_is_redirected_from_login_and_register(client, app):
    assert real_login(client, app).status_code == 302
    assert client.get("/login").status_code == 302
    assert client.get("/register").status_code == 302


def test_protected_pages_redirect_anonymous_users_to_login(client):
    for url in ("/profile", "/profile/password", "/notifications", "/admin/users"):
        r = client.get(url)
        assert r.status_code == 302 and "/login" in r.headers["Location"], url


def test_logout_requires_post_and_ends_session(client, app):
    real_login(client, app)
    assert client.get("/logout").status_code == 405
    assert client.post("/logout").status_code == 302
    assert client.get("/profile").status_code == 302


# ---------------------------------------------------------------- profile / password
def test_profile_name_can_be_updated(client, app):
    real_login(client, app)
    assert client.get("/profile").status_code == 200
    assert client.post("/profile", data={"name": "Renamed User"}).status_code == 302
    with app.app_context():
        assert db.session.get(User, 1).name == "Renamed User"


def test_profile_rejects_too_short_name(client, app):
    real_login(client, app)
    r = client.post("/profile", data={"name": "A"})
    assert r.status_code == 200
    with app.app_context():
        assert db.session.get(User, 1).name == "User1"


def test_password_can_be_changed_and_is_rehashed(client, app):
    real_login(client, app)
    assert client.get("/profile/password").status_code == 200
    with app.app_context():
        old_hash = db.session.get(User, 1).password_hash
    r = client.post("/profile/password", data={"current_password": PASSWORD,
                                               "new_password": "BrandNewPass456!",
                                               "confirm": "BrandNewPass456!"})
    assert r.status_code == 302
    with app.app_context():
        user = db.session.get(User, 1)
        assert user.password_hash != old_hash
        assert user.check_password("BrandNewPass456!")
        assert not user.check_password(PASSWORD)


def test_password_change_rejects_wrong_current_password(client, app):
    real_login(client, app)
    r = client.post("/profile/password", data={"current_password": "not-my-password",
                                               "new_password": "BrandNewPass456!",
                                               "confirm": "BrandNewPass456!"})
    assert r.status_code == 200 and b"incorrect" in r.data
    with app.app_context():
        assert db.session.get(User, 1).check_password(PASSWORD)


def test_password_change_rejects_mismatch_and_short_password(client, app):
    real_login(client, app)
    assert client.post("/profile/password", data={"current_password": PASSWORD,
                                                  "new_password": "BrandNewPass456!",
                                                  "confirm": "Different456!"}).status_code == 200
    assert client.post("/profile/password", data={"current_password": PASSWORD,
                                                  "new_password": "short",
                                                  "confirm": "short"}).status_code == 200
    with app.app_context():
        assert db.session.get(User, 1).check_password(PASSWORD)


# ---------------------------------------------------------------- admin users
def test_non_admin_cannot_open_admin_users(client, app):
    real_login(client, app)
    assert client.get("/admin/users").status_code == 403
    assert client.post("/admin/users", data={"user_id": 2, "system_role": "admin"}).status_code == 403


def test_admin_can_list_and_change_system_roles(client, app):
    with app.app_context():
        db.session.get(User, 1).system_role = "admin"; db.session.commit()
    real_login(client, app)
    assert client.get("/admin/users").status_code == 200
    assert client.post("/admin/users", data={"user_id": 2, "system_role": "admin"}).status_code == 302
    with app.app_context():
        assert db.session.get(User, 2).system_role == "admin"


def test_admin_cannot_change_own_role_or_set_invalid_role(client, app):
    with app.app_context():
        db.session.get(User, 1).system_role = "admin"; db.session.commit()
    real_login(client, app)
    client.post("/admin/users", data={"user_id": 1, "system_role": "member"})
    client.post("/admin/users", data={"user_id": 2, "system_role": "superuser"})
    client.post("/admin/users", data={"user_id": 999, "system_role": "admin"})
    with app.app_context():
        assert db.session.get(User, 1).system_role == "admin"
        assert db.session.get(User, 2).system_role == "member"


# ---------------------------------------------------------------- notifications
def _add_notification(app, recipient_id, message="Hello", read=False):
    from datetime import datetime
    with app.app_context():
        n = Notification(recipient_id=recipient_id, message=message, kind="general",
                         read_at=datetime.utcnow() if read else None)
        db.session.add(n); db.session.commit()
        return n.id


def test_inbox_lists_only_own_notifications_and_filters_unread(client, app):
    _add_notification(app, 1, "Mine unread")
    _add_notification(app, 1, "Mine read", read=True)
    _add_notification(app, 2, "Someone else's")
    real_login(client, app)
    page = client.get("/notifications").data
    assert b"Mine unread" in page and b"Mine read" in page and b"Someone else" not in page
    unread_page = client.get("/notifications?unread=1").data
    assert b"Mine unread" in unread_page and b"Mine read" not in unread_page


def test_mark_notification_read(client, app):
    nid = _add_notification(app, 1)
    real_login(client, app)
    assert client.post(f"/notifications/{nid}/read").status_code == 302
    with app.app_context():
        assert db.session.get(Notification, nid).read_at is not None


def test_cannot_mark_other_users_or_missing_notification_read(client, app):
    nid = _add_notification(app, 2)
    real_login(client, app)
    assert client.post(f"/notifications/{nid}/read").status_code == 403
    assert client.post("/notifications/9999/read").status_code == 404
    with app.app_context():
        assert db.session.get(Notification, nid).read_at is None


def test_mark_all_read_only_affects_current_user(client, app):
    mine = _add_notification(app, 1); other = _add_notification(app, 2)
    real_login(client, app)
    assert client.post("/notifications/read-all").status_code == 302
    with app.app_context():
        assert db.session.get(Notification, mine).read_at is not None
        assert db.session.get(Notification, other).read_at is None


def test_activity_page_visible_to_members_only(client, app, login_as):
    with app.app_context():
        db.session.add(ActivityLog(workspace_id=1, actor_id=1, action="created", entity_type="task",
                                   entity_id=1, detail="Created visible entry"))
        db.session.commit()
    assert b"Created visible entry" in client.get("/workspaces/1/activity").data
    login_as(3)  # not a member of workspace 1
    assert client.get("/workspaces/1/activity").status_code == 404


# ---------------------------------------------------------------- SMTP retry (NFR-02)
@pytest.fixture
def smtp_env(monkeypatch):
    monkeypatch.setenv("SMTP_HOST", "smtp.invalid"); monkeypatch.setenv("SMTP_FROM", "noreply@example.com")
    monkeypatch.setenv("SMTP_PORT", "2525"); monkeypatch.delenv("SMTP_USERNAME", raising=False)
    monkeypatch.setattr(notifications.time, "sleep", lambda s: None)


class FakeSMTP:
    """Fails the first `fail_times` connections, then accepts messages."""
    instances = 0
    fail_times = 0
    sent = []

    def __init__(self, host, port, timeout=None):
        type(self).instances += 1
        if type(self).instances <= type(self).fail_times:
            raise smtplib.SMTPConnectError(421, "temporary failure")
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def starttls(self): pass
    def login(self, u, p): pass
    def send_message(self, msg): type(self).sent.append(msg)


def _fake_smtp(monkeypatch, fail_times):
    FakeSMTP.instances = 0; FakeSMTP.fail_times = fail_times; FakeSMTP.sent = []
    monkeypatch.setattr(notifications.smtplib, "SMTP", FakeSMTP)


def test_email_not_configured_returns_false(monkeypatch):
    monkeypatch.delenv("SMTP_HOST", raising=False); monkeypatch.delenv("SMTP_FROM", raising=False)
    assert notifications.send_notification_email("a@b.com", "S", "B") is False


def test_email_sent_on_first_attempt(smtp_env, monkeypatch):
    _fake_smtp(monkeypatch, fail_times=0)
    assert notifications.send_notification_email("a@b.com", "S", "B") is True
    assert FakeSMTP.instances == 1 and len(FakeSMTP.sent) == 1


def test_email_retries_transient_failures_then_succeeds(smtp_env, monkeypatch):
    _fake_smtp(monkeypatch, fail_times=2)
    assert notifications.send_notification_email("a@b.com", "S", "B") is True
    assert FakeSMTP.instances == 3 and len(FakeSMTP.sent) == 1


def test_email_gives_up_after_three_attempts_on_permanent_failure(smtp_env, monkeypatch):
    _fake_smtp(monkeypatch, fail_times=99)
    assert notifications.send_notification_email("a@b.com", "S", "B") is False
    assert FakeSMTP.instances == 3 and FakeSMTP.sent == []


def test_email_login_used_when_username_configured(smtp_env, monkeypatch):
    monkeypatch.setenv("SMTP_USERNAME", "user"); monkeypatch.setenv("SMTP_PASSWORD", "pw")
    _fake_smtp(monkeypatch, fail_times=0)
    assert notifications.send_notification_email("a@b.com", "S", "B") is True


# ---------------------------------------------------------------- due-date reminders
def test_reminders_created_for_tasks_due_today_or_tomorrow_once(app, monkeypatch):
    monkeypatch.delenv("SMTP_HOST", raising=False)
    make_task(app, "Due tomorrow", assignees=[2], due=date.today() + timedelta(days=1))
    with app.app_context():
        assert reminders.generate_due_reminders() == 1
        assert reminders.generate_due_reminders() == 0  # no duplicates on rerun
        n = Notification.query.filter_by(kind="due_reminder").one()
        assert n.recipient_id == 2 and "Due tomorrow" in n.message and n.created_at is not None


def test_reminders_skip_overdue_far_future_unassigned_and_undated(app):
    make_task(app, "Overdue", assignees=[2], due=date.today() - timedelta(days=1))
    make_task(app, "Far", assignees=[2], due=date.today() + timedelta(days=10))
    make_task(app, "Unassigned", assignees=[], due=date.today())
    make_task(app, "No date", assignees=[2], due=None)
    with app.app_context():
        assert reminders.generate_due_reminders() == 0
        assert Notification.query.count() == 0


def test_inbox_generates_reminders_for_logged_in_assignee(client, app):
    make_task(app, "Due today", assignees=[1], due=date.today())
    real_login(client, app)
    assert b"Due today" in client.get("/notifications").data


# ---------------------------------------------------------------- seed script
def _run_seed(tmp_path, password="SeedPass123!"):
    env = dict(os.environ, APP_ENV="development", DATABASE_URL=f"sqlite:///{(tmp_path / 'seed.db').as_posix()}")
    env.pop("SEED_PASSWORD", None)
    if password is not None: env["SEED_PASSWORD"] = password
    return subprocess.run([sys.executable, "seed.py"], cwd=SRC, env=env, capture_output=True, text=True, timeout=120)


def test_seed_requires_password(tmp_path):
    result = _run_seed(tmp_path, password=None)
    assert result.returncode != 0 and "SEED_PASSWORD" in (result.stderr + result.stdout)


def test_seed_is_idempotent(tmp_path):
    assert _run_seed(tmp_path).returncode == 0
    assert _run_seed(tmp_path).returncode == 0
    con = sqlite3.connect(tmp_path / "seed.db")
    try:
        counts = {t: con.execute(f"select count(*) from {t}").fetchone()[0]
                  for t in ("users", "workspaces", "boards", "tasks")}
        assert counts == {"users": 3, "workspaces": 1, "boards": 1, "tasks": 1}
        assert con.execute("select count(*) from users where password_hash like 'SeedPass%'").fetchone()[0] == 0
    finally:
        con.close()


# ---------------------------------------------------------------- remaining task paths
def test_task_detail_page_and_unknown_task_404(client, app):
    tid, _ = make_task(app, "Visible task")
    assert b"Visible task" in client.get(f"/workspaces/1/tasks/{tid}").data
    assert client.get("/workspaces/1/tasks/9999").status_code == 404


def test_leader_edits_task_and_assignment_is_logged_and_notified(client, app, monkeypatch):
    monkeypatch.delenv("SMTP_HOST", raising=False)
    tid, _ = make_task(app, "Original")
    assert client.get(f"/workspaces/1/tasks/{tid}/edit").status_code == 200
    r = client.post(f"/workspaces/1/tasks/{tid}/edit", data={
        "title": "Edited", "description": "New", "priority": "Urgent", "due_date": "2030-01-15",
        "assignees": ["2"], "labels": "Alpha, Beta"})
    assert r.status_code == 302
    with app.app_context():
        task = db.session.get(Task, tid)
        assert (task.title, task.priority, task.due_date) == ("Edited", "Urgent", date(2030, 1, 15))
        assert [u.id for u in task.assignees] == [2]
        assert {l.name for l in task.labels} == {"Alpha", "Beta"}
        assert ActivityLog.query.filter_by(action="assigned").count() == 1
        assert Notification.query.filter_by(recipient_id=2, kind="assignment").count() == 1


def test_edit_task_rejects_empty_title_and_unknown_assignee(client, app):
    tid, _ = make_task(app, "Keep me")
    assert client.post(f"/workspaces/1/tasks/{tid}/edit", data={"title": "", "priority": "Low"}).status_code == 200
    # user 3 is not a workspace member, so is not a valid choice
    assert client.post(f"/workspaces/1/tasks/{tid}/edit",
                       data={"title": "X", "priority": "Low", "assignees": ["3"]}).status_code == 200
    with app.app_context():
        assert db.session.get(Task, tid).title == "Keep me"


def test_member_cannot_change_assignees_when_editing(client, app, login_as):
    tid, _ = make_task(app, "Assigned to me", assignees=[2])
    login_as(2)
    # Adding someone else: not a valid choice for a non-leader, so the form is rejected unchanged.
    r = client.post(f"/workspaces/1/tasks/{tid}/edit",
                    data={"title": "Changed", "priority": "Low", "assignees": ["1", "2"]})
    assert r.status_code == 200
    # Removing the assignee list entirely changes assignments, which is forbidden for non-leaders.
    r = client.post(f"/workspaces/1/tasks/{tid}/edit",
                    data={"title": "Changed", "priority": "Low"})
    assert r.status_code == 403
    with app.app_context():
        task = db.session.get(Task, tid)
        assert task.title == "Assigned to me"
        assert [u.id for u in task.assignees] == [2]


def test_member_can_edit_own_task_keeping_assignees(client, app, login_as):
    tid, _ = make_task(app, "Assigned to me", assignees=[2])
    login_as(2)
    r = client.post(f"/workspaces/1/tasks/{tid}/edit",
                    data={"title": "Renamed by member", "priority": "High", "assignees": ["2"]})
    assert r.status_code == 302
    with app.app_context():
        assert db.session.get(Task, tid).title == "Renamed by member"


def test_viewer_cannot_edit_delete_comment_or_move(client, app, login_as):
    tid, bid = make_task(app, "Viewer target")
    with app.app_context():
        WorkspaceMember.find(1, 2).role = "viewer"; db.session.commit()
        target = Board.query.get(bid).ordered_columns()[1].id
    login_as(2)
    assert client.get(f"/workspaces/1/tasks/{tid}/edit").status_code == 403
    assert client.post(f"/workspaces/1/tasks/{tid}/delete").status_code == 403
    assert client.post(f"/workspaces/1/tasks/{tid}/comments", data={"body": "hi"}).status_code == 403
    assert client.post(f"/workspaces/1/tasks/{tid}/move", data={"column_id": target}).status_code == 403
    assert client.get(f"/workspaces/1/boards/{bid}/tasks/new").status_code == 403


def test_leader_deletes_task_and_it_is_logged(client, app):
    tid, _ = make_task(app, "Delete me")
    assert client.post(f"/workspaces/1/tasks/{tid}/delete").status_code == 302
    with app.app_context():
        assert db.session.get(Task, tid) is None
        assert ActivityLog.query.filter_by(action="deleted").count() == 1


def test_member_can_only_move_tasks_assigned_to_them(client, app, login_as):
    tid, bid = make_task(app, "Not mine")
    mine, _ = make_task(app, "Mine", assignees=[2])
    with app.app_context():
        target = Board.query.get(bid).ordered_columns()[1].id
    login_as(2)
    assert client.post(f"/workspaces/1/tasks/{tid}/move", data={"column_id": target}).status_code == 403
    assert client.post(f"/workspaces/1/tasks/{tid}/move", data={"column_id": 99999}).status_code == 400


def test_comment_notifies_other_assignees_and_can_be_edited_by_author_only(client, app, login_as):
    tid, _ = make_task(app, "Discuss", assignees=[2])
    client.post(f"/workspaces/1/tasks/{tid}/comments", data={"body": "First"})
    with app.app_context():
        assert Notification.query.filter_by(recipient_id=2, kind="comment").count() == 1
        cid = Comment.query.one().id
    assert client.post(f"/workspaces/1/comments/{cid}/edit", data={"body": "Edited"}).status_code == 302
    assert client.post(f"/workspaces/1/comments/{cid}/edit", data={"body": " "}).status_code == 400
    with app.app_context():
        c = db.session.get(Comment, cid); assert c.body == "Edited" and c.updated_at is not None
    login_as(2)
    assert client.post(f"/workspaces/1/comments/{cid}/edit", data={"body": "Hijack"}).status_code == 403
    assert client.post(f"/workspaces/1/comments/{cid}/delete").status_code == 403
    assert client.post("/workspaces/1/comments/9999/edit", data={"body": "x"}).status_code == 404


def test_checklist_add_validation_and_missing_items(client, app):
    tid, _ = make_task(app, "Checklist")
    assert client.post(f"/workspaces/1/tasks/{tid}/checklist", data={"text": "Step 1"}).status_code == 302
    assert client.post(f"/workspaces/1/tasks/{tid}/checklist", data={"text": " "}).status_code == 400
    assert client.post(f"/workspaces/1/tasks/{tid}/checklist", data={"text": "x" * 301}).status_code == 400
    assert client.post("/workspaces/1/checklist/9999/toggle").status_code == 404
    assert client.post("/workspaces/1/checklist/9999/edit", data={"text": "x"}).status_code == 404


# ---------------------------------------------------------------- board search / filters
def test_board_search_and_filters(client, app):
    tid, bid = make_task(app, "Fix login bug", due=date.today() - timedelta(days=2))
    with app.app_context():
        board = db.session.get(Board, bid)
        db.session.add(Task(title="Write docs", priority="Low", column=board.ordered_columns()[1],
                            creator=db.session.get(User, 1), due_date=date.today() + timedelta(days=3)))
        db.session.commit()
    base = f"/workspaces/1/boards/{bid}"
    page = client.get(f"{base}?q=login").data
    assert b"Fix login bug" in page and b"Write docs" not in page
    assert b"Write docs" in client.get(f"{base}?priority=Low").data
    assert b"Fix login bug" not in client.get(f"{base}?priority=Low").data
    assert b"Fix login bug" in client.get(f"{base}?due=overdue").data
    assert b"Write docs" not in client.get(f"{base}?due=overdue").data
    assert b"Write docs" in client.get(f"{base}?due=upcoming").data
