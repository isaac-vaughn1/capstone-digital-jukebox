from abc import ABC, abstractmethod

from capstone_digital_jukebox.models.Song import Song

class ProviderInterface(ABC):
    @abstractmethod
    def get_song(self, song_id: str) -> Song | None:
        pass

    @abstractmethod
    def search(self, query: str):
        pass


