from datetime import datetime, timezone

class PatronBannedError(Exception):
    pass
class BanNotFoundError(Exception):
    pass


class Ban:
    def __init__(self, venue_id: int, patron_id: int | None = None, reason: str = "Blocked by staff",
                 expires_at: datetime | None = None, ban_id: int | None = None, user_id: int | None = None,
                 client_token: str | None = None, username: str | None = None,
                 created_at: datetime | None = None, is_active: bool = True):
        self.ban_id = ban_id
        self.venue_id = venue_id
        self.patron_id = patron_id
        self.user_id = user_id            # copied from the patron so the ban follows their account
        self.client_token = client_token  # copied from the patron so the ban follows their browser
        self.username = username
        self.reason = reason
        self.expires_at = expires_at      # None = blocked for good
        self.created_at = created_at or datetime.now(timezone.utc)
        self.is_active = is_active

    @property
    def display_name(self) -> str:
        if self.username:
            return self.username
        return f"Guest #{self.patron_id}" if self.patron_id else "Guest"
