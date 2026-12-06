"""Venue statistics screen"""

import sqlite3
Row = sqlite3.Row


def venue_earnings_cents(db, venue_id: int, start_day: str | None = None, end_day: str | None = None) -> int:
    """
    Total the venue earned in cents

    Args:
        db (sqlite connection): The open db connection
        venue_id: The venue to total
        start_day: First day to count ('YYYY-MM-DD'), or None for all time
        end_day: Last day to count ('YYYY-MM-DD'), or None for up to today
    """

    return db.execute(
        "select coalesce(sum(venue_share_cents), 0) from v_venue_earnings_daily "
        "where venue_id = ? and (? is null or day >= ?) and (? is null or day <= ?)",
        (venue_id, start_day, start_day, end_day, end_day)).fetchone()[0]


def earnings_by_day(db, venue_id: int, start_day: str | None = None, end_day: str | None = None) -> list[Row]:
    """
    The venue's earnings

    Args:
        db (sqlite connection): The open db connection
        venue_id: The venue to list for
        start_day: First day to show ('YYYY-MM-DD'), or None for all time
        end_day: Last day to show ('YYYY-MM-DD'), or None for up to today
    """

    return db.execute(
        "select * from v_venue_earnings_daily where venue_id = ? "
        "and (? is null or day >= ?) and (? is null or day <= ?) order by day",
        (venue_id, start_day, start_day, end_day, end_day)).fetchall()


def top_songs(db, venue_id: int, limit: int = 10) -> list[Row]:
    """
    The venue's most played songs

    Args:
        db (sqlite connection): The open db connection
        venue_id: The venue to look up
        limit: How many songs to return
    """

    return db.execute(
        "select s.*, p.plays, p.last_played_at from v_song_plays p join songs s on s.song_id = p.song_id "
        "where p.venue_id = ? order by p.plays desc, p.last_played_at desc limit ?", (venue_id, limit)).fetchall()


def session_summary(db, session_id: int) -> dict:
    """
    Counts for one event

    Args:
        db (sqlite connection): The open db connection
        session_id: The event to summarize
    """

    patrons = db.execute("select count(*) from patrons where session_id = ?", (session_id,)).fetchone()[0]

    by_status = dict(db.execute(
        "select qi.status, count(*) from queue_items qi join queues q on q.queue_id = qi.queue_id "
        "where q.session_id = ? group by qi.status", (session_id,)).fetchall())

    return {"patrons": patrons, "requests": sum(by_status.values()), "by_status": by_status}
