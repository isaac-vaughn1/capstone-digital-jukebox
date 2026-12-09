import threading
from capstone_digital_jukebox.models.QueueItem import QueueItem, NothingPlayingError
from capstone_digital_jukebox.models.Song import Song
from capstone_digital_jukebox.models.Session import Session, SessionNotFoundError, SessionAlreadyEndedError
from capstone_digital_jukebox.providers.PlayerInterface import PlayerInterface, PlayerUnavailableError
from capstone_digital_jukebox.repositories.DeviceRepository import DeviceRepository
from capstone_digital_jukebox.repositories.SessionRepository import SessionRepository
from capstone_digital_jukebox.services.QueueService import QueueService

class PlaybackState:
    """What has to outlive a single request. The app keeps one (see dependencies.py)"""

    def __init__(self):
        # the player tab and the owner can both change what's playing at the same moment
        self.lock = threading.Lock()
        # sessions the owner paused, so the player tab checking in doesn't start the music again
        self.paused_sessions: set[int] = set()


class NowPlaying:
    """The request playing right now"""

    def __init__(self, source: str, song: Song, paused: bool = False, item: QueueItem | None = None):
        self.source = source  # "request"
        self.song = song
        self.paused = paused
        self.item_id = item.item_id if item else None
        self.patron_id = item.patron_id if item else None
        self.requested_by = item.requested_by if item else None


class PlaybackService:
    """Decides what the venue's player plays. Spotify is told first, then the queue is updated,
    so the queue never says a song is playing when it isn't"""

    def __init__(self, queue_service: QueueService, session_repo: SessionRepository,
                 device_repo: DeviceRepository, player: PlayerInterface, state: PlaybackState):
        self.queue_service = queue_service
        self.session_repo = session_repo
        self.device_repo = device_repo
        self.player = player
        self.state = state

    def sync(self, venue_id: int, playing: bool, ended_song_id: str | None = None) -> QueueItem | None:
        """The player tab checking in. It says whether it's playing and which song just ended, if one did"""
        session = self.session_repo.find_active_by_venue(venue_id)
        if session is None:
            return None

        with self.state.lock:
            current = self.queue_service.get_currently_playing(session.session_id)
            if session.session_id in self.state.paused_sessions:
                pass
            elif current:
                if current.song.song_id == ended_song_id:
                    self.queue_service.finish_current_song(session.session_id)
                    if self._play_next(session) is None:
                        self._pause_quietly(venue_id)  # stop Spotify picking its own songs
            elif not playing:
                self._play_next(session)
            return self.queue_service.get_currently_playing(session.session_id)

    def skip(self, session_id: int) -> QueueItem | None:
        """Skip the playing request and give back the request playing now"""
        session = self._open_session(session_id)
        with self.state.lock:
            self.state.paused_sessions.discard(session_id)
            current = self.queue_service.get_currently_playing(session_id)
            if current is None:
                raise NothingPlayingError(f"No song is playing in session {session_id}.")
            next_item = self.queue_service.get_next_queue_item(session_id)
            device_id = self._device(session.venue_id)
            if next_item:
                self.player.play(next_item.song.song_id, device_id)
            else:
                self.player.pause(device_id)
            self.queue_service.skip_current_song(session_id)
            if next_item:
                self.queue_service.start_next_song(session_id)
            return self.queue_service.get_currently_playing(session_id)

    def pause(self, session_id: int) -> None:
        session = self._open_session(session_id)
        self.player.pause(self._device(session.venue_id))
        self.state.paused_sessions.add(session_id)

    def resume(self, session_id: int) -> None:
        session = self._open_session(session_id)
        self.state.paused_sessions.discard(session_id)
        self.player.resume(self._device(session.venue_id))

    def now_playing(self, session_id: int) -> NowPlaying | None:
        current = self.queue_service.get_currently_playing(session_id)
        if current:
            return NowPlaying("request", current.song, session_id in self.state.paused_sessions, current)
        return None

    def stop(self, venue_id: int) -> None:
        """The session ended. Silence the player if it's there, never fail"""
        self._pause_quietly(venue_id)

    def _play_next(self, session: Session) -> QueueItem | None:
        next_item = self.queue_service.get_next_queue_item(session.session_id)
        if next_item is None:
            return None
        self.player.play(next_item.song.song_id, self._device(session.venue_id))
        return self.queue_service.start_next_song(session.session_id)

    def _pause_quietly(self, venue_id: int) -> None:
        try:
            self.player.pause(self._device(venue_id))
        except PlayerUnavailableError:
            pass

    def _device(self, venue_id: int) -> str:
        device_id = self.device_repo.get_device_id(venue_id)
        if device_id is None:
            raise PlayerUnavailableError("The venue's player isn't open. Open it and click Start Player")
        return device_id

    def _open_session(self, session_id: int) -> Session:
        session = self.session_repo.get(session_id)
        if session is None:
            raise SessionNotFoundError(f"No session {session_id}.")
        if not session.is_active:
            raise SessionAlreadyEndedError(f"Session {session_id} is already ended.")
        return session
