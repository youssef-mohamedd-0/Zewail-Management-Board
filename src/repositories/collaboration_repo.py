from repositories.base_repo import BaseRepository


class CommentRepository(BaseRepository):
    def list_by_task(self, task_id):
        return self.session.query(self.model).filter_by(task_id=task_id).all()


class NotificationRepository(BaseRepository):
    def list_unread(self, user_id):
        return self.session.query(self.model).filter_by(user_id=user_id, is_read=False).all()


class ActivityLogRepository(BaseRepository):
    def list_by_item(self, item_type, item_id):
        return self.session.query(self.model).filter_by(item_type=item_type, item_id=item_id).all()
