from datetime import datetime, date, timedelta
from flask import Blueprint, render_template, redirect, url_for, flash, g, abort, request
from extensions import db
from models import Board, Task, User, Label, Comment, ChecklistItem, Notification, ActivityLog, WorkspaceMember
from forms import TaskForm, CommentForm, ChecklistForm, EmptyForm
from .permissions import require_member, require_leader
from notifications import send_notification_email

bp=Blueprint('task',__name__)
def _board(workspace_id,board_id):
    b=db.session.get(Board,board_id)
    if not b or b.workspace_id!=workspace_id: abort(404)
    return b
def _task(workspace_id,task_id):
    t=db.session.get(Task,task_id)
    if not t or t.column.board.workspace_id!=workspace_id: abort(404)
    return t
def _log(task,action,detail):
    db.session.add(ActivityLog(workspace_id=task.column.board.workspace_id,actor_id=g.user.id,action=action,entity_type='task',entity_id=task.id,detail=detail))
def _notify(user,task,message,kind='general'):
    db.session.add(Notification(recipient_id=user.id,task_id=task.id,message=message,kind=kind))
    send_notification_email(user.email, 'Zewail Management Board notification', message)
def _form_choices(form,board,current_assignees=None):
    members=User.query.join(WorkspaceMember).filter(WorkspaceMember.workspace_id==board.workspace_id).order_by(User.name).all()
    if g.membership.is_leader(): members_for_form=members
    else: members_for_form=list(current_assignees or [])
    form.assignees.choices=[(u.id,u.name) for u in members_for_form]
@bp.route('/workspaces/<int:workspace_id>/boards/<int:board_id>/tasks/new',methods=['GET','POST'])
@require_member
def create_task(workspace_id,board_id):
    board=_board(workspace_id,board_id);
    if g.membership.role == WorkspaceMember.VIEWER: abort(403)
    if not g.membership.is_leader() and request.form.getlist('assignees'): abort(403)
    form=TaskForm(); _form_choices(form,board)
    if form.validate_on_submit():
        col=board.ordered_columns()[0]; task=Task(title=form.title.data,description=form.description.data,priority=form.priority.data,due_date=form.due_date.data,column=col,creator=g.user)
        if form.assignees.data and not g.membership.is_leader(): abort(403)
        allowed={u.id:u for u in User.query.join(WorkspaceMember).filter(WorkspaceMember.workspace_id==workspace_id).all()}
        for uid in form.assignees.data:
            if uid not in allowed: abort(400)
            task.assignees.append(allowed[uid])
        _set_labels(task,form.labels.data,workspace_id); db.session.add(task); db.session.flush(); _log(task,'created',f'Created task: {task.title}')
        for user in task.assignees: _notify(user,task,f'You were assigned to {task.title}.','assignment')
        db.session.commit(); flash('Task created.','success'); return redirect(url_for('board.view_board',workspace_id=workspace_id,board_id=board_id))
    return render_template('task/form.html',form=form,board=board,workspace=g.workspace,title='New task')
def _set_labels(task,raw,workspace_id):
    task.labels=[]
    for name in dict.fromkeys(x.strip() for x in (raw or '').split(',') if x.strip()):
        label=Label.query.filter_by(workspace_id=workspace_id,name=name).first()
        if label is None: label=Label(workspace_id=workspace_id,name=name); db.session.add(label)
        task.labels.append(label)
@bp.route('/workspaces/<int:workspace_id>/tasks/<int:task_id>',methods=['GET'])
@require_member
def detail(workspace_id,task_id):
    task=_task(workspace_id,task_id); return render_template('task/detail.html',task=task,workspace=g.workspace,membership=g.membership,comment_form=CommentForm(),checklist_form=ChecklistForm())
@bp.route('/workspaces/<int:workspace_id>/tasks/<int:task_id>/edit',methods=['GET','POST'])
@require_member
def edit(workspace_id,task_id):
    task=_task(workspace_id,task_id)
    if g.membership.role == WorkspaceMember.VIEWER: abort(403)
    form=TaskForm(obj=task); board=task.column.board; _form_choices(form,board,task.assignees)
    if request.method=='GET': form.assignees.data=[u.id for u in task.assignees]; form.labels.data=', '.join(l.name for l in task.labels)
    if form.validate_on_submit():
        task.title=form.title.data; task.description=form.description.data; task.priority=form.priority.data; task.due_date=form.due_date.data
        if not g.membership.is_leader() and set(form.assignees.data) != {u.id for u in task.assignees}: abort(403)
        allowed={u.id:u for u in User.query.join(WorkspaceMember).filter(WorkspaceMember.workspace_id==workspace_id).all()}
        if any(uid not in allowed for uid in form.assignees.data): abort(400)
        old={u.id for u in task.assignees}; task.assignees=[allowed[i] for i in form.assignees.data]; _set_labels(task,form.labels.data,workspace_id)
        added=set(form.assignees.data)-old
        for uid in added: _notify(allowed[uid],task,f'You were assigned to {task.title}.','assignment')
        removed=old-set(form.assignees.data)
        if added or removed:
            changes=[]
            if added: changes.append('added '+', '.join(allowed[uid].name for uid in sorted(added)))
            if removed: changes.append('removed '+', '.join(allowed[uid].name for uid in sorted(removed)))
            _log(task,'assigned','Task assignments '+ '; '.join(changes))
        _log(task,'updated',f'Updated task: {task.title}'); db.session.commit(); flash('Task updated.','success'); return redirect(url_for('task.detail',workspace_id=workspace_id,task_id=task.id))
    return render_template('task/form.html',form=form,board=board,workspace=g.workspace,title='Edit task')
@bp.post('/workspaces/<int:workspace_id>/tasks/<int:task_id>/delete')
@require_member
def delete(workspace_id,task_id):
    if g.membership.role == WorkspaceMember.VIEWER: abort(403)
    task=_task(workspace_id,task_id); board=task.column.board; _log(task,'deleted',f'Deleted task: {task.title}'); db.session.delete(task); db.session.commit(); flash('Task deleted.','success'); return redirect(url_for('board.view_board',workspace_id=workspace_id,board_id=board.id))
@bp.post('/workspaces/<int:workspace_id>/tasks/<int:task_id>/move')
@require_member
def move(workspace_id,task_id):
    task=_task(workspace_id,task_id); target=task.column.board.get_column(request.form.get('column_id',type=int))
    if target is None: abort(400)
    if g.membership.role == WorkspaceMember.VIEWER: abort(403)
    if not g.membership.is_leader() and g.user not in task.assignees: abort(403)
    task.column=target; _log(task,'moved',f'Moved {task.title} to {target.title}'); db.session.commit(); flash('Task moved.','success'); return redirect(url_for('board.view_board',workspace_id=workspace_id,board_id=target.board_id))
@bp.route('/workspaces/<int:workspace_id>/tasks/<int:task_id>/comments',methods=['POST'])
@require_member
def add_comment(workspace_id,task_id):
    task=_task(workspace_id,task_id);
    if g.membership.role == WorkspaceMember.VIEWER: abort(403)
    form=CommentForm()
    if form.validate_on_submit():
        c=Comment(task_id=task.id,author_id=g.user.id,body=form.body.data); db.session.add(c); db.session.flush(); _log(task,'commented',f'Commented on {task.title}')
        for user in task.assignees:
            if user.id!=g.user.id: _notify(user,task,f'{g.user.name} commented on {task.title}.','comment')
        db.session.commit(); flash('Comment added.','success')
    return redirect(url_for('task.detail',workspace_id=workspace_id,task_id=task.id))
@bp.post('/workspaces/<int:workspace_id>/comments/<int:comment_id>/edit')
@require_member
def edit_comment(workspace_id,comment_id):
    c=db.session.get(Comment,comment_id)
    if not c or c.task.column.board.workspace_id!=workspace_id: abort(404)
    if c.author_id!=g.user.id or g.membership.role == WorkspaceMember.VIEWER: abort(403)
    body=request.form.get('body','').strip()
    if not body or len(body)>4000: abort(400)
    c.body=body; c.updated_at=datetime.utcnow(); _log(c.task,'comment_edited',f'Edited comment on {c.task.title}'); db.session.commit(); return redirect(url_for('task.detail',workspace_id=workspace_id,task_id=c.task_id))
@bp.post('/workspaces/<int:workspace_id>/comments/<int:comment_id>/delete')
@require_member
def delete_comment(workspace_id,comment_id):
    c=db.session.get(Comment,comment_id)
    if not c or c.task.column.board.workspace_id!=workspace_id: abort(404)
    if c.author_id!=g.user.id or g.membership.role == WorkspaceMember.VIEWER: abort(403)
    tid=c.task_id; _log(c.task,'comment_deleted',f'Deleted comment on {c.task.title}'); db.session.delete(c); db.session.commit(); return redirect(url_for('task.detail',workspace_id=workspace_id,task_id=tid))
@bp.post('/workspaces/<int:workspace_id>/tasks/<int:task_id>/checklist')
@require_member
def add_checklist(workspace_id,task_id):
    task=_task(workspace_id,task_id);
    if g.membership.role == WorkspaceMember.VIEWER: abort(403)
    text=request.form.get('text','').strip()
    if not text or len(text)>300: abort(400)
    item=ChecklistItem(task_id=task.id,created_by_id=g.user.id,text=text,position=len(task.checklist_items)); db.session.add(item); _log(task,'checklist_added',f'Added checklist item to {task.title}'); db.session.commit(); return redirect(url_for('task.detail',workspace_id=workspace_id,task_id=task.id))
@bp.post('/workspaces/<int:workspace_id>/checklist/<int:item_id>/edit')
@require_member
def edit_checklist(workspace_id,item_id):
    item=db.session.get(ChecklistItem,item_id)
    if not item or item.task.column.board.workspace_id!=workspace_id: abort(404)
    if g.membership.role == WorkspaceMember.VIEWER: abort(403)
    text=request.form.get('text','').strip()
    if not text or len(text)>300: abort(400)
    item.text=text
    _log(item.task,'checklist_edited',f'Edited checklist item on {item.task.title}')
    db.session.commit()
    return redirect(url_for('task.detail',workspace_id=workspace_id,task_id=item.task_id))


@bp.post('/workspaces/<int:workspace_id>/checklist/<int:item_id>/toggle')
@require_member
def toggle_checklist(workspace_id,item_id):
    item=db.session.get(ChecklistItem,item_id)
    if not item or item.task.column.board.workspace_id!=workspace_id: abort(404)
    if g.membership.role == WorkspaceMember.VIEWER: abort(403)
    item.is_completed=not item.is_completed; _log(item.task,'checklist_updated',f'Updated checklist on {item.task.title}'); db.session.commit(); return redirect(url_for('task.detail',workspace_id=workspace_id,task_id=item.task_id))
