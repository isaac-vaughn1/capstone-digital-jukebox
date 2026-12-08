import sqlite3

from capstone_digital_jukebox.models.Venue import Venue
from capstone_digital_jukebox.queries import venues as venue_queries
from capstone_digital_jukebox.queries import sessions as session_queries


def _to_venue(row) -> Venue | None:
    if row is None:
        return None
    return Venue(owner_id=row["owner_id"], name=row["name"], status=row["status"],
                 venue_id=row["venue_id"])


class SqliteVenueRepository:
    def __init__(self, db: sqlite3.Connection):
        self.db = db

    def get(self, venue_id: int) -> Venue | None:
        return _to_venue(venue_queries.get_venue(self.db, venue_id))

    def find_by_owner(self, owner_id: int) -> Venue | None:
        return _to_venue(venue_queries.get_venue_by_owner(self.db, owner_id))

    def list_pending(self) -> list[dict]:
        # plain dicts so the admin page also gets owner_username / owner_email
        return [dict(row) for row in venue_queries.list_pending_venues(self.db)]

    def save(self, venue: Venue) -> None:
        # only approve/reject goes through here, idle to hosting is handled by start/end session
        if venue.status not in ("idle", "rejected"):
            raise ValueError("save() only approves or rejects a venue")
        venue_queries.set_venue_status(self.db, venue.venue_id, venue.status)

    def venue_id_for_session(self, session_id: int) -> int | None:
        row = session_queries.get_session(self.db, session_id)
        return None if row is None else row["venue_id"]
