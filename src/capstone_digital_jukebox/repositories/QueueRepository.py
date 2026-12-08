from capstone_digital_jukebox.models.QueueItem import QueueItem, QueueItemStatus
from capstone_digital_jukebox.repositories.DatabaseInterface import Repository, InMemoryRepository
from abc import abstractmethod


def _item_key(queue_item: QueueItem) -> int:
    assert queue_item.item_id is not None
    return queue_item.item_id


class QueueRepository(Repository[QueueItem, int]):
    @abstractmethod
    def list_by_session(self, session_id: int) -> list[QueueItem]:
        pass

    @abstractmethod
    def move(self, item_id: int, new_position: int) -> None:
        """Move a waiting item to a new place in line, shifting the others"""
        pass

class InMemoryQueueRepository(QueueRepository, InMemoryRepository[QueueItem, int]):
    def __init__(self):
        super().__init__(id_of=_item_key)
        self._next_id = 0

    def save(self, queue_item: QueueItem) -> None:
        # Same as the db
        if queue_item.item_id is None:
            self._next_id += 1
            queue_item.item_id = self._next_id

            if queue_item.status == QueueItemStatus.QUEUED and queue_item.position is None:
                waiting = self._where(lambda item: item.session_id == queue_item.session_id
                                      and item.status == QueueItemStatus.QUEUED)
                queue_item.position = max((item.position or 0 for item in waiting), default=0) + 1

        super().save(queue_item)

    def move(self, item_id: int, new_position: int) -> None:
        item = self.get(item_id)
        waiting = [i for i in self.list_by_session(item.session_id) if i.status == QueueItemStatus.QUEUED]
        waiting.sort(key=lambda i: i.position or 0)
        waiting.remove(item)
        waiting.insert(max(0, min(new_position - 1, len(waiting))), item)

        for position, waiting_item in enumerate(waiting, start=1):
            waiting_item.position = position

    def list_by_session(self, session_id: int) -> list[QueueItem]:
        search = self._where(lambda queue_item: queue_item.session_id == session_id)
        sorted_search = sorted(search, key=lambda queue_item: queue_item.added_at)
        return sorted_search
