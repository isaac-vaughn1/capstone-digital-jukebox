from abc import ABC, abstractmethod
from capstone_digital_jukebox.models.Song import Song
from capstone_digital_jukebox.models.VenueSettings import VenueSettings


class SettingsRepository(ABC):
    @abstractmethod
    def get(self, venue_id: int) -> VenueSettings | None:
        pass

    @abstractmethod
    def update(self, venue_id: int, fields: dict, allowed_genres: list[str] | None) -> None:
        """Change only the fields given. allowed_genres=None leaves the genres alone"""
        pass

    @abstractmethod
    def request_facts(self, session_id: int, song: Song) -> dict | None:
        """Everything needed to accept or reject a request for this song (see queries/requests.py)"""
        pass
