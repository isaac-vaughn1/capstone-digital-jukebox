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


class SpotifyNotConnectedError(Exception):
    """Nobody has logged the venue's Spotify account in yet, or the login was revoked"""
    pass


def _auth() -> SpotifyOAuth:
    if _auth_manager is None:
        create_client(verify_connection=False)
    return _auth_manager


#the saved login (refreshed if it expired), None if nobody is logged in
def cached_token() -> dict | None:
    auth = _auth()
    try:
        return auth.validate_token(auth.cache_handler.get_cached_token())
    except SpotifyOauthError as e:
        logging.error(f"Saved Spotify login no longer works: {e}")
        return None


def is_connected() -> bool:
    return cached_token() is not None


#where to send the owner to log in, state comes back to the callback untouched
def get_login_url(state: str) -> str:
    return _auth().get_authorize_url(state=state)


#trade the code from the callback for a token, saved in .spotify_cache
def finish_login(code: str) -> None:
    _auth().get_access_token(code, as_dict=False, check_cache=False)


#caches client so it's only created once
def get_client() -> spotipy.Spotify:
    if _client is None:
        create_client(verify_connection=False)
    #without a saved login spotipy would wait for someone to log in at the terminal
    if not is_connected():
        raise SpotifyNotConnectedError("Log in to Spotify first")
    return _client


#returns fresh access token
def get_frontend_token() -> str:
    token_info = cached_token()
    if token_info is None:
        raise SpotifyNotConnectedError("Log in to Spotify first")
    return token_info["access_token"]