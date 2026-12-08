from capstone_digital_jukebox.models.Song import Song
from enum import Enum
from datetime import datetime, timezone

class QueueEmptyError(Exception):
    pass
class PlayerBusyError(Exception):
    pass
class NothingPlayingError(Exception):
    pass
class QueueItemNotFoundError(Exception):
    pass
class ItemNotWaitingError(Exception):
    pass


class QueueItemStatus(Enum):
    REQUESTED = "requested"
    QUEUED = "queued"
    REJECTED = "rejected"
    AWAITING_PAYMENT = "awaiting_payment"
    PLAYING = "playing"
    PLAYED = "played"
    SKIPPED = "skipped"
    REMOVED = "removed"



class QueueItem:
    def __init__(self, song: Song, session_id: int, status: QueueItemStatus = QueueItemStatus.REQUESTED,
                 item_id: int | None = None, patron_id: int | None = None, added_at: datetime | None = None,
                 position: int | None = None, requested_by: str | None = None):
        self.item_id = item_id
        self.song = song
        self.session_id = session_id
        self.status = status
        self.patron_id = patron_id  # who requested it, None if the venue added it
        self.added_at = added_at or datetime.now(timezone.utc)  # Store the timestamp in UTC
        self.position = position
        self.requested_by = requested_by
