"""The venue's player (browser)"""

import sqlite3
from ._transaction import transaction
Row = sqlite3.Row


def set_spotify_device_id(db, venue_id: int, spotify_device_id: str) -> None:
    """
    Save the Spotify device ID the player page gets when it loads and mark the player online
    Call every time the page loads since the ID can change

    Args:
        db (sqlite connection): The open db connection
        venue_id: The venue the player belongs to
        spotify_device_id: The ID from the Web Playback SDK
    """

    with transaction(db):
        updated = db.execute("update devices set spotify_device_id = ?, status = 'paired' where venue_id = ?",
                             (spotify_device_id, venue_id)).rowcount

        # first time this venue's player has loaded
        if updated == 0:
            db.execute("insert into devices (venue_id, spotify_device_id, status) values (?, ?, 'paired')",
                       (venue_id, spotify_device_id))


def set_player_offline(db, venue_id: int) -> None:
    """
    Mark the venue's player as offline

    Args:
        db (sqlite connection): The open db connection
        venue_id: The venue the player belongs to
    """

    db.execute("update devices set status = 'disconnected' where venue_id = ?", (venue_id,))


def get_venue_player(db, venue_id: int) -> Row | None:
    """
    Grab the venue's player if it's online
    Use its spotify_device_id to start songs

    Args:
        db (sqlite connection): The open db connection
        venue_id: The venue to look up
    """

    return db.execute("select * from devices where venue_id = ? and status = 'paired' "
                      "order by device_id desc limit 1", (venue_id,)).fetchone()
