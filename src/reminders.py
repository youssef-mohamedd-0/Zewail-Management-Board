"""Generate due-date notifications; schedule this module daily in production."""
from datetime import datetime, timedelta
from extensions import db
from models import Task, Notification
from notifications import send_notification_email

def generate_due_reminders(now=None):
    now=now or datetime.utcnow(); today=now.date(); deadline=today+timedelta(days=1); created=0
    tasks=Task.query.filter(Task.due_date.isnot(None),Task.due_date>=today,Task.due_date<=deadline).all()
    day_start=now.replace(hour=0,minute=0,second=0,microsecond=0)
    for task in tasks:
        for user in task.assignees:
            exists=Notification.query.filter_by(recipient_id=user.id,task_id=task.id,kind='due_reminder').filter(Notification.created_at>=day_start).first()
            if exists: continue
            message=f'Task due soon: {task.title}'
            db.session.add(Notification(recipient_id=user.id,task_id=task.id,kind='due_reminder',message=message))
            send_notification_email(user.email,'Task due soon',message); created+=1
    db.session.commit(); return created

if __name__=='__main__':
    from app import create_app
    app=create_app()
    with app.app_context(): print(f'Created {generate_due_reminders()} due-date reminder(s).')
