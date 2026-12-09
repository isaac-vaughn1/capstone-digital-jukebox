from abc import abstractmethod
from capstone_digital_jukebox.models.Ban import Ban
from capstone_digital_jukebox.repositories.DatabaseInterface import Repository


class BanRepository(Repository[Ban, int]):
    @abstractmethod
    def is_banned(self, venue_id: int, user_id: int | None, client_token: str | None) -> bool:
        pass

    @abstractmethod
    def list_active(self, venue_id: int) -> list[Ban]:
        pass

    @abstractmethod
    def lift(self, ban_id: int) -> None:
        pass
