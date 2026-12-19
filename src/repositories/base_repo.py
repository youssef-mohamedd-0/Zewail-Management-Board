class BaseRepository:
    def __init__(self, session, model):
        self.session = session
        self.model = model

    def get_by_id(self, item_id):
        return self.session.get(self.model, item_id)

    def list_all(self):
        return self.session.query(self.model).all()

    def save(self, obj):
        self.session.add(obj)
        self.session.commit()
        return obj

    def delete_by_id(self, item_id):
        obj = self.get_by_id(item_id)
        if obj is None:
            return False
        self.session.delete(obj)
        self.session.commit()
        return True
