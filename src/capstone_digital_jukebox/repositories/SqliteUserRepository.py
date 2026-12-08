import sqlite3

from capstone_digital_jukebox.models.User import User
from capstone_digital_jukebox.queries import accounts


def _to_user(row) -> User | None:
    if row is None:
        return None
    return User(
        username=row["username"],
        email=row["email"],
        role=row["role"],
        user_id=row["user_id"],
        password_hash=row["password_hash"] if "password_hash" in row.keys() else None,
    )


class SqliteUserRepository:
    def __init__(self, db: sqlite3.Connection):
        self.db = db

    def get(self, user_id: int) -> User | None:
        return _to_user(accounts.get_user(self.db, user_id))

    def find_by_username(self, username: str) -> User | None:
        return _to_user(accounts.get_user_by_username(self.db, username))

    def find_by_email(self, email: str) -> User | None:
        return _to_user(accounts.get_user_by_email(self.db, email))

    def save_patron(self, username: str, email: str, password_hash: str) -> int:
        return accounts.create_user(self.db, username, email, password_hash, role="patron")

    def save_owner_with_venue(self, username: str, email: str, password_hash: str,
                              venue_name: str) -> tuple[int, int]:
        return accounts.create_owner_with_venue(self.db, username, email, password_hash, venue_name)
