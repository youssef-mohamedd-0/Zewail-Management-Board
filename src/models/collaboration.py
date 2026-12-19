from datetime import datetime
from extensions import db

task_assignees=db.Table('task_assignees',db.Column('task_id',db.Integer,db.ForeignKey('tasks.id'),primary_key=True),db.Column('user_id',db.Integer,db.ForeignKey('users.id'),primary_key=True))
task_labels=db.Table('task_labels',db.Column('task_id',db.Integer,db.ForeignKey('tasks.id'),primary_key=True),db.Column('label_id',db.Integer,db.ForeignKey('labels.id'),primary_key=True))
class Task(db.Model):
    __tablename__='tasks'
    id=db.Column(db.Integer,primary_key=True); title=db.Column(db.String(150),nullable=False); description=db.Column(db.Text); priority=db.Column(db.String(20),nullable=False,default='Medium'); due_date=db.Column(db.Date,nullable=True); created_at=db.Column(db.DateTime,default=datetime.utcnow,nullable=False); updated_at=db.Column(db.DateTime,default=datetime.utcnow,onupdate=datetime.utcnow)
    column_id=db.Column(db.Integer,db.ForeignKey('board_columns.id'),nullable=False); created_by=db.Column(db.Integer,db.ForeignKey('users.id'),nullable=False)
    column=db.relationship('BoardColumn',back_populates='tasks'); creator=db.relationship('User',foreign_keys=[created_by]); assignees=db.relationship('User',secondary=task_assignees,backref='assigned_tasks'); labels=db.relationship('Label',secondary=task_labels,back_populates='tasks'); comments=db.relationship('Comment',back_populates='task',cascade='all, delete-orphan'); notifications=db.relationship('Notification',back_populates='task'); checklist_items=db.relationship('ChecklistItem',back_populates='task',cascade='all, delete-orphan',order_by='ChecklistItem.position')
class Label(db.Model):
    __tablename__='labels'
    id=db.Column(db.Integer,primary_key=True); name=db.Column(db.String(40),nullable=False); workspace_id=db.Column(db.Integer,db.ForeignKey('workspaces.id'),nullable=False); tasks=db.relationship('Task',secondary=task_labels,back_populates='labels')
    __table_args__=(db.UniqueConstraint('workspace_id','name',name='uq_workspace_label'),)
class Comment(db.Model):
    __tablename__='comments'
    id=db.Column(db.Integer,primary_key=True); task_id=db.Column(db.Integer,db.ForeignKey('tasks.id'),nullable=False); author_id=db.Column(db.Integer,db.ForeignKey('users.id'),nullable=False); body=db.Column(db.String(4000),nullable=False); created_at=db.Column(db.DateTime,default=datetime.utcnow,nullable=False); updated_at=db.Column(db.DateTime)
    task=db.relationship('Task',back_populates='comments'); author=db.relationship('User')
class ChecklistItem(db.Model):
    __tablename__='checklist_items'
    id=db.Column(db.Integer,primary_key=True); task_id=db.Column(db.Integer,db.ForeignKey('tasks.id'),nullable=False); created_by_id=db.Column(db.Integer,db.ForeignKey('users.id'),nullable=False); text=db.Column(db.String(300),nullable=False); is_completed=db.Column(db.Boolean,default=False,nullable=False); position=db.Column(db.Integer,default=0,nullable=False)
    task=db.relationship('Task',back_populates='checklist_items')
class Notification(db.Model):
    __tablename__='notifications'
    id=db.Column(db.Integer,primary_key=True); recipient_id=db.Column(db.Integer,db.ForeignKey('users.id'),nullable=False,index=True); task_id=db.Column(db.Integer,db.ForeignKey('tasks.id',ondelete='SET NULL'),nullable=True); message=db.Column(db.String(300),nullable=False); kind=db.Column(db.String(40),default='general'); created_at=db.Column(db.DateTime,default=datetime.utcnow,nullable=False); read_at=db.Column(db.DateTime)
    recipient=db.relationship('User'); task=db.relationship('Task',back_populates='notifications')
class ActivityLog(db.Model):
    __tablename__='activity_logs'
    id=db.Column(db.Integer,primary_key=True); workspace_id=db.Column(db.Integer,db.ForeignKey('workspaces.id'),nullable=False,index=True); actor_id=db.Column(db.Integer,db.ForeignKey('users.id'),nullable=False); action=db.Column(db.String(40),nullable=False); entity_type=db.Column(db.String(40),nullable=False); entity_id=db.Column(db.Integer,nullable=False); detail=db.Column(db.String(500),nullable=False); created_at=db.Column(db.DateTime,default=datetime.utcnow,nullable=False)
    workspace=db.relationship('Workspace',back_populates='activity_logs'); actor=db.relationship('User')
