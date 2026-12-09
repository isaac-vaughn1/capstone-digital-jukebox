from abc import ABC, abstractmethod


class PlayerUnavailableError(Exception):
    """The venue's player can't take commands: the tab is closed, Spotify isn't connected, or the account isn't Premium"""
    pass


class PlayerInterface(ABC):
    """Sends play / pause commands to the venue's player"""

    @abstractmethod
    def play(self, song_id: str, device_id: str) -> None:
        pass

    @abstractmethod
    def play_songs(self, song_ids: list[str], device_id: str) -> None:
        pass

    @abstractmethod
    def play_playlist(self, spotify_playlist_id: str, device_id: str) -> None:
        pass

    @abstractmethod
    def next_track(self, device_id: str) -> None:
        pass

    @abstractmethod
    def pause(self, device_id: str) -> None:
        pass

    @abstractmethod
    def resume(self, device_id: str) -> None:
        pass
