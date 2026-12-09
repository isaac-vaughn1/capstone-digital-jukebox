from abc import abstractmethod
from capstone_digital_jukebox.models.Patron import Patron
from capstone_digital_jukebox.repositories.DatabaseInterface import Repository, InMemoryRepository


def _patron_key(patron: Patron) -> int:
    assert patron.patron_id is not None
    return patron.patron_id


class PatronRepository(Repository[Patron, int]):
    """save() joins: a browser that already joined this session gets its old patron back"""

    @abstractmethod
    def find_by_token(self, session_id: int, client_token: str) -> Patron | None:
        pass

    @abstractmethod
    def list_connected(self, session_id: int) -> list[Patron]:
        pass

    @abstractmethod
    def disconnect(self, patron_id: int) -> None:
        pass


class InMemoryPatronRepository(PatronRepository, InMemoryRepository[Patron, int]):
    def __init__(self):
        super().__init__(id_of=_patron_key)
        self._next_id = 0

    def save(self, patron: Patron) -> None:
        if patron.patron_id is None:
            existing = self.find_by_token(patron.session_id, patron.client_token)
            if existing:  # same browser joining again
                patron.patron_id = existing.patron_id
                patron.user_id = patron.user_id or existing.user_id
            else:
                self._next_id += 1
                patron.patron_id = self._next_id
        patron.status = "logged_in" if patron.user_id else "guest"
        super().save(patron)

    def find_by_token(self, session_id: int, client_token: str) -> Patron | None:
        matching = self._where(lambda p: p.session_id == session_id and p.client_token == client_token)
        return matching[0] if matching else None

    def list_connected(self, session_id: int) -> list[Patron]:
        return self._where(lambda p: p.session_id == session_id and p.status != "disconnected")

    def disconnect(self, patron_id: int) -> None:
        patron = self.get(patron_id)
        if patron:
            patron.status = "disconnected"
