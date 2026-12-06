from capstone_digital_jukebox.models.QueueItem import QueueItem
from capstone_digital_jukebox.repositories.DatabaseInterface import Repository, InMemoryRepository
from abc import abstractmethod


class QueueRepository(Repository[QueueItem, str]):
    @abstractmethod
    def list_by_session(self, session_id: int) -> list[QueueItem]:
        pass

class InMemoryQueueRepository(QueueRepository, InMemoryRepository[QueueItem, str]):
    def __init__(self):
        super().__init__(id_of=lambda queue_item: queue_item.item_id)

    def list_by_session(self, session_id: int) -> list[QueueItem]:
        search = self._where(lambda queue_item: queue_item.session_id == session_id)
        sorted_search = sorted(search, key=lambda queue_item: queue_item.added_at)
        return sorted_search