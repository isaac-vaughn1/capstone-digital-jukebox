from datetime import datetime, timedelta, timezone
from capstone_digital_jukebox.models.Ban import Ban, BanNotFoundError
from capstone_digital_jukebox.models.Patron import PatronNotFoundError
from capstone_digital_jukebox.models.Session import SessionNotFoundError
from capstone_digital_jukebox.repositories.BanRepository import BanRepository
from capstone_digital_jukebox.repositories.PatronRepository import PatronRepository
from capstone_digital_jukebox.repositories.SessionRepository import SessionRepository


class BanService:
    def __init__(self, ban_repo: BanRepository, patron_repo: PatronRepository, session_repo: SessionRepository):
        self.ban_repo = ban_repo
        self.patron_repo = patron_repo
        self.session_repo = session_repo

    def ban_patron(self, session_id: int, patron_id: int, reason: str | None, minutes: int | None) -> Ban:
        """Block a patron at this session's venue. minutes=None blocks them for good"""
        session = self.session_repo.get(session_id)
        if not session:
            raise SessionNotFoundError(f"No session {session_id}.")
        patron = self.patron_repo.get(patron_id)
        if patron is None or patron.session_id != session_id:
            raise PatronNotFoundError(f"No patron {patron_id} in session {session_id}.")

        expires_at = datetime.now(timezone.utc) + timedelta(minutes=minutes) if minutes else None
        ban = Ban(venue_id=session.venue_id, patron_id=patron_id, reason=reason or "Blocked by staff",
                  expires_at=expires_at)
        self.ban_repo.save(ban)
        return ban

    def list_bans(self, venue_id: int) -> list[Ban]:
        return self.ban_repo.list_active(venue_id)

    def lift_ban(self, venue_id: int, ban_id: int) -> Ban:
        ban = self.ban_repo.get(ban_id)
        if ban is None or ban.venue_id != venue_id or not ban.is_active:
            raise BanNotFoundError(f"No active ban {ban_id} at venue {venue_id}.")
        self.ban_repo.lift(ban_id)
        self._reconnect(ban)
        return self.ban_repo.get(ban_id)

    def _reconnect(self, ban: Ban) -> None:
        """Put the patron back on the connected list if their session is still going and nothing else bans them"""
        patron = self.patron_repo.get(ban.patron_id) if ban.patron_id else None
        if patron is None:
            return
        session = self.session_repo.get(patron.session_id)
        if session is None or not session.is_active:
            return
        if self.ban_repo.is_banned(ban.venue_id, patron.user_id, patron.client_token):
            return  # they have another ban
        self.patron_repo.save(patron)
