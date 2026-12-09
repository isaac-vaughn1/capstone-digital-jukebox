"""Venues, verification, and venue settings"""

import sqlite3
from ._transaction import transaction
from .songs import save_playlist
Row = sqlite3.Row


SETTINGS_FIELDS = ("paid_mode", "song_price_cents", "queue_limit", "explicit_allowed",
                   "repeat_cooldown_minutes", "allow_untagged_songs", "ambient_playlist_id")


def get_venue(db, venue_id: int) -> Row | None:
    """
    Grab a venue, or None if it doesn't exist

    Args:
        db (sqlite connection): The open db connection
        venue_id: The venue to look up
    """

    return db.execute("select * from venues where venue_id = ?", (venue_id,)).fetchone()


def get_venue_by_owner(db, owner_id: int) -> Row | None:
    """
    Grab the owner's venue

    Args:
        db (sqlite connection): The open db connection
        owner_id: The owner's user ID
    """

    return db.execute("select * from venues where owner_id = ? order by venue_id limit 1",
                      (owner_id,)).fetchone()


def list_venues_by_owner(db, owner_id: int) -> list[Row]:
    """
    List all venues an owner has by name

    Args:
        db (sqlite connection): The open db connection
        owner_id: The owner's user ID
    """

    return db.execute("select * from venues where owner_id = ? order by name", (owner_id,)).fetchall()


def list_pending_venues(db) -> list[Row]:
    """
    List venues waiting for verification

    Args:
        db (sqlite connection): The open db connection
    """

    return db.execute(
        "select v.*, u.username as owner_username, u.email as owner_email "
        "from venues v join users u on u.user_id = v.owner_id "
        "where v.status = 'pending_verification' order by v.created_at, v.venue_id").fetchall()


def set_venue_status(db, venue_id: int, status: str) -> None:
    """
    Approve or reject a pending venue. Don't use it for idle/hosting, start_session and end_session 
    in the queries/sessions.py already change those automatically

    Args:
        db (sqlite connection): The open db connection
        venue_id: The venue to update
        status: 'idle' to approve, 'rejected' to reject
    """

    db.execute("update venues set status = ? where venue_id = ?", (status, venue_id))


def rename_venue(db, venue_id: int, name: str) -> None:
    """
    Change the venue display name

    Args:
        db (sqlite connection): The open db connection
        venue_id: The venue to rename
        name: The new name
    """

    db.execute("update venues set name = ? where venue_id = ?", (name, venue_id))


def delete_venue(db, venue_id: int) -> None:
    """
    Remove a venue and everything that belongs to it

    Args:
        db (sqlite connection): The open db connection
        venue_id: The venue to delete
    """

    db.execute("delete from venues where venue_id = ?", (venue_id,))


def get_settings(db, venue_id: int) -> dict | None:
    """
    Grab the venue's settings as a dict, plus allowed_genres as a list (empty = all genres)

    Args:
        db (sqlite connection): The open db connection
        venue_id: The venue whose settings we want
    """

    row = db.execute("select * from venue_settings where venue_id = ?", (venue_id,)).fetchone()

    if row is None:
        return None

    settings = dict(row)
    settings["allowed_genres"] = [r[0] for r in db.execute(
        "select genre from venue_allowed_genres where venue_id = ? order by genre", (venue_id,))]

    return settings


def update_settings(db, venue_id: int, **fields) -> None:
    """
    Change some settings, e.g. update_settings(db, 1, queue_limit=30, explicit_allowed=True).
    Raises error if a field isn't in SETTINGS_FIELDS

    Args:
        db (sqlite connection): The open db connection
        venue_id: The venue to update
        **fields: Setting names and new values (booleans can be True/False)
    """

    unknown = set(fields) - set(SETTINGS_FIELDS)

    if unknown:
        raise ValueError(f"not a venue setting: {', '.join(sorted(unknown))}")
    if not fields:
        return

    columns = ", ".join(f"{name} = ?" for name in fields)
    values = [int(v) if isinstance(v, bool) else v for v in fields.values()]

    db.execute(f"update venue_settings set {columns} where venue_id = ?", (*values, venue_id))


def set_allowed_genres(db, venue_id: int, genres: list[str]) -> None:
    """
    Replace the venue allowed genres; empty list allows every genre

    Args:
        db (sqlite connection): The open db connection
        venue_id: The venue to update
        genres: Genre names (cleaned up before sending them through)
    """

    cleaned = sorted({g.strip().lower() for g in genres if g and g.strip()})

    with transaction(db):
        db.execute("delete from venue_allowed_genres where venue_id = ?", (venue_id,))
        db.executemany("insert into venue_allowed_genres (venue_id, genre) values (?, ?)",
                       [(venue_id, g) for g in cleaned])


def get_ambient_playlist(db, venue_id: int) -> Row | None:
    """
    The Spotify playlist the venue plays when nobody has requested anything (spotify_playlist_id, name)

    Args:
        db (sqlite connection): The open db connection
        venue_id: The venue to look up
    """

    return db.execute(
        "select p.spotify_playlist_id, p.name from venue_settings vs "
        "join playlists p on p.playlist_id = vs.ambient_playlist_id "
        "where vs.venue_id = ? and p.spotify_playlist_id is not null", (venue_id,)).fetchone()


def set_ambient_playlist(db, venue_id: int, spotify_playlist_id: str | None, name: str | None = None) -> None:
    """
    Pick the venue's ambient Spotify playlist, None goes back to generated ambient music.
    Only the playlist is saved, not its songs, since Spotify plays it directly

    Args:
        db (sqlite connection): The open db connection
        venue_id: The venue to update
        spotify_playlist_id: Spotify's playlist ID, or None
        name: The playlist's name
    """

    with transaction(db):
        playlist_id = save_playlist(db, name or spotify_playlist_id, [], spotify_playlist_id) \
            if spotify_playlist_id else None
        update_settings(db, venue_id, ambient_playlist_id=playlist_id)
