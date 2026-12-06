from capstone_digital_jukebox.models.QueueItem import QueueItem
from capstone_digital_jukebox.repositories.DatabaseInterface import Repository, InMemoryRepository
from abc import abstractmethod


class QueueRepository(Repository[QueueItem]):
    @abstractmethod
    def list_by_session(self, session_id: str) -> list[QueueItem]:
        pass

class InMemoryQueueRepository(QueueRepository, InMemoryRepository[QueueItem]):
    def __init__(self):
        super().__init__(id_of=lambda queue_item: queue_item.item_id)

    def list_by_session(self, session_id: str) -> list[QueueItem]:
        search = self._where(lambda queue_item: queue_item.session_id == session_id)
        sorted_search = sorted(search, key=lambda queue_item: queue_item.timestamp)
        return sorted_search