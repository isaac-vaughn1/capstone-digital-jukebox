class SongNotFoundError(Exception):
    pass

class Song:
    def __init__(self, song_id: str, title: str, artist: str, duration_seconds: int, is_explicit: bool = False,
                 genres: list[str] | None = None, album: str | None = None, album_art_url: str | None = None,
                 primary_artist_id: str | None = None):
        self.song_id = song_id
        self.title = title
        self.artist = artist
        self.duration_seconds = duration_seconds
        self.is_explicit = is_explicit
        self.genres = genres or []
        self.album = album
        self.album_art_url = album_art_url
        self.primary_artist_id = primary_artist_id
