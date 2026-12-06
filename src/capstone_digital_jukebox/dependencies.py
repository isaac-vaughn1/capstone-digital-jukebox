from capstone_digital_jukebox.repositories.SessionRepository import InMemorySessionRepository
from capstone_digital_jukebox.services.SessionService import SessionService
from capstone_digital_jukebox.providers.ProviderInterface import ProviderInterface
from capstone_digital_jukebox.providers.FakeProvider import FakeProvider

session_repo = InMemorySessionRepository()
music_provider = FakeProvider()

def get_music_provider() -> ProviderInterface:
    return music_provider

def get_session_service() -> SessionService:
    return SessionService(session_repo)