from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, g, abort, request
from flask_login import login_required, current_user
from sqlalchemy import or_
from extensions import db
from models import Notification, ActivityLog, WorkspaceMember, Task
from .permissions import require_member
from reminders import generate_due_reminders
bp=Blueprint('communication',__name__)
@bp.get('/notifications')
@login_required
def inbox():
    generate_due_reminders()
    unread=request.args.get('unread')=='1'; q=Notification.query.filter_by(recipient_id=current_user.id)
    if unread: q=q.filter(Notification.read_at.is_(None))
    notifications=q.order_by(Notification.created_at.desc()).all()
    return render_template('communication/inbox.html',notifications=notifications,unread=unread)
@bp.post('/notifications/<int:notification_id>/read')
@login_required
def mark_read(notification_id):
    n=db.session.get(Notification,notification_id)
    if not n: abort(404)
    if n.recipient_id!=current_user.id: abort(403)
    n.read_at=datetime.utcnow(); db.session.commit(); return redirect(url_for('communication.inbox'))
@bp.post('/notifications/read-all')
@login_required
def mark_all_read():
    Notification.query.filter_by(recipient_id=current_user.id,read_at=None).update({'read_at':datetime.utcnow()}); db.session.commit(); return redirect(url_for('communication.inbox'))
@bp.get('/workspaces/<int:workspace_id>/activity')
@require_member
def activity(workspace_id):
    entries=ActivityLog.query.filter_by(workspace_id=workspace_id).order_by(ActivityLog.created_at.desc()).limit(200).all()
    return render_template('communication/activity.html',workspace=g.workspace,entries=entries)
