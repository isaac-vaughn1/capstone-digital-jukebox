"""The live queue: add, play, skip, reorder, remove"""

import sqlite3
from ._transaction import transaction
Row = sqlite3.Row


_ITEM_WITH_SONG = (
    "select qi.*, (select session_id from queues where queue_id = qi.queue_id) as session_id, "
    "s.title, s.artist, s.album, s.duration_seconds, s.album_art_url, s.is_explicit, "
    "coalesce(u.username, 'Guest #' || qi.patron_id) as requested_by "  # null when the venue added it
    "from queue_items qi join songs s on s.song_id = qi.song_id "
    "left join patrons p on p.patron_id = qi.patron_id "
    "left join users u on u.user_id = p.user_id ")


def _session_is_open(db, queue_id: int) -> bool:
    """
    True if the queue's session hasn't ended

    Args:
        db (sqlite connection): The open db connection
        queue_id: The queue to check
    """

    row = db.execute("select s.status from queues q join sessions s on s.session_id = q.session_id "
                     "where q.queue_id = ?", (queue_id,)).fetchone()

    return row is not None and row[0] != "ended"


def _renumber(db, queue_id: int) -> None:
    """
    Close gaps so waiting songs are numbered 1, 2, 3 ... in their current order

    Args:
        db (sqlite connection): The open db connection
        queue_id: The queue to renumber
    """

    ids = [r[0] for r in db.execute(
        "select queue_item_id from queue_items where queue_id = ? and status = 'queued' "
        "order by position, added_at, queue_item_id", (queue_id,))]

    db.executemany("update queue_items set position = ? where queue_item_id = ?",
                   [(pos, item_id) for pos, item_id in enumerate(ids, start=1)])


def _next_position(db, queue_id: int) -> int:
    """
    The position for a new song at the end of the queue

    Args:
        db (sqlite connection): The open db connection
        queue_id: The queue being added to
    """

    return db.execute("select coalesce(max(position), 0) + 1 from queue_items "
                      "where queue_id = ? and status = 'queued'", (queue_id,)).fetchone()[0]


def _set_session_status(db, queue_id: int) -> None:
    """
    Set the session to 'ambient' when nothing is playing, 'playing_request' when a requested song is

    Args:
        db (sqlite connection): The open db connection
        queue_id: The queue whose session to update
    """

    playing = db.execute("select 1 from queue_items where queue_id = ? and status = 'playing'",
                         (queue_id,)).fetchone()

    db.execute("update sessions set status = ? where status <> 'ended' and session_id = "
               "(select session_id from queues where queue_id = ?)",
               ("playing_request" if playing else "ambient", queue_id))


def add_queue_item(db, queue_id: int, song_id: str, patron_id: int | None) -> int:
    """
    Put an accepted request at the end of the queue and return its queue_item_id. 
    It waits in line until the queue service starts it

    Args:
        db (sqlite connection): The open db connection
        queue_id: The session's queue
        song_id: Spotify track ID of the song
        patron_id: Who requested it
    """

    with transaction(db):
        if not _session_is_open(db, queue_id):
            raise ValueError("the session has ended")

        item_id = db.execute(
            "insert into queue_items (queue_id, song_id, patron_id, status, position) values (?, ?, ?, 'queued', ?)",
            (queue_id, song_id, patron_id, _next_position(db, queue_id))).lastrowid

    return item_id


def record_rejected_request(db, queue_id: int, song_id: str, patron_id: int | None) -> int:
    """
    Keeps a rejected request for stats if we need it

    Args:
        db (sqlite connection): The open db connection
        queue_id: The session's queue
        song_id: Spotify track ID of the song
        patron_id: Who requested it
    """

    return db.execute("insert into queue_items (queue_id, song_id, patron_id, status) values (?, ?, ?, 'rejected')",
                      (queue_id, song_id, patron_id)).lastrowid


def live_queue(db, session_id: int) -> list[Row]:
    """
    The live queue, starting with the currently palying song

    Args:
        db (sqlite connection): The open db connection
        session_id: The session to show
    """

    return db.execute("select * from v_live_queue where session_id = ?", (session_id,)).fetchall()


def list_session_items(db, queue_id: int) -> list[Row]:
    """
    Every song ever added to this queue with its details

    Args:
        db (sqlite connection): The open db connection
        queue_id: The session's queue
    """

    return db.execute(_ITEM_WITH_SONG + "where qi.queue_id = ? order by qi.added_at, qi.queue_item_id",
                      (queue_id,)).fetchall()


def set_item_status(db, queue_item_id: int, status: str) -> None:
    """
    Mark a song as playing, played, or skipped; waiting songs are renumbered and the session
    status is kept in sync.

    Args:
        db (sqlite connection): The open db connection
        queue_item_id: The song to update
        status: 'playing', 'played' or 'skipped'
    """

    if status not in ("playing", "played", "skipped"):
        raise ValueError("status must be 'playing', 'played' or 'skipped'")

    with transaction(db):
        row = db.execute("select queue_id from queue_items where queue_item_id = ?", (queue_item_id,)).fetchone()

        if row is None:
            return

        if status == "playing":
            db.execute("update queue_items set status = 'playing', position = null, played_at = datetime('now') "
                       "where queue_item_id = ?", (queue_item_id,))
        else:
            db.execute("update queue_items set status = ? where queue_item_id = ?", (status, queue_item_id))
            db.execute("update payments set status = ? where queue_item_id = ? and status = 'completed'",
                       ("settled" if status == "played" else "under_review", queue_item_id))

        _renumber(db, row["queue_id"])
        _set_session_status(db, row["queue_id"])


def get_queue_item(db, queue_item_id: int) -> Row | None:
    """
    Grab one request with its song details

    Args:
        db (sqlite connection): The open db connection
        queue_item_id: The request to look up
    """

    return db.execute(_ITEM_WITH_SONG + "where qi.queue_item_id = ?", (queue_item_id,)).fetchone()


def now_playing(db, queue_id: int) -> Row | None:
    """
    The song playing in this queue with its details, or None if the ambient music is playing

    Args:
        db (sqlite connection): The open db connection
        queue_id: The session's queue
    """

    return db.execute(_ITEM_WITH_SONG + "where qi.queue_id = ? and qi.status = 'playing'", (queue_id,)).fetchone()


def list_patron_requests(db, patron_id: int) -> list[Row]:
    """
    A patron's own requests in this session

    Args:
        db (sqlite connection): The open db connection
        patron_id: The patron whose requests to list
    """

    return db.execute(_ITEM_WITH_SONG + "where qi.patron_id = ? order by qi.added_at desc, qi.queue_item_id desc",
                      (patron_id,)).fetchall()


def recently_played(db, session_id: int, limit: int = 10) -> list[Row]:
    """
    Songs that finished or were skipped in this session

    Args:
        db (sqlite connection): The open db connection
        session_id: The session to look in
        limit: How many songs to return
    """

    return db.execute(
        _ITEM_WITH_SONG + "join queues q on q.queue_id = qi.queue_id "
        "where q.session_id = ? and qi.status in ('played', 'skipped') "
        "order by qi.played_at desc, qi.queue_item_id desc limit ?", (session_id, limit)).fetchall()


def start_if_idle(db, queue_id: int) -> Row | None:
    """
    If nothing is playing, start the first waiting song. Returns what is playing now

    Args:
        db (sqlite connection): The open db connection
        queue_id: The session's queue
    """

    with transaction(db):
        if now_playing(db, queue_id) is None:
            nxt = db.execute("select queue_item_id from queue_items where queue_id = ? and status = 'queued' "
                             "order by position limit 1", (queue_id,)).fetchone()

            if nxt is not None:
                db.execute("update queue_items set status = 'playing', position = null, played_at = datetime('now') "
                           "where queue_item_id = ?", (nxt[0],))
                _renumber(db, queue_id)

            _set_session_status(db, queue_id)

        return now_playing(db, queue_id)


def advance_queue(db, queue_id: int, end_status: str = "played") -> Row | None:
    """
    Finish the current song and start the next one. Returns the new song, or None when the
    queue is empty

    Args:
        db (sqlite connection): The open db connection
        queue_id: The session's queue
        end_status: 'played' when the song ends, 'skipped' when skipped
    """

    if end_status not in ("played", "skipped"):
        raise ValueError("end_status must be 'played' or 'skipped'")

    with transaction(db):
        current = now_playing(db, queue_id)

        if current is not None:
            db.execute("update queue_items set status = ? where queue_item_id = ?",
                       (end_status, current["queue_item_id"]))
            db.execute("update payments set status = ? where queue_item_id = ? and status = 'completed'",
                       ("settled" if end_status == "played" else "under_review", current["queue_item_id"]))

        return start_if_idle(db, queue_id)


def reorder_item(db, queue_item_id: int, new_position: int) -> bool:
    """
    Move a waiting song to a new place in line. Returns False if it isn't waiting

    Args:
        db (sqlite connection): The open db connection
        queue_item_id: The song to move
        new_position: Where to put it (1 = next in line)
    """

    with transaction(db):
        item = db.execute("select queue_id, status from queue_items where queue_item_id = ?",
                          (queue_item_id,)).fetchone()

        if item is None or item["status"] != "queued":
            return False

        ids = [r[0] for r in db.execute(
            "select queue_item_id from queue_items where queue_id = ? and status = 'queued' order by position",
            (item["queue_id"],))]
        ids.remove(queue_item_id)
        ids.insert(max(0, min(new_position - 1, len(ids))), queue_item_id)

        db.executemany("update queue_items set position = ? where queue_item_id = ?",
                       [(pos, i) for pos, i in enumerate(ids, start=1)])

    return True


def remove_item(db, queue_item_id: int) -> bool:
    """
    Removed a waiting song, and a completed payment is refunded. Returns
    False if the song isn't waiting

    Args:
        db (sqlite connection): The open db connection
        queue_item_id: The song to remove
    """

    with transaction(db):
        item = db.execute("select queue_id, status from queue_items where queue_item_id = ?",
                          (queue_item_id,)).fetchone()

        if item is None or item["status"] != "queued":
            return False

        db.execute("update queue_items set status = 'removed', position = null where queue_item_id = ?",
                   (queue_item_id,))
        db.execute("update payments set status = 'refunded' where queue_item_id = ? and status = 'completed'",
                   (queue_item_id,))

        _renumber(db, item["queue_id"])

    return True
