from capstone_digital_jukebox.repositories.SessionRepository import InMemorySessionRepository
from capstone_digital_jukebox.services.SessionService import SessionService
from capstone_digital_jukebox.providers.ProviderInterface import ProviderInterface
from capstone_digital_jukebox.providers.FakeProvider import FakeProvider
from capstone_digital_jukebox.services.QueueService import QueueService
from capstone_digital_jukebox.repositories.QueueRepository import InMemoryQueueRepository

session_repo = InMemorySessionRepository()
music_provider = FakeProvider()
queue_repo = InMemoryQueueRepository()
queue_service = QueueService(queue_repo, session_repo, music_provider)


def get_queue_service() -> QueueService:
    return queue_service    

def get_music_provider() -> ProviderInterface:
    return music_provider

def get_session_service() -> SessionService:
    return SessionService(session_repo)