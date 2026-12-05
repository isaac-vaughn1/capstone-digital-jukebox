from abc import ABC, abstractmethod

class ProviderInterface(ABC):
    @abstractmethod
    def get_song():
        pass