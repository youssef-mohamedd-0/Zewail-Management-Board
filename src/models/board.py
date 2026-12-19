from datetime import datetime
from extensions import db
class Board(db.Model):
    __tablename__='boards'; DEFAULT_COLUMNS=('To Do','In Progress','Done')
    id=db.Column(db.Integer,primary_key=True); name=db.Column(db.String(100),nullable=False); description=db.Column(db.Text); workspace_id=db.Column(db.Integer,db.ForeignKey('workspaces.id'),nullable=False); created_at=db.Column(db.DateTime,default=datetime.utcnow)
    columns=db.relationship('BoardColumn',backref='board',cascade='all, delete-orphan',order_by='BoardColumn.position')
    @staticmethod
    def create(workspace,name,description):
        board=Board(name=name,description=description)
        for p,title in enumerate(Board.DEFAULT_COLUMNS): board.columns.append(BoardColumn(title=title,position=p))
        workspace.boards.append(board); return board
    def ordered_columns(self): return sorted(self.columns,key=lambda c:c.position)
    def get_column(self,column_id): return next((c for c in self.columns if c.id==column_id),None)
    def add_column(self,title):
        col=BoardColumn(title=title,position=len(self.columns)); self.columns.append(col); return col
    def move_column(self,column,direction):
        cols=self.ordered_columns(); i=cols.index(column); j=i-1 if direction=='up' else i+1
        if j<0 or j>=len(cols): return False
        cols[i].position,cols[j].position=cols[j].position,cols[i].position; return True
    def delete_column(self,column,destination=None):
        if column.board_id!=self.id or len(self.columns)<=1: raise ValueError('A board must keep at least one stage.')
        if column.tasks:
            if destination is None or destination.id==column.id or destination.board_id!=self.id: raise ValueError('Choose a destination stage for the tasks.')
            for task in list(column.tasks): task.column=destination
        self.columns.remove(column)
        for p,col in enumerate(self.ordered_columns()): col.position=p
class BoardColumn(db.Model):
    __tablename__='board_columns'
    id=db.Column(db.Integer,primary_key=True); title=db.Column(db.String(50),nullable=False); position=db.Column(db.Integer,nullable=False,default=0); board_id=db.Column(db.Integer,db.ForeignKey('boards.id'),nullable=False)
    tasks=db.relationship('Task',back_populates='column',cascade='all, delete-orphan')
    def task_count(self): return len(self.tasks)
