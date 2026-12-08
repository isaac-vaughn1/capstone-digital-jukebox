from datetime import datetime, timezone

class PatronNotFoundError(Exception):
    pass


class Patron:
    def __init__(self, session_id: int, client_token: str, patron_id: int | None = None,
                 user_id: int | None = None, username: str | None = None, status: str = "guest",
                 connected_at: datetime | None = None):
        self.patron_id = patron_id
        self.session_id = session_id
        self.client_token = client_token  # random id the browser keeps so it's the same patron next time
        self.user_id = user_id            # None for guests
        self.username = username
        self.status = status              # guest logged_in or disconnected
        self.connected_at = connected_at or datetime.now(timezone.utc)

    @property
    def display_name(self) -> str:
        return self.username or f"Guest #{self.patron_id}"
