"""Hooks for the Collaboration module (notifications and activity log).

They do nothing until those models exist, so the task module works alone.
Once the Collaboration owner merges app/models/notification.py and
app/models/activity_log.py, they start recording automatically.
"""
from app.extensions import db


def notify(user_id, message, task_id=None):
    try:
        from app.models.notification import Notification
    except ImportError:
        return
    db.session.add(Notification(user_id=user_id, task_id=task_id,
                                message=message, is_read=False))
    db.session.commit()


def log_activity(user_id, action, item_type="task", item_id=None):
    try:
        from app.models.activity_log import ActivityLog
    except ImportError:
        return
    db.session.add(ActivityLog(user_id=user_id, action=action,
                               item_type=item_type, item_id=item_id))
    db.session.commit()
