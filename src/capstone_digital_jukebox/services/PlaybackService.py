import logging
import threading
import time
from capstone_digital_jukebox.models.QueueItem import QueueItem
from capstone_digital_jukebox.models.Song import Song
from capstone_digital_jukebox.models.Session import Session, SessionNotFoundError, SessionAlreadyEndedError
from capstone_digital_jukebox.providers.PlayerInterface import PlayerInterface, PlayerUnavailableError
from capstone_digital_jukebox.repositories.DeviceRepository import DeviceRepository
from capstone_digital_jukebox.repositories.SessionRepository import SessionRepository
from capstone_digital_jukebox.services.AmbientService import AmbientService
from capstone_digital_jukebox.services.QueueService import QueueService

# give Spotify time to report the ambient music started before trying again
AMBIENT_START_SECONDS = 10
# nothing to play as ambient music (no playlist, genres or history), don't keep asking
AMBIENT_RETRY_SECONDS = 30
# a request the player hasn't reported yet only gets sent again after this long
REPLAY_AFTER_SECONDS = 10

class PlaybackState:
    """What has to outlive a single request. The app keeps one (see dependencies.py)"""

    def __init__(self):
        # the player tab and the owner can both change what's playing at the same moment
        self.lock = threading.Lock()
        # sessions the owner paused, so the player tab checking in doesn't start the music again
        self.paused_sessions: set[int] = set()
        # session_id -> when ambient music may be started again
        self.ambient_wait_until: dict[int, float] = {}
        # venue_id -> (the ambient song the player tab says it's on, whether it's playing)
        self.ambient_now: dict[int, tuple[Song, bool]] = {}
        # venue_id -> {song_id: when it last played as ambient music}, so they don't come right back
        self.ambient_played: dict[int, dict[str, float]] = {}
        # session_id -> when the playing request was sent to the player
        self.request_started: dict[int, float] = {}


class NowPlaying:
    """A patron's request, or an ambient song when no request is playing"""

    def __init__(self, source: str, song: Song, paused: bool = False, item: QueueItem | None = None):
        self.source = source  # "request" or "ambient"
        self.song = song
        self.paused = paused
        self.item_id = item.item_id if item else None
        self.patron_id = item.patron_id if item else None
        self.requested_by = item.requested_by if item else None


class PlaybackService:
    """Decides what the venue's player plays. Spotify is told first, then the queue is updated,
    so the queue never says a song is playing when it isn't"""

    def __init__(self, queue_service: QueueService, session_repo: SessionRepository,
                 device_repo: DeviceRepository, player: PlayerInterface, state: PlaybackState,
                 ambient_service: AmbientService | None = None):
        self.queue_service = queue_service
        self.session_repo = session_repo
        self.device_repo = device_repo
        self.player = player
        self.state = state
        self.ambient_service = ambient_service

    def sync(self, venue_id: int, playing: bool, ended_song_id: str | None = None,
             track: Song | None = None) -> QueueItem | None:
        """The player tab checking in. It says whether it's playing, which song just ended if one did,
        and the song it's on (track)"""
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
                    self._play_next_or_ambient(session)
                elif track is None and not playing and self._request_started_a_while_ago(session.session_id):
                    # the player tab was reopened (or Spotify moved away) mid-request, start the request again
                    self.player.play(current.song.song_id, self._device(venue_id))
                    self.state.request_started[session.session_id] = time.time()
            elif ended_song_id or not playing:
                # ambient music only gives way to a request between songs
                if self._play_next(session) is None and not playing:
                    self._play_ambient(session)

            current = self.queue_service.get_currently_playing(session.session_id)
            self._remember_ambient(venue_id, None if current else track, playing)
            return current

    def skip(self, session_id: int) -> QueueItem | None:
        """Skip the playing request (or ambient song) and give back the request playing now"""
        session = self._open_session(session_id)
        with self.state.lock:
            self.state.paused_sessions.discard(session_id)
            current = self.queue_service.get_currently_playing(session_id)
            next_item = self.queue_service.get_next_queue_item(session_id)
            device_id = self._device(session.venue_id)
            if next_item:
                self.player.play(next_item.song.song_id, device_id)
                self.state.request_started[session_id] = time.time()
            elif current:
                if not self._play_ambient(session):
                    self.player.pause(device_id)
            else:
                self.player.next_track(device_id)  # skipping an ambient song
            if current:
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

        session = self.session_repo.get(session_id)
        ambient = self.state.ambient_now.get(session.venue_id) if session.is_active else None
        if ambient:
            song, playing = ambient
            return NowPlaying("ambient", song, paused=not playing)
        return None

    def stop(self, venue_id: int) -> None:
        """The session ended. Silence the player if it's there, never fail"""
        self.state.ambient_now.pop(venue_id, None)
        self._pause_quietly(venue_id)

    def _remember_ambient(self, venue_id: int, track: Song | None, playing: bool) -> None:
        """Keep what ambient song is on for now_playing(), and count it as played"""
        if track is None:
            self.state.ambient_now.pop(venue_id, None)
            return
        self.state.ambient_now[venue_id] = (track, playing)
        if playing:
            self.state.ambient_played.setdefault(venue_id, {})[track.song_id] = time.time()

    def _play_next(self, session: Session) -> QueueItem | None:
        next_item = self.queue_service.get_next_queue_item(session.session_id)
        if next_item is None:
            return None
        self.player.play(next_item.song.song_id, self._device(session.venue_id))
        self.state.request_started[session.session_id] = time.time()
        return self.queue_service.start_next_song(session.session_id)

    def _request_started_a_while_ago(self, session_id: int) -> bool:
        # not there at all after a server restart, which counts as a while ago
        return time.time() - self.state.request_started.get(session_id, 0) > REPLAY_AFTER_SECONDS

    def _play_next_or_ambient(self, session: Session) -> None:
        if self._play_next(session) is None and not self._play_ambient(session):
            self._pause_quietly(session.venue_id)  # stop Spotify picking its own songs

    def _play_ambient(self, session: Session) -> bool:
        """Start the venue's ambient music. False if there's none to play right now"""
        if self.ambient_service is None or time.time() < self.state.ambient_wait_until.get(session.session_id, 0):
            return False
        already_played = self.state.ambient_played.get(session.venue_id, {})
        try:
            ambient = self.ambient_service.pick(session.venue_id, already_played)
        except Exception:
            logging.exception(f"Couldn't pick ambient music for venue {session.venue_id}")
            ambient = None
        if ambient is None:
            self.state.ambient_wait_until[session.session_id] = time.time() + AMBIENT_RETRY_SECONDS
            return False
        if ambient.started_over:
            self.state.ambient_played.pop(session.venue_id, None)

        device_id = self._device(session.venue_id)
        if ambient.spotify_playlist_id:
            self.player.play_playlist(ambient.spotify_playlist_id, device_id)
        else:
            self.player.play_songs(ambient.song_ids, device_id)
        self.state.ambient_wait_until[session.session_id] = time.time() + AMBIENT_START_SECONDS
        return True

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
