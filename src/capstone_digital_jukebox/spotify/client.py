import os
import logging
from dotenv import load_dotenv
import spotipy
from spotipy.oauth2 import SpotifyOAuth, SpotifyOauthError
from spotipy.exceptions import SpotifyException

load_dotenv()

REQUIRED_ENV_VARS = [
    "SPOTIPY_CLIENT_ID",
    "SPOTIPY_CLIENT_SECRET",
    "SPOTIPY_REDIRECT_URI",
]

#permissions needed for browser audio playback, queue control, and reading venue playlists
SCOPES = (
    "streaming user-read-email user-read-private "
    "user-modify-playback-state user-read-playback-state playlist-read-private"
)

#shared instances so we don't re-authenticate on every api call
_auth_manager: SpotifyOAuth | None = None
_client: spotipy.Spotify | None = None


#initialize spotify client on startup
def create_client(verify_connection: bool = True) -> spotipy.Spotify:
    global _auth_manager, _client

    #fail early if .env is missing any required credentials
    missing = [var for var in REQUIRED_ENV_VARS if not os.getenv(var)]
    if missing:
        raise EnvironmentError(
            f"Missing required Spotify environment variables: {', '.join(missing)}. "
            "Verify .env file."
        )

    try:
        #stores/refreshes tokens in .spotify_cache so the venue only logs in once
        auth_manager = SpotifyOAuth(
            scope=SCOPES,
            cache_path=".spotify_cache",
        )
        client = spotipy.Spotify(auth_manager=auth_manager)

        #forces an immediate auth check
        if verify_connection:
            client.current_user()

        _auth_manager = auth_manager
        _client = client
        return _client

    except SpotifyOauthError as e:
        logging.error(f"Spotify OAuth configuration or login failed: {e}")
        raise
    except SpotifyException as e:
        logging.error(f"Spotify API error (HTTP {e.http_status}): {e.msg}")
        raise
    except OSError as e:
        logging.error(f"Failed to read/write .spotify_cache: {e}")
        raise


#caches client so it's only created once
def get_client() -> spotipy.Spotify:
    if _client is None:
        return create_client(verify_connection=False)
    return _client


#returns fresh access token
def get_frontend_token() -> str:
    if _auth_manager is None:
        create_client(verify_connection=False)
    try:
        token_info = _auth_manager.get_access_token()
        return token_info["access_token"]
    except SpotifyOauthError as e:
        logging.error(f"Failed to retrieve frontend Spotify token: {e}")
        raise