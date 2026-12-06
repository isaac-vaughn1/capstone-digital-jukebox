from capstone_digital_jukebox.models.Session import Session
from capstone_digital_jukebox.repositories.SessionRepository import SessionRepository

class SessionAlreadyExistsError(Exception):
    pass
class SessionNotFoundError(Exception):
    pass
class SessionAlreadyEndedError(Exception):
    pass
class VenueNotReadyError(Exception):
    pass

class SessionService:
    def __init__(self, repo: SessionRepository):
        self.repo = repo

    def start_session(self, venue_id):
        test = self.repo.find_active_by_venue(venue_id=venue_id)
        if test:
            raise SessionAlreadyExistsError(f"An active session already exists for venue {venue_id}.")
        session = Session(venue_id=venue_id, active=True)
        if session:
            self.repo.save(session)

        return session

    def end_session(self, session_id):
        session = self.repo.get(session_id)
        if not session:
            raise SessionNotFoundError(f"No active session found for session {session_id}.")
        if not session.is_active:
            raise SessionAlreadyEndedError(f"Session {session.session_id} is already ended.")
        session.end_session()
        self.repo.save(session)

        return session

    def get_active_session(self, venue_id):
        session = self.repo.find_active_by_venue(venue_id)
        if not session:
            raise SessionNotFoundError(f"No active session found for venue {venue_id}.")
        return session
