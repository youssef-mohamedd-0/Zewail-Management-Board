from datetime import date, timedelta
from extensions import db
from models import User, Workspace, Board, Task, Comment, ChecklistItem, Notification, ActivityLog, WorkspaceMember


def make_board(app):
    with app.app_context():
        board=Board.create(db.session.get(Workspace,1),'Feature Board',''); db.session.commit(); return board.id


def test_user_password_is_hashed_and_verified(app):
    with app.app_context():
        user=User(name='Hash User',email='hash@example.com'); user.set_password('StrongPass123!')
        assert user.password_hash != 'StrongPass123!'
        assert user.check_password('StrongPass123!')
        assert not user.check_password('wrong')


def test_register_creates_account(client, app):
    r=client.post('/register',data={'name':'New Person','email':'new@example.com','password':'StrongPass123!','confirm':'StrongPass123!'})
    assert r.status_code==302
    with app.app_context(): assert User.find_by_email('new@example.com') is not None


def test_duplicate_registration_is_rejected(client, app):
    client.post('/register',data={'name':'New Person','email':'u1@t.com','password':'StrongPass123!','confirm':'StrongPass123!'})
    with app.app_context(): assert User.query.filter_by(email='u1@t.com').count()==1


def test_login_and_logout(client, app):
    with app.app_context():
        user=db.session.get(User,1); user.set_password('StrongPass123!'); db.session.commit()
    assert client.post('/login',data={'email':'u1@t.com','password':'StrongPass123!'}).status_code==302
    assert client.post('/logout').status_code==302


def test_create_task_and_default_fields(client, app, login_as):
    bid=make_board(app)
    r=client.post(f'/workspaces/1/boards/{bid}/tasks/new',data={'title':'Implement feature','description':'Details','priority':'High','due_date':'','assignees':[],'labels':'Bug, API'})
    assert r.status_code==302
    with app.app_context():
        task=Task.query.one(); assert task.title=='Implement feature'; assert task.priority=='High'; assert {x.name for x in task.labels}=={'Bug','API'}


def test_member_cannot_assign_task_to_others(client, app, login_as):
    bid=make_board(app); login_as(2)
    r=client.post(f'/workspaces/1/boards/{bid}/tasks/new',data={'title':'Task','priority':'Medium','assignees':['1']})
    assert r.status_code==403


def test_task_move_updates_column(client, app):
    bid=make_board(app)
    with app.app_context():
        board=db.session.get(Board,bid); task=Task(title='Move me',column=board.ordered_columns()[0],creator=db.session.get(User,1)); db.session.add(task); db.session.commit(); tid=task.id; target=board.ordered_columns()[1].id
    r=client.post(f'/workspaces/1/tasks/{tid}/move',data={'column_id':str(target)})
    assert r.status_code==302
    with app.app_context(): assert db.session.get(Task,tid).column_id==target


def test_comment_is_saved(client, app):
    bid=make_board(app)
    with app.app_context():
        task=Task(title='Comment task',column=db.session.get(Board,bid).ordered_columns()[0],creator=db.session.get(User,1)); db.session.add(task); db.session.commit(); tid=task.id
    r=client.post(f'/workspaces/1/tasks/{tid}/comments',data={'body':'Progress update'})
    assert r.status_code==302
    with app.app_context(): assert Comment.query.one().body=='Progress update'


def test_comment_author_can_delete_comment(client, app):
    bid=make_board(app)
    with app.app_context():
        task=Task(title='Comment task',column=db.session.get(Board,bid).ordered_columns()[0],creator=db.session.get(User,1)); db.session.add(task); db.session.flush(); c=Comment(task_id=task.id,author_id=1,body='Remove'); db.session.add(c); db.session.commit(); cid=c.id
    assert client.post(f'/workspaces/1/comments/{cid}/delete').status_code==302
    with app.app_context(): assert Comment.query.get(cid) is None


def test_checklist_item_can_be_toggled(client, app):
    bid=make_board(app)
    with app.app_context():
        task=Task(title='Checklist task',column=db.session.get(Board,bid).ordered_columns()[0],creator=db.session.get(User,1)); db.session.add(task); db.session.flush(); item=ChecklistItem(task_id=task.id,created_by_id=1,text='Write tests'); db.session.add(item); db.session.commit(); iid=item.id
    assert client.post(f'/workspaces/1/checklist/{iid}/toggle').status_code==302
    with app.app_context(): assert db.session.get(ChecklistItem,iid).is_completed is True


def test_notifications_are_private_to_recipient(app):
    with app.app_context():
        n=Notification(recipient_id=1,message='Assigned',kind='assignment'); db.session.add(n); db.session.commit()
        assert Notification.query.filter_by(recipient_id=1).count()==1
        assert Notification.query.filter_by(recipient_id=2).count()==0


def test_activity_log_records_actor_and_workspace(app):
    with app.app_context():
        entry=ActivityLog(workspace_id=1,actor_id=1,action='created',entity_type='task',entity_id=99,detail='Created test task'); db.session.add(entry); db.session.commit()
        assert entry.actor.id==1 and entry.workspace.id==1


def test_viewer_cannot_add_checklist(client, app, login_as):
    bid=make_board(app)
    with app.app_context():
        WorkspaceMember.find(1,2).role='viewer'; task=Task(title='Read only',column=db.session.get(Board,bid).ordered_columns()[0],creator=db.session.get(User,1)); db.session.add(task); db.session.commit(); tid=task.id
    login_as(2)
    assert client.post(f'/workspaces/1/tasks/{tid}/checklist',data={'text':'Blocked'}).status_code==403


def test_checklist_item_text_can_be_edited(client, app):
    bid=make_board(app)
    with app.app_context():
        task=Task(title='Checklist task',column=db.session.get(Board,bid).ordered_columns()[0],creator=db.session.get(User,1)); db.session.add(task); db.session.flush(); item=ChecklistItem(task_id=task.id,created_by_id=1,text='Old text'); db.session.add(item); db.session.commit(); iid=item.id
    response=client.post(f'/workspaces/1/checklist/{iid}/edit',data={'text':'Updated text'})
    assert response.status_code==302
    with app.app_context(): assert db.session.get(ChecklistItem,iid).text=='Updated text'


def test_checklist_item_edit_rejects_empty_text(client, app):
    bid=make_board(app)
    with app.app_context():
        task=Task(title='Checklist task',column=db.session.get(Board,bid).ordered_columns()[0],creator=db.session.get(User,1)); db.session.add(task); db.session.flush(); item=ChecklistItem(task_id=task.id,created_by_id=1,text='Keep text'); db.session.add(item); db.session.commit(); iid=item.id
    assert client.post(f'/workspaces/1/checklist/{iid}/edit',data={'text':'  '}).status_code==400
    with app.app_context(): assert db.session.get(ChecklistItem,iid).text=='Keep text'
