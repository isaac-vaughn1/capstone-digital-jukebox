"""The venue's connected Spotify account"""

import sqlite3
Row = sqlite3.Row


def save_spotify_tokens(db, venue_id: int, spotify_user_id: str, access_token_encrypted: str,
                        refresh_token_encrypted: str, token_expires_at: str, scopes: str) -> None:
    """
    Save the venue's Spotify tokens, or replace them after a refresh

    Args:
        db (sqlite connection): The open db connection
        venue_id: The venue connecting Spotify
        spotify_user_id: The Spotify account's user ID
        access_token_encrypted: The encrypted access token
        refresh_token_encrypted: The encrypted refresh token
        token_expires_at: When the access token expires
        scopes: The permissions granted; space separated
    """

    db.execute(
        "insert into venue_spotify_accounts (venue_id, spotify_user_id, access_token_encrypted, "
        "refresh_token_encrypted, token_expires_at, scopes) values (?, ?, ?, ?, ?, ?) "
        "on conflict (venue_id) do update set spotify_user_id = excluded.spotify_user_id, "
        "access_token_encrypted = excluded.access_token_encrypted, "
        "refresh_token_encrypted = excluded.refresh_token_encrypted, "
        "token_expires_at = excluded.token_expires_at, scopes = excluded.scopes",
        (venue_id, spotify_user_id, access_token_encrypted, refresh_token_encrypted,
         token_expires_at, scopes))


def get_spotify_tokens(db, venue_id: int) -> Row | None:
    """
    Grab the venue's Spotify tokens

    Args:
        db (sqlite connection): The open db connection
        venue_id: The venue to look up
    """

    return db.execute(
        "select *, (token_expires_at <= datetime('now', '+5 minutes')) as needs_refresh "
        "from venue_spotify_accounts where venue_id = ?", (venue_id,)).fetchone()


def delete_spotify_tokens(db, venue_id: int) -> None:
    """
    Disconnect Spotify from the venue

    Args:
        db (sqlite connection): The open db connection
        venue_id: The venue to disconnect
    """

    db.execute("delete from venue_spotify_accounts where venue_id = ?", (venue_id,))
