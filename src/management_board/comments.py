"""Task comment pages. The demo identity is temporary until login is merged."""

from flask import (
    Blueprint,
    abort,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from .extensions import db
from .models import Comment, Notification, Task, User, WorkspaceMember, utc_now
from .services.collaboration import notify_task_assignees, record_activity

comments_bp = Blueprint("comments", __name__)
MAX_COMMENT_LENGTH = 4000


def _demo_user() -> User:
    user = User.query.filter_by(email="demo@example.com").first()
    if user is None:
        abort(500, "Run the seed-demo command first.")
    return user


def _member_task(task_id: int) -> tuple[Task, User]:
    task = db.session.get(Task, task_id)
    if task is None:
        abort(404)

    user = _demo_user()
    workspace_id = task.stage.board.workspace_id
    membership = WorkspaceMember.query.filter_by(
        workspace_id=workspace_id,
        user_id=user.id,
    ).first()
    if membership is None:
        abort(403)

    return task, user


@comments_bp.route("/tasks/<int:task_id>/comments", methods=["GET", "POST"])
def task_comments(task_id: int):
    task, user = _member_task(task_id)

    if request.method == "POST":
        body = request.form.get("body", "").strip()
        if not body:
            flash("Comment cannot be empty.", "error")
        elif len(body) > MAX_COMMENT_LENGTH:
            flash("Comment cannot be longer than 4000 characters.", "error")
        else:
            comment = Comment(task_id=task.id, author_id=user.id, body=body)
            db.session.add(comment)
            db.session.flush()
            notify_task_assignees(
                task=task,
                actor=user,
                kind="comment_added",
                message=f"{user.name} commented on {task.title}.",
                comment_id=comment.id,
            )
            record_activity(
                workspace_id=task.stage.board.workspace_id,
                actor_id=user.id,
                action="created",
                entity_type="comment",
                entity_id=comment.id,
                detail=f"Added a comment on task: {task.title}",
            )
            db.session.commit()
            flash("Comment added.", "success")
            return redirect(url_for("comments.task_comments", task_id=task.id))

    comments = (
        Comment.query.filter_by(task_id=task.id)
        .order_by(Comment.created_at.asc(), Comment.id.asc())
        .all()
    )
    return render_template(
        "comments/task_comments.html",
        task=task,
        comments=comments,
        demo_user=user,
    )


@comments_bp.post("/comments/<int:comment_id>/edit")
def edit_comment(comment_id: int):
    comment = db.session.get(Comment, comment_id)
    if comment is None:
        abort(404)

    task, user = _member_task(comment.task_id)
    if comment.author_id != user.id:
        abort(403)

    body = request.form.get("body", "").strip()
    if not body:
        flash("Comment cannot be empty.", "error")
    elif len(body) > MAX_COMMENT_LENGTH:
        flash("Comment cannot be longer than 4000 characters.", "error")
    else:
        comment.body = body
        comment.updated_at = utc_now()
        record_activity(
            workspace_id=task.stage.board.workspace_id,
            actor_id=user.id,
            action="edited",
            entity_type="comment",
            entity_id=comment.id,
            detail=f"Edited a comment on task: {task.title}",
        )
        db.session.commit()
        flash("Comment updated.", "success")

    return redirect(url_for("comments.task_comments", task_id=task.id))


@comments_bp.post("/comments/<int:comment_id>/delete")
def delete_comment(comment_id: int):
    comment = db.session.get(Comment, comment_id)
    if comment is None:
        abort(404)

    task, user = _member_task(comment.task_id)
    if comment.author_id != user.id:
        abort(403)

    record_activity(
        workspace_id=task.stage.board.workspace_id,
        actor_id=user.id,
        action="deleted",
        entity_type="comment",
        entity_id=comment.id,
        detail=f"Deleted a comment on task: {task.title}",
    )
    for notification in Notification.query.filter_by(comment_id=comment.id).all():
        notification.comment_id = None
    db.session.delete(comment)
    db.session.commit()
    flash("Comment deleted.", "success")
    return redirect(url_for("comments.task_comments", task_id=task.id))
