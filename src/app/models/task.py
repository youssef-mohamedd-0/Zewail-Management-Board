from datetime import date, datetime
from app.extensions import db

PRIORITIES = ["Low", "Medium", "High", "Urgent"]


task_labels = db.Table(
    "task_label",
    db.Column("task_id", db.Integer, db.ForeignKey("task.id"), primary_key=True),
    db.Column("label_id", db.Integer, db.ForeignKey("label.id"), primary_key=True),
)


class Label(db.Model):
    __tablename__ = "label"
    id = db.Column(db.Integer, primary_key=True)
    workspace_id = db.Column(db.Integer, db.ForeignKey("workspace.id"), nullable=False)
    name = db.Column(db.String(50), nullable=False)


class TaskAssignee(db.Model):
    __tablename__ = "task_assignee"
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey("task.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    user = db.relationship("User")


class Task(db.Model):
    __tablename__ = "task"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text)
    priority = db.Column(db.String(20), nullable=False, default="Medium")
    due_date = db.Column(db.Date)
    column_id = db.Column(db.Integer, db.ForeignKey("board_column.id"), nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    column = db.relationship("BoardColumn", backref="tasks")
    assignee_links = db.relationship("TaskAssignee", backref="task",
                                     cascade="all, delete-orphan")
    labels = db.relationship("Label", secondary=task_labels, backref="tasks")

    @property
    def board(self):
        return self.column.board

    @property
    def workspace_id(self):
        return self.column.board.workspace_id

    @property
    def assignee_ids(self):
        return [a.user_id for a in self.assignee_links]

    @property
    def is_overdue(self):
        """Past its due date and not in the Done column."""
        return (self.due_date is not None and self.due_date < date.today()
                and self.column.title.strip().lower() != "done")

    def change_status(self, column_id):
        self.column_id = column_id
