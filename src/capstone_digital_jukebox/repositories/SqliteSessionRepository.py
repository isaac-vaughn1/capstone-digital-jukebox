"""Sessions stored in the SQLite db"""

import sqlite3
from capstone_digital_jukebox.models.Session import Session, make_join_code
from capstone_digital_jukebox.queries import sessions
from capstone_digital_jukebox.repositories.SessionRepository import SessionRepository
from capstone_digital_jukebox.services.SessionService import VenueNotReadyError


def _to_session(row) -> Session:
    """
    Turn a sessions row into a Session object

    Args:
        row: A row from the sessions table
    """

    return Session(venue_id=row["venue_id"], active=row["status"] != "ended",
                   session_id=row["session_id"], qr_code=row["qr_code"], venue_name=row["venue_name"])


class SqliteSessionRepository(SessionRepository):
    def __init__(self, db):
        self.db = db

    def get(self, session_id):
        row = sessions.get_session(self.db, session_id)

        return _to_session(row) if row else None

    def find_active_by_venue(self, venue_id):
        row = sessions.get_active_session(self.db, venue_id)

        return _to_session(row) if row else None

    def find_by_code(self, code):
        row = sessions.get_session_by_qr(self.db, code)

        return _to_session(row) if row else None

    def save(self, session):
        # no ID means it's new
        if session.session_id is None:
            for _ in range(5):  # codes are unique so if one is already taken just try another
                code = make_join_code()
                try:
                    session.session_id = sessions.start_session(self.db, session.venue_id, code)
                except ValueError as error:
                    raise VenueNotReadyError(str(error)) from error
                except sqlite3.IntegrityError:
                    continue
                session.qr_code = code
                return
            raise RuntimeError("Couldn't make a unique join code")

        if not session.is_active:
            sessions.end_session(self.db, session.session_id)

    def delete(self, session_id):
        raise NotImplementedError("sessions are kept as history")
