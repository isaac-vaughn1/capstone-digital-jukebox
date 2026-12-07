"""Checks for a song request; use request_facts() to grab all requests"""

import sqlite3
Row = sqlite3.Row

# statuses that count as in the queue
_WAITING = ("awaiting_payment", "queued", "playing")


def is_banned(db, venue_id: int, user_id: int | None, client_token: str | None) -> bool:
    """
    True if the account or browser is banned at this venue

    Args:
        db (sqlite connection): The open db connection
        venue_id: The venue to check
        user_id: The logged in account
        client_token: Random ID from browser cookies
    """

    if user_id is None and client_token is None:
        return False

    return db.execute(
        "select 1 from v_active_bans where venue_id = ? "
        "and ((? is not null and user_id = ?) or (? is not null and client_token = ?)) limit 1",
        (venue_id, user_id, user_id, client_token, client_token)).fetchone() is not None


def genre_allowed(db, venue_id: int, song_id: str) -> bool:
    """
    True if the song passes the venue genre filter

    Args:
        db (sqlite connection): The open db connection
        venue_id: The venue to check
        song_id: The requested song
    """

    row = db.execute("select genre_allowed from v_song_genre_allowed where venue_id = ? and song_id = ?",
                     (venue_id, song_id)).fetchone()

    return bool(row and row[0])


def count_waiting(db, queue_id: int) -> int:
    """
    Count the songs in the queue (for the queue limit)

    Args:
        db (sqlite connection): The open db connection
        queue_id: The session's queue
    """

    return db.execute(f"select count(*) from queue_items where queue_id = ? and status in {_WAITING}",
                      (queue_id,)).fetchone()[0]


def is_song_waiting(db, queue_id: int, song_id: str) -> bool:
    """
    True if the song is already in the queue

    Args:
        db (sqlite connection): The open db connection
        queue_id: The session's queue
        song_id: The requested song
    """

    return db.execute(f"select 1 from queue_items where queue_id = ? and song_id = ? and status in {_WAITING}",
                      (queue_id, song_id)).fetchone() is not None


def last_played_at(db, venue_id: int, song_id: str) -> str | None:
    """
    When the song last played at this venue

    Args:
        db (sqlite connection): The open db connection
        venue_id: The venue to check
        song_id: The song to look up
    """

    return db.execute(
        "select max(qi.played_at) from queue_items qi join queues q on q.queue_id = qi.queue_id "
        "join sessions s on s.session_id = q.session_id where s.venue_id = ? and qi.song_id = ?",
        (venue_id, song_id)).fetchone()[0]


def played_within(db, venue_id: int, song_id: str, minutes: int) -> bool:
    """
    True if the song played at this venue in the last few minutes

    Args:
        db (sqlite connection): The open db connection
        venue_id: The venue to check
        song_id: The song to look up
        minutes: How far back to look
    """

    last = last_played_at(db, venue_id, song_id)

    if last is None:
        return False

    return db.execute("select ? > datetime('now', ?)", (last, f"-{int(minutes)} minutes")).fetchone()[0] == 1


def request_facts(db, session_id: int, song_id: str, user_id: int | None,
                  client_token: str | None) -> dict | None:
    """
    Get everything needed to accept or reject a request in one dict

    Args:
        db (sqlite connection): The open db connection
        session_id: The session being requested in
        song_id: The requested song
        user_id: The logged in account, or None
        client_token: Random ID from browser cookies, or None
    """

    row = db.execute(
        "select s.venue_id, s.status as session_status, q.queue_id, vs.* "
        "from sessions s join queues q on q.session_id = s.session_id "
        "join venue_settings vs on vs.venue_id = s.venue_id where s.session_id = ?", (session_id,)).fetchone()

    if row is None:
        return None

    song = db.execute("select is_explicit from songs where song_id = ?", (song_id,)).fetchone()
    venue_id, queue_id = row["venue_id"], row["queue_id"]

    return {
        "session_open": row["session_status"] != "ended",
        "song_exists": song is not None,
        "is_explicit": bool(song and song["is_explicit"]),
        "explicit_allowed": bool(row["explicit_allowed"]),
        "genre_allowed": genre_allowed(db, venue_id, song_id),
        "banned": is_banned(db, venue_id, user_id, client_token),
        "waiting_count": count_waiting(db, queue_id),
        "queue_limit": row["queue_limit"],
        "already_waiting": is_song_waiting(db, queue_id, song_id),
        "last_played_at": last_played_at(db, venue_id, song_id),
        "repeat_cooldown_minutes": row["repeat_cooldown_minutes"],
        "in_repeat_window": played_within(db, venue_id, song_id, row["repeat_cooldown_minutes"]),
        "paid_mode": bool(row["paid_mode"]),
        "song_price_cents": row["song_price_cents"],
        "venue_id": venue_id,
        "queue_id": queue_id,
    }
