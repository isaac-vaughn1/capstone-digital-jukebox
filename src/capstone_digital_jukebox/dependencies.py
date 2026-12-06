from fastapi import Depends
from capstone_digital_jukebox.db import get_db
from capstone_digital_jukebox.repositories.SqliteSessionRepository import SqliteSessionRepository
from capstone_digital_jukebox.services.SessionService import SessionService
from capstone_digital_jukebox.providers.ProviderInterface import ProviderInterface
from capstone_digital_jukebox.providers.FakeProvider import FakeProvider
from capstone_digital_jukebox.services.QueueService import QueueService
from capstone_digital_jukebox.repositories.QueueRepository import InMemoryQueueRepository

music_provider = FakeProvider()
queue_repo = InMemoryQueueRepository()

def get_queue_service(db = Depends(get_db)) -> QueueService:
    return QueueService(queue_repo, SqliteSessionRepository(db), music_provider)


def get_music_provider() -> ProviderInterface:
    return music_provider

def get_session_service(db = Depends(get_db)) -> SessionService:
    return SessionService(SqliteSessionRepository(db))
