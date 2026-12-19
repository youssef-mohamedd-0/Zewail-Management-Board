from repositories.base_repo import BaseRepository


class WorkspaceRepository(BaseRepository):
    def list_by_owner(self, owner_id):
        return self.session.query(self.model).filter_by(owner_id=owner_id).all()

    def find_by_name_and_owner(self, name, owner_id):
        clean_name = name.strip()
        return (
            self.session.query(self.model)
            .filter_by(name=clean_name, owner_id=owner_id)
            .first()
        )
