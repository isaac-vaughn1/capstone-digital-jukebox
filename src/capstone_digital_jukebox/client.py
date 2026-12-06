import os
import logging
from dotenv import load_dotenv
import spotipy
from spotipy.oauth2 import SpotifyOAuth, SpotifyOauthError
from spotipy.exceptions import SpotifyException

load_dotenv()  # Loads variables from .env

REQUIRED_ENV_VARS = [
    "SPOTIPY_CLIENT_ID",
    "SPOTIPY_CLIENT_SECRET",
    "SPOTIPY_REDIRECT_URI",
]

SCOPES = (
    "streaming user-read-email user-read-private "
    "user-modify-playback-state user-read-playback-state playlist-read-private"
)


def create_client() -> spotipy.Spotify:
    missing = [var for var in REQUIRED_ENV_VARS if not os.getenv(var)]
    if missing:
        raise EnvironmentError(
            f"Missing required Spotify environment variables: {', '.join(missing)}. "
            "Verify .env file."
        )

    try:
        auth_manager = SpotifyOAuth(
            scope=SCOPES,
            cache_path=".spotify_cache",
        )
        return spotipy.Spotify(auth_manager=auth_manager)

    except SpotifyOauthError as e:
        logging.error(f"Spotify OAuth configuration or login failed: {e}")
        raise
    except SpotifyException as e:
        logging.error(f"Spotify API error (HTTP {e.http_status}): {e.msg}")
        raise
    except OSError as e:
        logging.error(f"Failed to read/write .spotify_cache: {e}")
        raise