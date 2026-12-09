"""The venue's ambient music stored in the SQLite db"""

from capstone_digital_jukebox.queries import songs, venues
from capstone_digital_jukebox.repositories.AmbientRepository import AmbientRepository


class SqliteAmbientRepository(AmbientRepository):
    def __init__(self, db):
        self.db = db

    def get_playlist(self, venue_id):
        row = venues.get_ambient_playlist(self.db, venue_id)

        return dict(row) if row else None

    def set_playlist(self, venue_id, spotify_playlist_id, name):
        venues.set_ambient_playlist(self.db, venue_id, spotify_playlist_id, name)

    def history(self, venue_id, cooldown_minutes, explicit_allowed, limit):
        return songs.ambient_history(self.db, venue_id, cooldown_minutes, explicit_allowed, limit)
