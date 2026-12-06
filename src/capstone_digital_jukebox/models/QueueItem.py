from capstone_digital_jukebox.models.Song import Song
from enum import Enum
from uuid import uuid4
from datetime import datetime, timezone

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
    def __init__(self, song: Song, session_id: str, status: QueueItemStatus = QueueItemStatus.REQUESTED):
        self.item_id = str(uuid4())
        self.song = song
        self.session_id = session_id
        self.status = status
        self.timestamp = datetime.now(timezone.utc)  # Store the timestamp in UTC
