from capstone_digital_jukebox.providers.ProviderInterface import ProviderInterface
from capstone_digital_jukebox.models.Song import Song
from capstone_digital_jukebox.spotify import song_catalog


def _to_song(found: dict) -> Song:
    return Song(song_id=found["song_id"], title=found["title"], artist=found["artist"],
                duration_seconds=found["duration_ms"] // 1000, is_explicit=found["explicit_flag"],
                album=found["album"], album_art_url=found["album_art_url"],
                primary_artist_id=found["primary_artist_id"])


class SpotifyProvider(ProviderInterface):
    def __init__(self):
        # songs patrons have seen, so requesting one doesn't call spotify again
        self.songs: dict[str, Song] = {}
        self.primary_artists: dict[str, str] = {}

    def _remember(self, found: dict) -> Song:
        song = _to_song(found)
        self.songs[song.song_id] = song
        self.primary_artists[song.song_id] = found["primary_artist"] or song.artist
        return song

    def search(self, query: str) -> list[Song]:
        songs = []
        seen = set()
        for found in song_catalog.search(query):
            key = (found["title"].lower(), found["artist"].lower())
            if key in seen:  # same song on another album or a remaster
                continue
            seen.add(key)
            songs.append(self._remember(found))
        return songs

    def get_song(self, song_id: str) -> Song | None:
        if song_id not in self.songs:
            found = song_catalog.get_track(song_id)
            if found is None:
                return None
            self._remember(found)
        return self.songs[song_id]
