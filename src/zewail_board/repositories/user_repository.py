from pathlib import Path
from src.zewail_board.core.file_singleton import FileManager
from src.zewail_board.models.user import User


class UserRepository:
    def __init__(self):
        self.csv_path = Path(__file__).resolve().parent.parent / "data" / "users.csv"
        self.file = FileManager()

    def get_all(self):
        rows = self.file.read_csv(self.csv_path)
        return [
            User(
                r["id"],
                r["name"],
                r["email"],
                r.get("password", ""),
                r.get("role", "Team Member"),
            )
            for r in rows
        ]

    def get_by_id(self, user_id):
        for user in self.get_all():
            if user.id == int(user_id):
                return user
        return None

    def get_by_email(self, email):
        for user in self.get_all():
            if user.email.lower() == email.lower():
                return user
        return None

    def add_user(self, name, email, password, role="Team Member"):
        users = self.get_all()
        new_id = max([u.id for u in users], default=0) + 1
        user = User(new_id, name, email, password, role)
        users.append(user)
        self._save_all(users)
        return user

    def update_user(self, updated_user):
        users = self.get_all()
        for i, u in enumerate(users):
            if u.id == updated_user.id:
                users[i] = updated_user
        self._save_all(users)

    def _save_all(self, users):
        fieldnames = ["id", "name", "email", "password", "role"]
        rows = [
            {
                "id": u.id,
                "name": u.name,
                "email": u.email,
                "password": u.password,
                "role": u.role,
            }
            for u in users
        ]
        self.file.write_csv(self.csv_path, fieldnames, rows)