import time
from requests.exceptions import RequestException
from spotipy.exceptions import SpotifyException
from spotipy.oauth2 import SpotifyOauthError
from capstone_digital_jukebox.providers.ProviderInterface import ProviderInterface, MusicUnavailableError
from capstone_digital_jukebox.models.Song import Song
from capstone_digital_jukebox.spotify import song_catalog
from capstone_digital_jukebox.spotify.client import SpotifyNotConnectedError

# typing "locked out" sends a search for each pause, so the same words come up a lot
SEARCH_CACHE_SECONDS = 60


def _to_song(found: dict) -> Song:
    return Song(song_id=found["song_id"], title=found["title"], artist=found["artist"],
                duration_seconds=found["duration_ms"] // 1000, is_explicit=found["explicit_flag"],
                album=found["album"], album_art_url=found["album_art_url"],
                primary_artist_id=found["primary_artist_id"])


def _ask(call, *args):
    """Call Spotify, turning anything that went wrong into MusicUnavailableError"""
    try:
        return call(*args)
    except SpotifyNotConnectedError as error:
        raise MusicUnavailableError("The venue hasn't connected Spotify yet") from error
    except (SpotifyException, SpotifyOauthError, RequestException) as error:
        raise MusicUnavailableError("Music search isn't available right now, try again in a minute") from error


class SpotifyProvider(ProviderInterface):
    def __init__(self):
        # songs patrons have seen, so requesting one doesn't call spotify again
        self.songs: dict[str, Song] = {}
        self.primary_artists: dict[str, str] = {}
        self.genre_checks: dict[tuple[str, str], bool] = {}
        self.searches: dict[str, tuple[float, list[Song]]] = {}  # query -> (when, results)
        self.genres_seen: dict[str, bool] = {}  # genre -> whether Spotify has songs in it

    def _remember(self, found: dict) -> Song:
        song = _to_song(found)
        self.songs[song.song_id] = song
        self.primary_artists[song.song_id] = found["primary_artist"] or song.artist
        return song

    def search(self, query: str) -> list[Song]:
        key = " ".join(query.lower().split())
        cached = self.searches.get(key)
        if cached and time.time() - cached[0] < SEARCH_CACHE_SECONDS:
            return cached[1]

        songs = []
        seen = set()
        for found in _ask(song_catalog.search, query):
            same_song = (found["title"].lower(), found["artist"].lower())
            if same_song in seen:  # same song on another album or a remaster
                continue
            seen.add(same_song)
            songs.append(self._remember(found))
        self.searches[key] = (time.time(), songs)
        return songs

    def get_song(self, song_id: str) -> Song | None:
        if song_id not in self.songs:
            found = _ask(song_catalog.get_track, song_id)
            if found is None:
                return None
            self._remember(found)
        return self.songs[song_id]

    def genre_exists(self, genre: str) -> bool:
        if genre not in self.genres_seen:
            query = f'genre:"{genre.replace(chr(34), "")}"'
            self.genres_seen[genre] = bool(_ask(song_catalog.search, query, 1))
        return self.genres_seen[genre]

    def tag_genres(self, song: Song, genres: list[str]) -> list[str]:
        artist = self.primary_artists.get(song.song_id, song.artist)
        for genre in genres:
            key = (song.song_id, genre)
            if key not in self.genre_checks:
                self.genre_checks[key] = _ask(song_catalog.has_genre, song.title, artist, genre)
        return [genre for genre in genres if self.genre_checks[(song.song_id, genre)]]
