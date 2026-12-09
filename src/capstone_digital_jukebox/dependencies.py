import os
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from capstone_digital_jukebox.auth import read_token
from capstone_digital_jukebox.models.User import User
from capstone_digital_jukebox.repositories.SqliteUserRepository import SqliteUserRepository
from capstone_digital_jukebox.repositories.SqliteVenueRepository import SqliteVenueRepository
from capstone_digital_jukebox.services.AuthService import AuthService
from capstone_digital_jukebox.services.VenueService import VenueService
from capstone_digital_jukebox.db import get_db
from capstone_digital_jukebox.repositories.SqliteSessionRepository import SqliteSessionRepository
from capstone_digital_jukebox.repositories.SqliteQueueRepository import SqliteQueueRepository
from capstone_digital_jukebox.services.SessionService import SessionService
from capstone_digital_jukebox.services.QueueService import QueueService
from capstone_digital_jukebox.providers.ProviderInterface import ProviderInterface
from capstone_digital_jukebox.providers.FakeProvider import FakeProvider
from capstone_digital_jukebox.models.Venue import NotVenueOwnerError
from capstone_digital_jukebox.repositories.SqlitePatronRepository import SqlitePatronRepository
from capstone_digital_jukebox.services.PatronService import PatronService
from capstone_digital_jukebox.repositories.SqliteBanRepository import SqliteBanRepository
from capstone_digital_jukebox.services.BanService import BanService
from capstone_digital_jukebox.repositories.SqliteSettingsRepository import SqliteSettingsRepository
from capstone_digital_jukebox.services.SettingsService import SettingsService
from capstone_digital_jukebox.providers.SpotifyProvider import SpotifyProvider
from capstone_digital_jukebox.repositories.SqliteDeviceRepository import SqliteDeviceRepository
from capstone_digital_jukebox.services.DeviceService import DeviceService
from capstone_digital_jukebox.providers.SpotifyPlayer import SpotifyPlayer
from capstone_digital_jukebox.providers.FakePlayer import FakePlayer
from capstone_digital_jukebox.services.PlaybackService import PlaybackService, PlaybackState
from capstone_digital_jukebox.repositories.SqliteAmbientRepository import SqliteAmbientRepository
from capstone_digital_jukebox.services.AmbientService import AmbientService
from capstone_digital_jukebox import spotify
from capstone_digital_jukebox.services.GenreService import GenreService, load_genres

# MUSIC_PROVIDER=spotify in .env uses the real catalog and plays on the venue's Spotify player
use_spotify = os.getenv("MUSIC_PROVIDER") == "spotify"
music_provider = SpotifyProvider() if use_spotify else FakeProvider()
music_player = SpotifyPlayer() if use_spotify else FakePlayer()
list_spotify_playlists = spotify.get_venue_playlists if use_spotify else (lambda: [])
spotify_playlist_songs = spotify.get_playlist_songs if use_spotify else (lambda playlist_id: [])
playback_state = PlaybackState()
genre_list = load_genres()

def get_music_provider() -> ProviderInterface:
    return music_provider

def get_session_service(db = Depends(get_db)) -> SessionService:
    return SessionService(SqliteSessionRepository(db))

def get_queue_service(db = Depends(get_db)) -> QueueService:
    return QueueService(SqliteQueueRepository(db), SqliteSessionRepository(db), music_provider,
                        SqlitePatronRepository(db), SqliteBanRepository(db), SqliteSettingsRepository(db))

def get_auth_service(db = Depends(get_db)) -> AuthService:
    return AuthService(SqliteUserRepository(db), SqliteVenueRepository(db))

def get_venue_service(db = Depends(get_db)) -> VenueService:
    return VenueService(SqliteVenueRepository(db))

def get_patron_service(db = Depends(get_db)) -> PatronService:
    return PatronService(SqlitePatronRepository(db), SqliteSessionRepository(db), SqliteBanRepository(db))

def get_ban_service(db = Depends(get_db)) -> BanService:
    return BanService(SqliteBanRepository(db), SqlitePatronRepository(db), SqliteSessionRepository(db))

def get_settings_service(db = Depends(get_db)) -> SettingsService:
    return SettingsService(SqliteSettingsRepository(db))

def get_device_service(db = Depends(get_db)) -> DeviceService:
    return DeviceService(SqliteDeviceRepository(db))

def get_genre_service() -> GenreService:
    return GenreService(genre_list, music_provider)

def get_ambient_service(db = Depends(get_db)) -> AmbientService:
    return AmbientService(SqliteAmbientRepository(db), SqliteSettingsRepository(db), music_provider,
                          list_spotify_playlists, spotify_playlist_songs)

def get_playback_service(db = Depends(get_db),
                         queue_service: QueueService = Depends(get_queue_service),
                         ambient_service: AmbientService = Depends(get_ambient_service)) -> PlaybackService:
    return PlaybackService(queue_service, SqliteSessionRepository(db), SqliteDeviceRepository(db), music_player,
                           playback_state, ambient_service)


bearer = HTTPBearer(auto_error=False)

def get_current_user(creds: HTTPAuthorizationCredentials | None = Depends(bearer),
                     db = Depends(get_db)) -> User | None:
    """The logged in user, or None for guests"""
    if creds is None:
        return None
    user_id = read_token(creds.credentials)
    if user_id is None:
        return None
    return SqliteUserRepository(db).get(user_id)  # None if the account got deleted

def require_user(user: User | None = Depends(get_current_user)) -> User:
    if user is None:
        raise HTTPException(status_code=401, detail="You need to log in",
                            headers={"WWW-Authenticate": "Bearer"})
    return user

def require_role(*roles: str):
    """Use like Depends(require_role("owner", "admin"))"""
    def check(user: User = Depends(require_user)) -> User:
        if user.role not in roles:
            raise HTTPException(status_code=403, detail="You don't have permission to do that")
        return user
    return check

def require_session_manager(session_id: int,
                            user: User = Depends(require_role("owner", "admin")),
                            venue_service: VenueService = Depends(get_venue_service)) -> User:
    """The logged in owner of this session's venue (or an admin)"""
    try:
        venue_service.check_can_manage_session(user, session_id)
    except NotVenueOwnerError:
        raise HTTPException(status_code=403, detail="You can only manage your own venue")
    return user

def is_session_manager(session_id: int,
                       user: User | None = Depends(get_current_user),
                       venue_service: VenueService = Depends(get_venue_service)) -> bool:
    """True for this session's venue owner (or an admin), False for everyone else. Never raises"""
    if user is None or user.role not in ("owner", "admin"):
        return False
    try:
        venue_service.check_can_manage_session(user, session_id)
        return True
    except NotVenueOwnerError:
        return False

def require_venue_manager(venue_id: int,
                          user: User = Depends(require_role("owner", "admin")),
                          venue_service: VenueService = Depends(get_venue_service)) -> User:
    """The logged in owner of this venue (or an admin)"""
    try:
        venue_service.check_can_manage(user, venue_id)
    except NotVenueOwnerError:
        raise HTTPException(status_code=403, detail="You can only manage your own venue")
    return user
