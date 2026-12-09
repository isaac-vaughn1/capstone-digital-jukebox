"""Patrons stored in the SQLite db"""

from datetime import datetime, timezone
from capstone_digital_jukebox.models.Patron import Patron
from capstone_digital_jukebox.queries import patrons
from capstone_digital_jukebox.repositories.PatronRepository import PatronRepository


def _to_patron(row) -> Patron:
    """
    Turn a patrons row into a Patron object

    Args:
        row: A row from the patrons table (list_connected_patrons also has username)
    """

    return Patron(session_id=row["session_id"], client_token=row["client_token"], patron_id=row["patron_id"],
                  user_id=row["user_id"], username=row["username"] if "username" in row.keys() else None,
                  status=row["status"],
                  connected_at=datetime.fromisoformat(row["connected_at"]).replace(tzinfo=timezone.utc))


class SqlitePatronRepository(PatronRepository):
    def __init__(self, db):
        self.db = db

    def get(self, patron_id):
        row = patrons.get_patron(self.db, patron_id)

        return _to_patron(row) if row else None

    def find_by_token(self, session_id, client_token):
        row = patrons.get_patron_by_token(self.db, session_id, client_token)

        return _to_patron(row) if row else None

    def list_connected(self, session_id):
        return [_to_patron(row) for row in patrons.list_connected_patrons(self.db, session_id)]

    def disconnect(self, patron_id):
        patrons.disconnect_patron(self.db, patron_id)

    def save(self, patron):
        # find_or_create_patron also reconnects a disconnected patron and attaches a login
        row = patrons.find_or_create_patron(self.db, patron.session_id, patron.client_token, patron.user_id)
        patron.patron_id = row["patron_id"]
        patron.user_id = row["user_id"]
        patron.status = row["status"]

    def delete(self, patron_id):
        raise NotImplementedError("patrons are kept as history")
