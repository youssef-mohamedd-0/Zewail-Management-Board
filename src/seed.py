from app import create_app
from extensions import db
from models import User, Workspace, WorkspaceMember

app = create_app()

with app.app_context():
    db.drop_all()
    db.create_all()

    names = ["Youssef Mohammed", "Asser Ibrahim", "Ahmed Galal", "Abdelrahman Rehab"]
    users = []
    for i, name in enumerate(names, start=1):
        u = User(name=name, email=f"user{i}@test.com", password_hash="not-a-real-hash")
        db.session.add(u)
        users.append(u)
    db.session.flush()

    ws = Workspace.create("CSAI 203 Project", "Software engineering team", owner=users[0])
    ws.members.append(WorkspaceMember(user_id=users[1].id, role="member"))
    ws.members.append(WorkspaceMember(user_id=users[2].id, role="member"))

    db.session.commit()

    print("Seed done.")
    for m in ws.members:
        print(m.user.name, "->", m.role)