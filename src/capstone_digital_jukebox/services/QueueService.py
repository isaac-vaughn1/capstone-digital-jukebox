from capstone_digital_jukebox.repositories.SessionRepository import SessionRepository
from capstone_digital_jukebox.repositories.QueueRepository import QueueRepository
from capstone_digital_jukebox.providers.ProviderInterface import ProviderInterface
from capstone_digital_jukebox.models.QueueItem import (
    QueueItem, QueueItemStatus, QueueEmptyError, NothingPlayingError, PlayerBusyError,
    QueueItemNotFoundError, ItemNotWaitingError,
)
from capstone_digital_jukebox.models.Session import SessionNotFoundError, SessionAlreadyEndedError
from capstone_digital_jukebox.models.Song import SongNotFoundError
from capstone_digital_jukebox.repositories.PatronRepository import PatronRepository
from capstone_digital_jukebox.models.Patron import PatronNotFoundError
from capstone_digital_jukebox.models.Ban import PatronBannedError
from capstone_digital_jukebox.repositories.BanRepository import BanRepository
from capstone_digital_jukebox.models.VenueSettings import RequestRejectedError
from capstone_digital_jukebox.repositories.SettingsRepository import SettingsRepository

class QueueService:
    def __init__(self, queue_repo: QueueRepository, session_repo: SessionRepository,
                 music_provider: ProviderInterface, patron_repo: PatronRepository | None = None,
                 ban_repo: BanRepository | None = None, settings_repo: SettingsRepository | None = None):
        self.queue_repo = queue_repo
        self.session_repo = session_repo
        self.music_provider = music_provider
        self.patron_repo = patron_repo
        self.ban_repo = ban_repo
        self.settings_repo = settings_repo

    def add_to_queue(self, session_id: int, song_id: str, client_token: str | None = None,
                     require_patron: bool = False):
        session = self.session_repo.get(session_id)
        if not session:
            raise SessionNotFoundError(f"No active session found for session {session_id}.")
        if not session.is_active:
            raise SessionAlreadyEndedError(f"Session {session.session_id} is already ended.")

        patron_id = self._patron_id(session, client_token, require_patron)
        song = self.music_provider.get_song(song_id)
            
        if not song:
            raise SongNotFoundError(f"Song with ID {song_id} not found.")

        if patron_id is not None:  # the venue's owner can add anything, patrons have to follow the rules
            self._tag_genres(session.venue_id, song)
            self._check_rules(session_id, song)

        queue_item = QueueItem(session_id=session_id, song=song, status=QueueItemStatus.QUEUED, patron_id=patron_id)
        self.queue_repo.save(queue_item)
        return queue_item

    def get_queue_for_session(self, session_id: int):
        session = self.session_repo.get(session_id)
        if not session:
            raise SessionNotFoundError(f"No active session found for session {session_id}.")
  
        return self._waiting(session_id)

    def list_my_requests(self, session_id: int, client_token: str) -> list[QueueItem]:
        """Every song this patron asked for in this session (any status), newest first"""
        session = self.session_repo.get(session_id)
        if not session:
            raise SessionNotFoundError(f"No session {session_id}.")
        patron = self.patron_repo.find_by_token(session_id, client_token) if self.patron_repo else None
        if patron is None:
            raise PatronNotFoundError(f"No patron with that token in session {session_id}.")

        mine = [item for item in self.queue_repo.list_by_session(session_id) if item.patron_id == patron.patron_id]
        return sorted(mine, key=lambda item: (item.added_at, item.item_id), reverse=True)

    def get_next_queue_item(self, session_id: int):
        session = self.session_repo.get(session_id)
        if not session:
            raise SessionNotFoundError(f"No active session found for session {session_id}.")
        if not session.is_active:
            raise SessionAlreadyEndedError(f"Session {session.session_id} is already ended.")

        waiting = self._waiting(session_id)
        return waiting[0] if waiting else None


    def start_next_song(self, session_id: int):
        session = self.session_repo.get(session_id)
        if not session:
            raise SessionNotFoundError(f"No active session found for session {session_id}.")
        if not session.is_active:
            raise SessionAlreadyEndedError(f"Session {session.session_id} is already ended.")
        if any(item.status == QueueItemStatus.PLAYING for item in self.queue_repo.list_by_session(session_id)):
            raise PlayerBusyError(f"A song is already playing in session {session_id}.")
        next_item = self.get_next_queue_item(session_id)
        if not next_item:
            raise QueueEmptyError(f"No queued songs found for session {session_id}.")
        next_item.status = QueueItemStatus.PLAYING
        self.queue_repo.save(next_item)
        return next_item

    def get_currently_playing(self, session_id: int):
        session = self.session_repo.get(session_id)
        if not session:
            raise SessionNotFoundError(f"No active session found for session {session_id}.")
        queue = self.queue_repo.list_by_session(session_id)
        playing = next((item for item in queue if item.status == QueueItemStatus.PLAYING), None)
        if not playing:
            return None
        return playing

    def skip_current_song(self, session_id: int):
        session = self.session_repo.get(session_id)
        if not session:
            raise SessionNotFoundError(f"No active session found for session {session_id}.")
        if not session.is_active:
            raise SessionAlreadyEndedError(f"Session {session.session_id} is already ended.")
        current_item = self.get_currently_playing(session_id)
        if not current_item:
            raise NothingPlayingError(f"No song is currently playing in session {session_id}.")
        current_item.status = QueueItemStatus.SKIPPED
        self.queue_repo.save(current_item)
        return current_item

    def finish_current_song(self, session_id: int):
        session = self.session_repo.get(session_id)
        if not session:
            raise SessionNotFoundError(f"No active session found for session {session_id}.")
        if not session.is_active:
            raise SessionAlreadyEndedError(f"Session {session.session_id} is already ended.")
        current_item = self.get_currently_playing(session_id)
        if not current_item:
            raise NothingPlayingError(f"No song is currently playing in session {session_id}.")
        current_item.status = QueueItemStatus.PLAYED
        self.queue_repo.save(current_item)
        return current_item

    def remove_item(self, session_id: int, item_id: int) -> QueueItem:
        item = self._waiting_item(session_id, item_id)
        item.status = QueueItemStatus.REMOVED
        item.position = None
        self.queue_repo.save(item)
        return item

    def move_item(self, session_id: int, item_id: int, new_position: int) -> list[QueueItem]:
        """Move a waiting song (1 = next in line) and give back the new queue"""
        self._waiting_item(session_id, item_id)
        self.queue_repo.move(item_id, new_position)
        return self._waiting(session_id)

    def _waiting(self, session_id: int) -> list[QueueItem]:
        """Songs waiting to play, in line order"""
        queue = self.queue_repo.list_by_session(session_id)
        waiting = [item for item in queue if item.status == QueueItemStatus.QUEUED]
        return sorted(waiting, key=lambda item: (item.position is None, item.position or 0, item.added_at))

    def _tag_genres(self, venue_id: int, song) -> None:
        """Ask the provider which of the venue's allowed genres the song fits (Spotify doesn't send genres)"""
        settings = self.settings_repo.get(venue_id) if self.settings_repo else None
        if settings and settings.allowed_genres:
            song.genres = self.music_provider.tag_genres(song, settings.allowed_genres)

    def _check_rules(self, session_id: int, song) -> None:
        """Raise RequestRejectedError if this request breaks one of the venue's settings"""
        facts = self.settings_repo.request_facts(session_id, song) if self.settings_repo else None
        if facts is None:
            return
        if facts["is_explicit"] and not facts["explicit_allowed"]:
            raise RequestRejectedError("This venue doesn't allow explicit songs")
        if not facts["genre_allowed"]:
            raise RequestRejectedError("This venue doesn't allow that genre")
        if facts["already_waiting"]:
            raise RequestRejectedError("That song is already in the queue")
        if facts["waiting_count"] >= facts["queue_limit"]:
            raise RequestRejectedError("The queue is full, try again after a few songs play")
        if facts["in_repeat_window"]:
            raise RequestRejectedError("That song played recently, it can be requested again after "
                                       f"{facts['repeat_cooldown_minutes']} minutes")

    def _patron_id(self, session, client_token: str | None, require_patron: bool) -> int | None:
        """The patron behind this browser, or None when the venue adds a song itself"""
        if client_token is None:
            if require_patron:
                raise PatronNotFoundError(f"Session {session.session_id} needs a client_token to request songs.")
            return None
        patron = self.patron_repo.find_by_token(session.session_id, client_token) if self.patron_repo else None
        if patron is None:
            raise PatronNotFoundError(f"No patron with that token in session {session.session_id}.")
        if self.ban_repo and self.ban_repo.is_banned(session.venue_id, patron.user_id, patron.client_token):
            raise PatronBannedError(f"Patron {patron.patron_id} is blocked at venue {session.venue_id}.")
        if patron.status == "disconnected":  # back after a ban ended, show them as connected again
            self.patron_repo.save(patron)
        return patron.patron_id

    def _waiting_item(self, session_id: int, item_id: int) -> QueueItem:
        """The item checked to be in this open session and still waiting"""
        session = self.session_repo.get(session_id)
        if not session:
            raise SessionNotFoundError(f"No active session found for session {session_id}.")
        if not session.is_active:
            raise SessionAlreadyEndedError(f"Session {session.session_id} is already ended.")

        item = self.queue_repo.get(item_id)
        if item is None or item.session_id != session_id:
            raise QueueItemNotFoundError(f"No queue item {item_id} in session {session_id}.")
        if item.status != QueueItemStatus.QUEUED:
            raise ItemNotWaitingError(f"Queue item {item_id} isn't waiting (it's {item.status.value}).")
        return item
