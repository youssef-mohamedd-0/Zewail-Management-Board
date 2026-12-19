class User:
    def __init__(self, id, name, email, password="", role="Team Member"):
        self.id = int(id)
        self.name = name
        self.email = email
        self.password = password
        self.role = role

    def has_role(self, allowed_roles):
        return self.role in allowed_roles