from capstone_digital_jukebox.repositories.SessionRepository import InMemorySessionRepository
from capstone_digital_jukebox.services.SessionService import SessionService
session_repo = InMemorySessionRepository()

def get_session_service() -> SessionService:
    return SessionService(session_repo)