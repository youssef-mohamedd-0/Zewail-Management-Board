"""Create a small development dataset without deleting existing records."""
import os
from app import create_app
from extensions import db
from models import User, Workspace, WorkspaceMember, Board, Task
app=create_app()
with app.app_context():
    password=os.environ.get('SEED_PASSWORD')
    if not password or len(password)<8:
        raise SystemExit('Set SEED_PASSWORD to a password of at least 8 characters before running this script.')
    users=[]
    for name,email,role in [
        ('Project Administrator','admin@zewail.local','admin'),
        ('Team Leader','leader@zewail.local','member'),
        ('Team Member','member@zewail.local','member')]:
        user=User.find_by_email(email)
        if user is None:
            user=User(name=name,email=email,system_role=role); user.set_password(password); db.session.add(user)
        users.append(user)
    db.session.flush()
    ws=Workspace.query.filter_by(name='CSAI 203 Project').first()
    if ws is None:
        ws=Workspace.create('CSAI 203 Project','Development sample workspace',users[1]); db.session.flush()
        ws.members.append(WorkspaceMember(user_id=users[2].id,role='member'))
    if not ws.boards:
        board=Board.create(ws,'Project Board','Sample Kanban board'); db.session.flush()
        db.session.add(Task(title='Review project requirements',description='Check the SRS against the implementation.',priority='High',column=board.ordered_columns()[0],creator=users[1],assignees=[users[2]]))
    db.session.commit()
    print('Seed complete. Sample users: admin@zewail.local, leader@zewail.local, member@zewail.local')
