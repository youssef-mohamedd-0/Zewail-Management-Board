"""In-app notification inbox for the temporary demo user."""

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from sqlalchemy import select

from .extensions import db
from .models import Notification, User, utc_now

notifications_bp = Blueprint("notifications", __name__)


def _demo_user() -> User:
    user = User.query.filter_by(email="demo@example.com").first()
    if user is None:
        abort(500, "Run the seed-demo command first.")
    return user


@notifications_bp.get("/notifications")
def inbox():
    user = _demo_user()
    notifications = db.session.scalars(
        select(Notification)
        .where(Notification.recipient_id == user.id)
        .order_by(Notification.created_at.desc())
    ).all()
    return render_template(
        "notifications/inbox.html",
        notifications=notifications,
    )


@notifications_bp.post("/notifications/read")
def mark_read():
    user = _demo_user()
    notification_ids = request.form.getlist("notification_ids")
    for raw_id in notification_ids:
        try:
            notification_id = int(raw_id)
        except ValueError:
            continue
        notification = db.session.get(Notification, notification_id)
        if notification and notification.recipient_id == user.id:
            notification.read_at = utc_now()
    db.session.commit()
    flash("Selected notifications were marked as read.", "success")
    return redirect(url_for("notifications.inbox"))
