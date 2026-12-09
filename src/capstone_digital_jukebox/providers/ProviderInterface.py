from abc import ABC, abstractmethod

from capstone_digital_jukebox.models.Song import Song


class MusicUnavailableError(Exception):
    """The music catalog can't be reached right now (Spotify is down, rate limited, or not logged in)"""
    pass


class ProviderInterface(ABC):
    @abstractmethod
    def get_song(self, song_id: str) -> Song | None:
        pass

    @abstractmethod
    def search(self, query: str):
        pass

    def genre_exists(self, genre: str) -> bool:
        """True if the catalog has songs in this genre"""
        return False

    def tag_genres(self, song: Song, genres: list[str]) -> list[str]:
        """Which of these genres the song fits. Providers that already know a song's genres keep them"""
        return song.genres


