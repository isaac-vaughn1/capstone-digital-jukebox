import secrets
from capstone_digital_jukebox.models.Patron import Patron, PatronNotFoundError
from capstone_digital_jukebox.models.Session import Session, SessionNotFoundError, SessionAlreadyEndedError
from capstone_digital_jukebox.models.User import User
from capstone_digital_jukebox.repositories.PatronRepository import PatronRepository
from capstone_digital_jukebox.repositories.SessionRepository import SessionRepository
from capstone_digital_jukebox.models.Ban import PatronBannedError
from capstone_digital_jukebox.repositories.BanRepository import BanRepository


class PatronService:
    def __init__(self, patron_repo: PatronRepository, session_repo: SessionRepository,
                 ban_repo: BanRepository | None = None):
        self.patron_repo = patron_repo
        self.session_repo = session_repo
        self.ban_repo = ban_repo

    def join(self, code: str, client_token: str | None, user: User | None) -> tuple[Session, Patron]:
        """Join the session behind a join code. Same client_token = same patron as last time"""
        session = self.session_repo.find_by_code(code.strip().upper())
        if not session:
            raise SessionNotFoundError(f"No session with join code {code}.")
        if not session.is_active:
            raise SessionAlreadyEndedError(f"Session {session.session_id} is already ended.")

        user_id = user.user_id if user else None
        if self.ban_repo and self.ban_repo.is_banned(session.venue_id, user_id, client_token):
            raise PatronBannedError(f"Patron is blocked at venue {session.venue_id}.")

        patron = Patron(session_id=session.session_id, client_token=client_token or secrets.token_urlsafe(16),
                        user_id=user_id)
        self.patron_repo.save(patron)
        if user:
            patron.username = user.username
        return session, patron

    def list_connected(self, session_id: int) -> list[Patron]:
        if not self.session_repo.get(session_id):
            raise SessionNotFoundError(f"No session {session_id}.")
        return self.patron_repo.list_connected(session_id)

    def leave(self, session_id: int, client_token: str) -> None:
        """Take this browser off the session's connected list. Their songs stay in the queue"""
        if not self.session_repo.get(session_id):
            raise SessionNotFoundError(f"No session {session_id}.")
        patron = self.patron_repo.find_by_token(session_id, client_token)
        if patron is None:
            raise PatronNotFoundError(f"No patron with that token in session {session_id}.")
        self.patron_repo.disconnect(patron.patron_id)
