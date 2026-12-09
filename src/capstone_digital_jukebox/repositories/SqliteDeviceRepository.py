"""The venue's player stored in the SQLite db"""

import sqlite3
from capstone_digital_jukebox.models.Venue import VenueNotFoundError
from capstone_digital_jukebox.queries import devices
from capstone_digital_jukebox.repositories.DeviceRepository import DeviceRepository


class SqliteDeviceRepository(DeviceRepository):
    def __init__(self, db):
        self.db = db

    def set_device(self, venue_id, spotify_device_id):
        try:
            devices.set_spotify_device_id(self.db, venue_id, spotify_device_id)
        except sqlite3.IntegrityError as error:
            raise VenueNotFoundError(f"No venue {venue_id}.") from error

    def set_offline(self, venue_id):
        devices.set_player_offline(self.db, venue_id)

    def get_device_id(self, venue_id):
        row = devices.get_venue_player(self.db, venue_id)

        return row["spotify_device_id"] if row else None
