from management_board.extensions import db
from management_board.models import (
    ActivityLog,
    ChecklistItem,
    Comment,
    Notification,
    User,
)


def test_posting_comment_saves_comment_and_creates_events(client, app):
    response = client.post(
        f"/tasks/{app.config['TEST_TASK_ID']}/comments",
        data={"body": "Please review this task."},
    )

    assert response.status_code == 302
    with app.app_context():
        assert Comment.query.count() == 1
        notification = Notification.query.filter_by(kind="comment_added").one()
        assignee = User.query.filter_by(email="assignee@example.com").one()
        assert notification.recipient_id == assignee.id
        assert ActivityLog.query.filter_by(
            action="created", entity_type="comment"
        ).count() == 1


def test_comment_author_can_edit_and_delete(client, app):
    client.post(
        f"/tasks/{app.config['TEST_TASK_ID']}/comments",
        data={"body": "Original text"},
    )

    with app.app_context():
        comment_id = Comment.query.one().id

    edited = client.post(
        f"/comments/{comment_id}/edit",
        data={"body": "Updated text"},
    )
    assert edited.status_code == 302

    with app.app_context():
        assert Comment.query.one().body == "Updated text"

    deleted = client.post(f"/comments/{comment_id}/delete")
    assert deleted.status_code == 302
    with app.app_context():
        assert Comment.query.count() == 0


def test_due_reminder_command_creates_one_notification(app):
    runner = app.test_cli_runner()
    first = runner.invoke(args=["send-due-reminders"])
    second = runner.invoke(args=["send-due-reminders"])

    assert first.exit_code == 0
    assert second.exit_code == 0
    with app.app_context():
        assert Notification.query.filter_by(kind="due_soon").count() == 1


def test_checklist_item_can_be_added_edited_and_completed(client, app):
    response = client.post(
        f"/tasks/{app.config['TEST_TASK_ID']}/checklist",
        data={"text": "Write the first draft"},
    )
    assert response.status_code == 302

    with app.app_context():
        item_id = ChecklistItem.query.one().id

    edited = client.post(
        f"/checklist-items/{item_id}/edit",
        data={"text": "Write and review the first draft"},
    )
    assert edited.status_code == 302

    completed = client.post(f"/checklist-items/{item_id}/toggle")
    assert completed.status_code == 302

    with app.app_context():
        item = ChecklistItem.query.one()
        assert item.text == "Write and review the first draft"
        assert item.is_completed is True
        assert ActivityLog.query.filter_by(entity_type="checklist_item").count() == 3
