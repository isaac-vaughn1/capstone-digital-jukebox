import sqlite3

from werkzeug.security import check_password_hash, generate_password_hash

from capstone_digital_jukebox.models.User import (
    User, UsernameTakenError, EmailTakenError, InvalidLoginError,
)
from capstone_digital_jukebox.models.Venue import Venue
from capstone_digital_jukebox.repositories.SqliteUserRepository import SqliteUserRepository
from capstone_digital_jukebox.repositories.SqliteVenueRepository import SqliteVenueRepository


class AuthService:
    def __init__(self, users: SqliteUserRepository, venues: SqliteVenueRepository):
        self.users = users
        self.venues = venues

    def sign_up(self, username: str, email: str, password: str, role: str,
                venue_name: str | None = None) -> tuple[User, Venue | None]:
        if self.users.find_by_username(username):
            raise UsernameTakenError()
        if self.users.find_by_email(email):
            raise EmailTakenError()

        password_hash = generate_password_hash(password)
        try:
            if role == "owner":
                user_id, venue_id = self.users.save_owner_with_venue(
                    username, email, password_hash, venue_name)
                return self.users.get(user_id), self.venues.get(venue_id)
            user_id = self.users.save_patron(username, email, password_hash)
            return self.users.get(user_id), None
        except sqlite3.IntegrityError:
            raise UsernameTakenError()

    def log_in(self, username: str, password: str) -> User:
        user = self.users.find_by_username(username)
        if user is None or not check_password_hash(user.password_hash, password):
            raise InvalidLoginError()  # same error for both so we don't leak which usernames exist
        return user
