from repositories.base_repo import BaseRepository


class UserRepository(BaseRepository):
    # Uses only fields from the Design Document Data Dictionary (id, name, email, password_hash, created_at).
    def get_by_email(self, email):
        clean_email = email.strip().lower()
        return self.session.query(self.model).filter_by(email=clean_email).first()

    def create_user(self, name, email, password_hash):
        clean_email = email.strip().lower()
        if self.get_by_email(clean_email) is not None:
            raise ValueError("Email already exists.")
        user = self.model(
            name=name.strip(),
            email=clean_email,
            password_hash=password_hash,
        )
        return self.save(user)
