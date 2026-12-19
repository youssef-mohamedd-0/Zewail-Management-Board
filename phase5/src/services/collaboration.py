"""Notification and activity-log operations."""

import smtplib
from email.message import EmailMessage

from flask import current_app

from ..extensions import db
from ..models import ActivityLog, Notification, Task, User


def record_activity(
    *, workspace_id: int, actor_id: int, action: str,
    entity_type: str, entity_id: int, detail: str
) -> None:
    db.session.add(
        ActivityLog(
            workspace_id=workspace_id,
            actor_id=actor_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            detail=detail,
        )
    )


def _send_email_if_configured(user: User, subject: str, body: str) -> None:
    host = current_app.config.get("SMTP_HOST")
    sender = current_app.config.get("SMTP_FROM")
    if not host or not sender or not user.email:
        return

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = sender
    message["To"] = user.email
    message.set_content(body)

    try:
        with smtplib.SMTP(
            host, current_app.config.get("SMTP_PORT", 587), timeout=10
        ) as server:
            server.starttls()
            username = current_app.config.get("SMTP_USERNAME")
            password = current_app.config.get("SMTP_PASSWORD")
            if username and password:
                server.login(username, password)
            server.send_message(message)
    except (OSError, smtplib.SMTPException):
        current_app.logger.exception("Could not send notification email")


def create_notification(
    *, recipient: User, task: Task, kind: str, message: str,
    comment_id: int | None = None
) -> Notification:
    notification = Notification(
        recipient_id=recipient.id,
        task_id=task.id,
        comment_id=comment_id,
        kind=kind,
        message=message,
    )
    db.session.add(notification)
    _send_email_if_configured(recipient, "Zewail Board notification", message)
    return notification


def notify_task_assignees(
    *, task: Task, actor: User, kind: str, message: str,
    comment_id: int | None = None
) -> None:
    for assignee in task.assignees:
        if assignee.id != actor.id:
            create_notification(
                recipient=assignee,
                task=task,
                kind=kind,
                message=message,
                comment_id=comment_id,
            )


def assign_task_to_user(task: Task, actor: User, assignee: User) -> bool:
    """Assign a task once, notifying the new assignee and logging the change."""
    if assignee in task.assignees:
        return False

    task.assignees.append(assignee)
    create_notification(
        recipient=assignee,
        task=task,
        kind="task_assigned",
        message=f"You were assigned to task '{task.title}'.",
    )
    record_activity(
        workspace_id=task.stage.board.workspace_id,
        actor_id=actor.id,
        action="assigned",
        entity_type="task",
        entity_id=task.id,
        detail=f"Assigned {assignee.name} to task: {task.title}",
    )
    return True
