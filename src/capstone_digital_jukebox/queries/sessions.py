"""Live events: start, end, look up"""

import sqlite3
from ._transaction import transaction
Row = sqlite3.Row


_SESSION_WITH_VENUE = (
    "select s.*, q.queue_id, v.name as venue_name, v.owner_id "
    "from sessions s join queues q on q.session_id = s.session_id "
    "join venues v on v.venue_id = s.venue_id ")


def start_session(db, venue_id: int, qr_code: str) -> int:
    """
    Open an event and return its session_id.
    Its queue is created automatically and the venue is set to 'hosting'

    Args:
        db (sqlite connection): The open db connection
        venue_id: The venue starting the event
        qr_code: Random join token for the QR link
    """

    with transaction(db):
        venue = db.execute("select status from venues where venue_id = ?", (venue_id,)).fetchone()

        if venue is None or venue["status"] != "idle":
            raise ValueError("venue must be verified and not already hosting to start a session")

        session_id = db.execute("insert into sessions (venue_id, qr_code) values (?, ?)",
                                (venue_id, qr_code)).lastrowid
        
        db.execute("update venues set status = 'hosting' where venue_id = ?", (venue_id,))

    return session_id


def end_session(db, session_id: int) -> None:
    """
    waiting songs are removed, the playing song counts
    as played, unfinished requests are rejected, everyone is disconnected and the venue goes
    back to 'idle'

    Args:
        db (sqlite connection): The open db connection
        session_id: The session to end
    """

    with transaction(db):
        row = db.execute("select s.venue_id, s.status, q.queue_id from sessions s "
                         "join queues q on q.session_id = s.session_id where s.session_id = ?",
                         (session_id,)).fetchone()

        if row is None or row["status"] == "ended":
            return

        queue_id = row["queue_id"]

        # Remove the waiting songs and complete any payments
        db.execute("update payments set status = 'refunded' where status = 'completed' and queue_item_id in "
                   "(select queue_item_id from queue_items where queue_id = ? and status = 'queued')", (queue_id,))
        
        db.execute("update queue_items set status = 'removed', position = null "
                   "where queue_id = ? and status = 'queued'", (queue_id,))


        # Reject requests and cancel pending payments
        db.execute("update payments set status = 'failed' where status = 'pending' and queue_item_id in "
                   "(select queue_item_id from queue_items where queue_id = ? "
                   "and status in ('requested', 'awaiting_payment'))", (queue_id,))
        
        db.execute("update queue_items set status = 'rejected' "
                   "where queue_id = ? and status in ('requested', 'awaiting_payment')", (queue_id,))


        # Finish the current song
        db.execute("update payments set status = 'settled' where status = 'completed' and queue_item_id in "
                   "(select queue_item_id from queue_items where queue_id = ? and status = 'playing')", (queue_id,))
        
        db.execute("update queue_items set status = 'played' where queue_id = ? and status = 'playing'", (queue_id,))


        # Kick everyone and close the session
        db.execute("update patrons set status = 'disconnected' where session_id = ? and status <> 'disconnected'",
                   (session_id,))
        
        db.execute("update sessions set status = 'ended', ended_at = datetime('now') where session_id = ?",
                   (session_id,))
        
        db.execute("update venues set status = 'idle' where venue_id = ? and status = 'hosting'", (row["venue_id"],))


def get_session(db, session_id: int) -> Row | None:
    """
    Grab a session

    Args:
        db (sqlite connection): The open db connection
        session_id: The session to look up
    """

    return db.execute(_SESSION_WITH_VENUE + "where s.session_id = ?", (session_id,)).fetchone()


def get_active_session(db, venue_id: int) -> Row | None:
    """
    Grab the venue's open session

    Args:
        db (sqlite connection): The open db connection
        venue_id: The venue to check
    """

    return db.execute(_SESSION_WITH_VENUE + "where s.venue_id = ? and s.status <> 'ended'",
                      (venue_id,)).fetchone()


def get_session_by_qr(db, qr_code: str) -> Row | None:
    """
    Grab the session a QR link points to. Make sure the status of the session != 'ended' before
    letting someone join

    Args:
        db (sqlite connection): The open db connection
        qr_code: The join token from the QR link
    """

    return db.execute(_SESSION_WITH_VENUE + "where s.qr_code = ?", (qr_code,)).fetchone()


def get_queue_id(db, session_id: int) -> int | None:
    """
    The queue that belongs to a session

    Args:
        db (sqlite connection): The open db connection
        session_id: The session whose queue we want
    """

    row = db.execute("select queue_id from queues where session_id = ?", (session_id,)).fetchone()

    return row[0] if row else None


def list_sessions(db, venue_id: int, limit: int = 20) -> list[Row]:
    """
    List a venue's past and current sessions

    Args:
        db (sqlite connection): The open db connection
        venue_id: The venue to list for
        limit: How many sessions to return
    """

    return db.execute("select * from sessions where venue_id = ? order by started_at desc, session_id desc limit ?",
                      (venue_id, limit)).fetchall()


def owns_session(db, user_id: int, session_id: int) -> bool:
    """
    True if this user owns the venue running the session

    Args:
        db (sqlite connection): The open db connection
        user_id: The logged in user
        session_id: The session they're trying to manage
    """

    return db.execute("select 1 from sessions s join venues v on v.venue_id = s.venue_id "
                      "where s.session_id = ? and v.owner_id = ?", (session_id, user_id)).fetchone() is not None
