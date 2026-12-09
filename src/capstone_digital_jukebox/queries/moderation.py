"""Blocking patrons"""

import sqlite3
Row = sqlite3.Row


def block_patron(db, venue_id: int, patron_id: int, reason: str = "Blocked by staff",
                 expires_at: str | None = None) -> int:
    """
    Ban a patron at this venue and return the ban_id

    Args:
        db (sqlite connection): The open db connection
        venue_id: The venue issuing the ban
        patron_id: The patron to ban
        reason: Why they were banned
        expires_at: When the ban ends
    """

    return db.execute(
        "insert into bans (venue_id, patron_id, user_id, client_token, reason, expires_at) "
        "select ?, patron_id, user_id, client_token, ?, ? from patrons where patron_id = ?",
        (venue_id, reason, expires_at, patron_id)).lastrowid


def block_patron_for_minutes(db, venue_id: int, patron_id: int, minutes: int,
                             reason: str = "Blocked by staff") -> int:
    """
    Ban a patron for a set number of minutes and return the ban_id

    Args:
        db (sqlite connection): The open db connection
        venue_id: The venue issuing the ban
        patron_id: The patron to ban
        minutes: How long the ban lasts
        reason: Why they were banned
    """

    expires = db.execute("select datetime('now', ?)", (f"+{int(minutes)} minutes",)).fetchone()[0]

    return block_patron(db, venue_id, patron_id, reason, expires)


def lift_ban(db, ban_id: int) -> None:
    """
    End a ban

    Args:
        db (sqlite connection): The open db connection
        ban_id: The ban to lift
    """

    db.execute("update bans set expires_at = datetime('now', '-1 second') where ban_id = ?", (ban_id,))


def list_active_bans(db, venue_id: int) -> list[Row]:
    """
    List a venue's current bans

    Args:
        db (sqlite connection): The open db connection
        venue_id: The venue to list for
    """

    return db.execute(
        "select b.*, u.username from v_active_bans b left join users u on u.user_id = b.user_id "
        "where b.venue_id = ? order by b.created_at desc, b.ban_id desc", (venue_id,)).fetchall()


def get_ban(db, ban_id: int) -> Row | None:
    """
    Grab one ban

    Args:
        db (sqlite connection): The open db connection
        ban_id: The ban to look up
    """

    return db.execute(
        "select b.*, u.username, (b.expires_at is null or b.expires_at > datetime('now')) as is_active "
        "from bans b left join users u on u.user_id = b.user_id where b.ban_id = ?", (ban_id,)).fetchone()
