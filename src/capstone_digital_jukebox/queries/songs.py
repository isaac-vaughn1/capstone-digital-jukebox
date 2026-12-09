"""Songs cached from Spotify and playlists"""

import sqlite3
from ._transaction import transaction
Row = sqlite3.Row


def upsert_song(db, song: dict, genres: list[str] | None = None) -> None:
    """
    Save a song from a Spotify search result or refresh it if it's already saved

    Args:
        db (sqlite connection): The open db connection
        song: Dict with song info
        genres: The main artist's genres
    """

    with transaction(db):
        db.execute(
            "insert into songs (song_id, title, artist, primary_artist_id, album, duration_seconds, "
            "is_explicit, album_art_url, cached_at) "
            "values (:song_id, :title, :artist, :primary_artist_id, :album, :duration_seconds, "
            ":is_explicit, :album_art_url, datetime('now')) "
            "on conflict (song_id) do update set "
            "title = excluded.title, artist = excluded.artist, "
            "primary_artist_id = excluded.primary_artist_id, album = excluded.album, "
            "duration_seconds = excluded.duration_seconds, is_explicit = excluded.is_explicit, "
            "album_art_url = excluded.album_art_url, cached_at = excluded.cached_at",
            {"primary_artist_id": None, "album": None, "album_art_url": None,
             **song, "is_explicit": int(bool(song.get("is_explicit", False)))})

        if genres is not None:
            db.execute("delete from song_genres where song_id = ?", (song["song_id"],))
            db.executemany("insert or ignore into song_genres (song_id, genre) values (?, ?)",
                           [(song["song_id"], g.strip().lower()) for g in genres if g and g.strip()])


def upsert_songs(db, songs: list[tuple[dict, list[str] | None]]) -> None:
    """
    Save a whole page of search results at once

    Args:
        db (sqlite connection): The open db connection
        songs: List of (song, genres) pairs
    """

    with transaction(db):
        for song, genres in songs:
            upsert_song(db, song, genres)


def get_song(db, song_id: str) -> dict | None:
    """
    Grab one song with genres as a list

    Args:
        db (sqlite connection): The open db connection
        song_id: Spotify track ID
    """

    row = db.execute("select * from songs where song_id = ?", (song_id,)).fetchone()

    if row is None:
        return None

    song = dict(row)
    song["genres"] = [r[0] for r in db.execute(
        "select genre from song_genres where song_id = ? order by genre", (song_id,))]

    return song


def get_songs(db, song_ids: list[str]) -> list[Row]:
    """
    Grab several songs in the order asked for 

    Args:
        db (sqlite connection): The open db connection
        song_ids: Spotify track IDs
    """

    if not song_ids:
        return []

    # one ? per ID, so the IDs still go in as parameters
    marks = ", ".join("?" for _ in song_ids)
    rows = {r["song_id"]: r for r in db.execute(f"select * from songs where song_id in ({marks})", song_ids)}

    return [rows[s] for s in song_ids if s in rows]


def search_cached_songs(db, text: str, limit: int = 20) -> list[Row]:
    """
    Search songs already in the database by title or artist

    Args:
        db (sqlite connection): The open db connection
        text: What the user typed
        limit: How many songs to return
    """

    like = f"%{text.strip()}%"

    return db.execute("select * from songs where title like ? or artist like ? order by title limit ?",
                      (like, like, limit)).fetchall()


def list_stale_songs(db, limit: int = 50) -> list[Row]:
    """
    Drop songs that haven't been updated in a week

    Args:
        db (sqlite connection): The open db connection
        limit: How many songs to return
    """

    return db.execute("select * from v_stale_songs order by cached_at limit ?", (limit,)).fetchall()


def save_playlist(db, name: str, song_ids: list[str], spotify_playlist_id: str | None = None) -> int:
    """
    Create a playlist, or replace its songs
    Songs must already be saved with upsert_song.
    Returns the playlist_id

    Args:
        db (sqlite connection): The open db connection
        name: Playlist name
        song_ids: Spotify track IDs in play order
        spotify_playlist_id: Spotify's playlist ID if imported
    """

    with transaction(db):
        existing = None

        if spotify_playlist_id:
            existing = db.execute("select playlist_id from playlists where spotify_playlist_id = ?",
                                  (spotify_playlist_id,)).fetchone()

        if existing:
            playlist_id = existing[0]
            db.execute("update playlists set name = ? where playlist_id = ?", (name, playlist_id))
            db.execute("delete from playlist_songs where playlist_id = ?", (playlist_id,))
        else:
            playlist_id = db.execute("insert into playlists (name, spotify_playlist_id) values (?, ?)",
                                     (name, spotify_playlist_id)).lastrowid

        # keep the order, drop repaets
        unique_ids = list(dict.fromkeys(song_ids))
        db.executemany("insert into playlist_songs (playlist_id, song_id, position) values (?, ?, ?)",
                       [(playlist_id, sid, pos) for pos, sid in enumerate(unique_ids, start=1)])

    return playlist_id


def list_playlists(db) -> list[Row]:
    """
    Every playlist with its song count

    Args:
        db (sqlite connection): The open db connection
    """

    return db.execute(
        "select p.*, count(ps.song_id) as song_count from playlists p "
        "left join playlist_songs ps on ps.playlist_id = p.playlist_id "
        "group by p.playlist_id order by p.name").fetchall()


def get_playlist_songs(db, playlist_id: int) -> list[Row]:
    """
    A playlist's songs in play order

    Args:
        db (sqlite connection): The open db connection
        playlist_id: The playlist to list
    """

    return db.execute(
        "select s.*, ps.position from playlist_songs ps join songs s on s.song_id = ps.song_id "
        "where ps.playlist_id = ? order by ps.position", (playlist_id,)).fetchall()


def get_ambient_songs(db, venue_id: int) -> list[Row]:
    """
    Songs of the venue's ambient playlist in order

    Args:
        db (sqlite connection): The open db connection
        venue_id: The venue playing ambient music
    """

    return db.execute(
        "select s.*, ps.position from venue_settings vs "
        "join playlist_songs ps on ps.playlist_id = vs.ambient_playlist_id "
        "join songs s on s.song_id = ps.song_id "
        "where vs.venue_id = ? order by ps.position", (venue_id,)).fetchall()


def delete_playlist(db, playlist_id: int) -> None:
    """
    Delete a playlist

    Args:
        db (sqlite connection): The open db connection
        playlist_id: The playlist to delete
    """

    db.execute("delete from playlists where playlist_id = ?", (playlist_id,))


def ambient_history(db, venue_id: int, cooldown_minutes: int, explicit_allowed: bool, limit: int = 50) -> list[str]:
    """
    Song IDs that played at this venue before, most played first, for generated ambient music.
    Skips songs inside the repeat cooldown, and explicit songs if the venue doesn't allow them

    Args:
        db (sqlite connection): The open db connection
        venue_id: The venue to look up
        cooldown_minutes: Leave out songs that played this recently
        explicit_allowed: False leaves out explicit songs
        limit: How many songs to return
    """

    return [r[0] for r in db.execute(
        "select p.song_id from v_song_plays p join songs s on s.song_id = p.song_id "
        "where p.venue_id = ? and p.last_played_at <= datetime('now', ?) and (? or s.is_explicit = 0) "
        "order by p.plays desc, p.last_played_at desc limit ?",
        (venue_id, f"-{int(cooldown_minutes)} minutes", int(explicit_allowed), limit))]
