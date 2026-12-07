from capstone_digital_jukebox.models.QueueItem import QueueItem
from capstone_digital_jukebox.repositories.DatabaseInterface import Repository, InMemoryRepository
from abc import abstractmethod


def _item_key(queue_item: QueueItem) -> int:
    assert queue_item.item_id is not None
    return queue_item.item_id


class QueueRepository(Repository[QueueItem, int]):
    @abstractmethod
    def list_by_session(self, session_id: int) -> list[QueueItem]:
        pass

class InMemoryQueueRepository(QueueRepository, InMemoryRepository[QueueItem, int]):
    def __init__(self):
        super().__init__(id_of=_item_key)
        self._next_id = 0

    def save(self, queue_item: QueueItem) -> None:
        # Same as the db: a new item gets the next number as its ID
        if queue_item.item_id is None:
            self._next_id += 1
            queue_item.item_id = self._next_id

        super().save(queue_item)

    def list_by_session(self, session_id: int) -> list[QueueItem]:
        search = self._where(lambda queue_item: queue_item.session_id == session_id)
        sorted_search = sorted(search, key=lambda queue_item: queue_item.added_at)
        return sorted_search
