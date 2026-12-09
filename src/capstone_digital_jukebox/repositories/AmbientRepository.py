from abc import ABC, abstractmethod


class AmbientRepository(ABC):
    """What the venue plays when nobody has requested anything"""

    @abstractmethod
    def get_playlist(self, venue_id: int) -> dict | None:
        """{"spotify_playlist_id": ..., "name": ...} or None when ambient music is generated"""
        pass

    @abstractmethod
    def set_playlist(self, venue_id: int, spotify_playlist_id: str | None, name: str | None) -> None:
        pass

    @abstractmethod
    def history(self, venue_id: int, cooldown_minutes: int, explicit_allowed: bool, limit: int) -> list[str]:
        """Song IDs that played at the venue before and are outside the repeat cooldown"""
        pass


class InMemoryAmbientRepository(AmbientRepository):
    def __init__(self):
        self.playlists: dict[int, dict] = {}
        self.played: dict[int, list[str]] = {}  # venue_id -> song IDs to hand back from history()

    def get_playlist(self, venue_id):
        return self.playlists.get(venue_id)

    def set_playlist(self, venue_id, spotify_playlist_id, name):
        if spotify_playlist_id:
            self.playlists[venue_id] = {"spotify_playlist_id": spotify_playlist_id, "name": name}
        else:
            self.playlists.pop(venue_id, None)

    def history(self, venue_id, cooldown_minutes, explicit_allowed, limit):
        return self.played.get(venue_id, [])[:limit]
