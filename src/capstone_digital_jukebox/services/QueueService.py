from capstone_digital_jukebox.repositories.SessionRepository import SessionRepository
from capstone_digital_jukebox.repositories.QueueRepository import QueueRepository
from capstone_digital_jukebox.providers.ProviderInterface import ProviderInterface
from capstone_digital_jukebox.models.QueueItem import QueueItem, QueueItemStatus
from capstone_digital_jukebox.models.Session import Session, SessionNotFoundError, SessionAlreadyExistsError, SessionAlreadyEndedError
from capstone_digital_jukebox.models.Song import Song, SongNotFoundError

class QueueService:
    def __init__(self, queue_repo: QueueRepository, session_repo: SessionRepository, music_provider: ProviderInterface):
        self.queue_repo = queue_repo
        self.session_repo = session_repo
        self.music_provider = music_provider

    def add_to_queue(self, session_id: str, song_id: str):
        session = self.session_repo.get(session_id)
        if not session:
            raise SessionNotFoundError(f"No active session found for session {session_id}.")
        if not session.is_active:
            raise SessionAlreadyEndedError(f"Session {session.session_id} is already ended.")

        song = self.music_provider.get_song(song_id)
            
        if not song:
            raise SongNotFoundError(f"Song with ID {song_id} not found.")

        queue_item = QueueItem(session_id=session_id, song=song, status=QueueItemStatus.QUEUED)
        self.queue_repo.save(queue_item)
        return queue_item

    def get_queue_for_session(self, session_id: str):
        session = self.session_repo.get(session_id)
        if not session:
            raise SessionNotFoundError(f"No active session found for session {session_id}.")
  
        
        queue = self.queue_repo.list_by_session(session_id)
        return [item for item in queue if item.status == QueueItemStatus.QUEUED]

    def get_next_queue_item(self, session_id: str):
        session = self.session_repo.get(session_id)
        if not session:
            raise SessionNotFoundError(f"No active session found for session {session_id}.")
        if not session.is_active:
            raise SessionAlreadyEndedError(f"Session {session.session_id} is already ended.")


        queue = self.queue_repo.list_by_session(session_id)
        if not queue:
            return None
        return next((item for item in queue if item.status == QueueItemStatus.QUEUED), None)