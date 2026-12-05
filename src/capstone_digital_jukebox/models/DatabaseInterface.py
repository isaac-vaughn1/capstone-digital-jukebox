from abc import ABC, abstractmethod


from capstone_digital_jukebox.models.Venue import Venue
from capstone_digital_jukebox.models.Session import Session

class DatabaseInterface(ABC):
    @abstractmethod
    def get_venue(self, venue_id: str):
        pass
    def create_session(self, venue_id: str):
        pass
    def end_session(self, session_id: str):
        pass
    def create_venue(self, name: str):
        pass

class InMemoryDatabase(DatabaseInterface):
    def __init__(self):
        self.venues = {}
        self.sessions = {}

    def get_venue(self, venue_id: str):
        return self.venues.get(venue_id)

    def create_session(self, venue_id: str):
        session = Session(venue_id)
        self.sessions[session.session_id] = session
        return session

    def end_session(self, session_id: str):
        session = self.sessions.get(session_id)
        if session:
            return session.end_session()
        else:
            return {"message": "Session not found."}

    def create_venue(self, name: str):
        venue = Venue(name)
        self.venues[venue.venue_id] = venue
        return venue