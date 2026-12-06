"""Registered patron dashboard"""

import sqlite3
Row = sqlite3.Row


def add_favorite(db, user_id: int, song_id: str) -> None:
    """
    Save a song to a patron's favorites

    Args:
        db (sqlite connection): The open db connection
        user_id: The patron's account
        song_id: The song to save
    """

    db.execute("insert or ignore into favorites (user_id, song_id) values (?, ?)", (user_id, song_id))


def remove_favorite(db, user_id: int, song_id: str) -> None:
    """
    Remove a song from a patron's favorites

    Args:
        db (sqlite connection): The open db connection
        user_id: The patron's account
        song_id: The song to remove
    """

    db.execute("delete from favorites where user_id = ? and song_id = ?", (user_id, song_id))


def list_favorites(db, user_id: int) -> list[Row]:
    """
    List a patron's favorite songs

    Args:
        db (sqlite connection): The open db connection
        user_id: The patron's account
    """

    return db.execute(
        "select s.*, f.saved_at from favorites f join songs s on s.song_id = f.song_id "
        "where f.user_id = ? order by f.saved_at desc, s.title", (user_id,)).fetchall()


def is_favorite(db, user_id: int, song_id: str) -> bool:
    """
    True if the patron saved this song

    Args:
        db (sqlite connection): The open db connection
        user_id: The patron's account
        song_id: The song to check
    """

    return db.execute("select 1 from favorites where user_id = ? and song_id = ?",
                      (user_id, song_id)).fetchone() is not None


def save_venue(db, user_id: int, venue_id: int) -> None:
    """
    Save a venue for a patron

    Args:
        db (sqlite connection): The open db connection
        user_id: The patron's account
        venue_id: The venue to save
    """

    db.execute("insert or ignore into saved_venues (user_id, venue_id) values (?, ?)", (user_id, venue_id))


def unsave_venue(db, user_id: int, venue_id: int) -> None:
    """
    Remove a saved venue

    Args:
        db (sqlite connection): The open db connection
        user_id: The patron's account
        venue_id: The venue to remove
    """

    db.execute("delete from saved_venues where user_id = ? and venue_id = ?", (user_id, venue_id))


def list_saved_venues(db, user_id: int) -> list[Row]:
    """
    List a patron's saved venues; is_live is 1 if the venue is hosting right now

    Args:
        db (sqlite connection): The open db connection
        user_id: The patron's account
    """

    return db.execute(
        "select v.*, sv.saved_at, (v.status = 'hosting') as is_live from saved_venues sv "
        "join venues v on v.venue_id = sv.venue_id where sv.user_id = ? order by sv.saved_at desc, v.name",
        (user_id,)).fetchall()
