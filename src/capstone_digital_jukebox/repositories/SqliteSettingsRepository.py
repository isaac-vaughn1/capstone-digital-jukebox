"""Venue settings stored in the SQLite db"""

from capstone_digital_jukebox.models.VenueSettings import VenueSettings
from capstone_digital_jukebox.queries import requests, songs, venues
from capstone_digital_jukebox.queries._transaction import transaction
from capstone_digital_jukebox.repositories.SettingsRepository import SettingsRepository


def _to_settings(row: dict) -> VenueSettings:
    """
    Turn get_settings() into a VenueSettings object (the db stores booleans as 0/1)

    Args:
        row: The dict from venues.get_settings
    """

    return VenueSettings(venue_id=row["venue_id"], paid_mode=bool(row["paid_mode"]),
                         song_price_cents=row["song_price_cents"], queue_limit=row["queue_limit"],
                         explicit_allowed=bool(row["explicit_allowed"]),
                         repeat_cooldown_minutes=row["repeat_cooldown_minutes"],
                         allow_untagged_songs=bool(row["allow_untagged_songs"]),
                         ambient_playlist_id=row["ambient_playlist_id"], allowed_genres=row["allowed_genres"])


class SqliteSettingsRepository(SettingsRepository):
    def __init__(self, db):
        self.db = db

    def get(self, venue_id):
        row = venues.get_settings(self.db, venue_id)

        return _to_settings(row) if row else None

    def update(self, venue_id, fields, allowed_genres):
        with transaction(self.db):
            venues.update_settings(self.db, venue_id, **fields)
            if allowed_genres is not None:
                venues.set_allowed_genres(self.db, venue_id, allowed_genres)

    def request_facts(self, session_id, song):
        # the genre and explicit checks read the song from the db, so cache it first
        songs.upsert_song(self.db, vars(song), song.genres)

        # bans are already checked when the patron is looked up, so no user_id / client_token here
        return requests.request_facts(self.db, session_id, song.song_id, None, None)
