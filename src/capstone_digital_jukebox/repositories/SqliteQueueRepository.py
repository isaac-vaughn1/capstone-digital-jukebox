"""Queue items stored in the SQLite db"""

from datetime import datetime, timezone
from capstone_digital_jukebox.models.QueueItem import QueueItem, QueueItemStatus
from capstone_digital_jukebox.models.Session import SessionNotFoundError, SessionAlreadyEndedError
from capstone_digital_jukebox.models.Song import Song
from capstone_digital_jukebox.queries import queue, sessions, songs
from capstone_digital_jukebox.queries._transaction import transaction
from capstone_digital_jukebox.repositories.QueueRepository import QueueRepository


def _utc(text: str) -> datetime:
    """
    Turn a db datetime (UTC text) into a datetime object

    Args:
        text: The value from a datetime column
    """

    return datetime.fromisoformat(text).replace(tzinfo=timezone.utc)


def _to_song(song: dict) -> Song:
    """
    Turn a songs.get_song result into a Song object

    Args:
        song: The dict from songs.get_song
    """

    return Song(song_id=song["song_id"], title=song["title"], artist=song["artist"],
                duration_seconds=song["duration_seconds"], is_explicit=bool(song["is_explicit"]),
                genres=song["genres"], album=song["album"], album_art_url=song["album_art_url"],
                primary_artist_id=song["primary_artist_id"])


class SqliteQueueRepository(QueueRepository):
    def __init__(self, db):
        self.db = db

    def _to_item(self, row) -> QueueItem:
        return QueueItem(song=_to_song(songs.get_song(self.db, row["song_id"])), session_id=row["session_id"],
                         status=QueueItemStatus(row["status"]), item_id=row["queue_item_id"],
                         patron_id=row["patron_id"], added_at=_utc(row["added_at"]), position=row["position"],
                         requested_by=row["requested_by"])

    def get(self, item_id):
        row = queue.get_queue_item(self.db, item_id)

        return self._to_item(row) if row else None

    def list_by_session(self, session_id):
        queue_id = sessions.get_queue_id(self.db, session_id)

        if queue_id is None:
            return []

        return [self._to_item(row) for row in queue.list_session_items(self.db, queue_id)]

    def save(self, item):
        # Already saved, so the service changed its status
        if item.item_id is not None:
            if item.status == QueueItemStatus.REMOVED:
                queue.remove_item(self.db, item.item_id)  # also refunds a paid request and renumbers
            else:
                queue.set_item_status(self.db, item.item_id, item.status.value)

            return

        queue_id = sessions.get_queue_id(self.db, item.session_id)

        if queue_id is None:
            raise SessionNotFoundError(f"No session {item.session_id}")

        # Cache the song and add it together, so a failed add doesn't leave half the work done
        try:
            with transaction(self.db):
                songs.upsert_song(self.db, vars(item.song), item.song.genres)
                item.item_id = queue.add_queue_item(self.db, queue_id, item.song.song_id, item.patron_id)
        except ValueError as error:
            raise SessionAlreadyEndedError(str(error)) from error

        # Copy back what the db stored
        row = queue.get_queue_item(self.db, item.item_id)
        item.status = QueueItemStatus(row["status"])
        item.added_at = _utc(row["added_at"])
        item.position = row["position"]
        item.requested_by = row["requested_by"]

    def move(self, item_id, new_position):
        queue.reorder_item(self.db, item_id, new_position)

    def delete(self, item_id):
        raise NotImplementedError("removing songs isn't hooked up yet")
