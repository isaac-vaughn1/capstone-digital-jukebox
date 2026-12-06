# spotify/__init__.py
from .client import create_client, get_frontend_token
from .song_catalog import search, get_artist_genres, get_venue_playlists, get_playlist_songs
from .playback import play, pause, seek