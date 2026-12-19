from unittest.mock import patch
from types import SimpleNamespace
from src.services import collaboration


def test_record_activity_adds_expected_log():
    with patch.object(collaboration, "db") as database:
        collaboration.record_activity(
            workspace_id=2,
            actor_id=3,
            action="created",
            entity_type="comment",
            entity_id=4,
            detail="Added a comment",
        )

    database.session.add.assert_called_once()

    entry = database.session.add.call_args.args[0]

    assert entry.action == "created"
    assert entry.entity_type == "comment"
    assert entry.actor_id == 3


def test_notify_task_assignees_skips_the_actor():
    actor = SimpleNamespace(id=1)
    other = SimpleNamespace(id=2)

    task = SimpleNamespace(assignees=[actor, other])

    with patch.object(collaboration, "create_notification") as notify:
        collaboration.notify_task_assignees(
            task=task,
            actor=actor,
            kind="comment_added",
            message="New comment",
            comment_id=7,
        )

    notify.assert_called_once_with(
        recipient=other,
        task=task,
        kind="comment_added",
        message="New comment",
        comment_id=7,
    )


def test_assign_task_does_not_duplicate_an_assignee():
    assignee = SimpleNamespace(id=2)
    actor = SimpleNamespace(id=1)
    task = SimpleNamespace(assignees=[assignee])

    with patch.object(collaboration, "create_notification") as notify:
        with patch.object(collaboration, "record_activity") as log:
            assigned = collaboration.assign_task_to_user(
                task, actor, assignee
            )

    assert assigned is False
    assert task.assignees == [assignee]
    notify.assert_not_called()
    log.assert_not_called()