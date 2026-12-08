class User:
    def __init__(self, username: str, email: str, role: str = "patron",
                 user_id: int | None = None, password_hash: str | None = None):
        self.user_id = user_id
        self.username = username
        self.email = email
        self.role = role
        self.password_hash = password_hash


class UsernameTakenError(Exception):
    pass


class EmailTakenError(Exception):
    pass


class InvalidLoginError(Exception):
    pass
