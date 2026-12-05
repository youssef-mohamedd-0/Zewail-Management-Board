from datetime import datetime
from extensions import db


class Workspace(db.Model):
    __tablename__ = "workspaces"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text)
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    owner = db.relationship("User")
    members = db.relationship(
        "WorkspaceMember", backref="workspace", cascade="all, delete-orphan"
    )

    def get_member(self, user_id):
        return next((m for m in self.members if m.user_id == user_id), None)

    @staticmethod
    def for_user(user_id):
        return (
            Workspace.query.join(WorkspaceMember)
            .filter(WorkspaceMember.user_id == user_id)
            .order_by(Workspace.created_at.desc())
            .all()
        )

    @staticmethod
    def create(name, description, owner):
        ws = Workspace(name=name, description=description, owner_id=owner.id)
        ws.members.append(WorkspaceMember(user_id=owner.id, role=WorkspaceMember.LEADER))
        db.session.add(ws)
        return ws


class WorkspaceMember(db.Model):
    __tablename__ = "workspace_members"

    LEADER, MEMBER, VIEWER = "leader", "member", "viewer"

    id = db.Column(db.Integer, primary_key=True)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspaces.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    role = db.Column(db.String(30), nullable=False, default=MEMBER)

    user = db.relationship("User")

    __table_args__ = (
        db.UniqueConstraint("workspace_id", "user_id", name="uq_workspace_user"),
    )

    def is_leader(self):
        return self.role == self.LEADER

    @staticmethod
    def find(workspace_id, user_id):
        return WorkspaceMember.query.filter_by(
            workspace_id=workspace_id, user_id=user_id
        ).first()