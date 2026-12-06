from typing import Callable

from capstone_digital_jukebox.repositories.DatabaseInterface import Repository, InMemoryRepository
from capstone_digital_jukebox.models.Session import Session

from abc import abstractmethod 

class SessionRepository(Repository[Session]):
    @abstractmethod
    def find_active_by_venue(self, venue_id) -> Session | None :
        pass    

class InMemorySessionRepository(SessionRepository, InMemoryRepository[Session]):
    def __init__(self):
        super().__init__(id_of=lambda session: session.session_id)
        self._next_id = 0

    def save(self, session):
        # Same as the db; a new session gets the next number as its ID
        if session.session_id is None:
            self._next_id += 1
            session.session_id = self._next_id

        super().save(session)

    def find_active_by_venue(self, venue_id):
        matching_sessions = self._where(lambda session: session.venue_id == venue_id and session.is_active)
        return matching_sessions[0] if matching_sessions else None
