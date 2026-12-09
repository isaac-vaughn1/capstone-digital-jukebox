from capstone_digital_jukebox.repositories.DeviceRepository import DeviceRepository


class DeviceService:
    def __init__(self, device_repo: DeviceRepository):
        self.device_repo = device_repo

    def register(self, venue_id: int, spotify_device_id: str) -> None:
        """The player page loaded. Its device ID can change every time, so save it again"""
        self.device_repo.set_device(venue_id, spotify_device_id)

    def go_offline(self, venue_id: int) -> None:
        self.device_repo.set_offline(venue_id)

    def is_online(self, venue_id: int) -> bool:
        return self.device_repo.get_device_id(venue_id) is not None
