from repositories.base_repo import BaseRepository


class TaskRepository(BaseRepository):
    def list_by_column(self, column_id):
        return self.session.query(self.model).filter_by(column_id=column_id).all()


class TaskAssigneeRepository(BaseRepository):
    def list_user_ids(self, task_id):
        rows = self.session.query(self.model).filter_by(task_id=task_id).all()
        return [row.user_id for row in rows]
