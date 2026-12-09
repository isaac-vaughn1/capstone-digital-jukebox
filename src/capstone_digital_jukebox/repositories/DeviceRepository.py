from abc import ABC, abstractmethod


class DeviceRepository(ABC):
    """The venue's player: a browser tab running Spotify's Web Playback SDK"""

    @abstractmethod
    def set_device(self, venue_id: int, spotify_device_id: str) -> None:
        pass

    @abstractmethod
    def set_offline(self, venue_id: int) -> None:
        pass

    @abstractmethod
    def get_device_id(self, venue_id: int) -> str | None:
        """The online player's Spotify device ID, None if it's offline"""
        pass


class InMemoryDeviceRepository(DeviceRepository):
    def __init__(self):
        self._devices: dict[int, str] = {}

    def set_device(self, venue_id, spotify_device_id):
        self._devices[venue_id] = spotify_device_id

    def set_offline(self, venue_id):
        self._devices.pop(venue_id, None)

    def get_device_id(self, venue_id):
        return self._devices.get(venue_id)
