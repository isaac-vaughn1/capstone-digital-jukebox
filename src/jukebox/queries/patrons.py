"""People connected to a session, guests or logged in (FR-04, BR-03)."""

import sqlite3
from ._transaction import transaction
Row = sqlite3.Row


def find_or_create_patron(db, session_id: int, client_token: str, user_id: int | None = None) -> Row:
    """
    Call when someone opens the session QR code. This will help us identify a specific patron in a session

    Args:
        db (sqlite connection): The open db connection
        session_id: The session being joined
        client_token: Random ID from browser cookies (so we can identify anon users)
        user_id: Logged in account, or None for anon users
    """

    with transaction(db):
        db.execute("insert into patrons (session_id, client_token) values (?, ?) "
                   "on conflict (session_id, client_token) do nothing", (session_id, client_token))
        
        if user_id is not None:
            db.execute("update patrons set user_id = ?, status = 'logged_in' "
                       "where session_id = ? and client_token = ?", (user_id, session_id, client_token))
        else:
            db.execute("update patrons set status = case when user_id is null then 'guest' else 'logged_in' end "
                       "where session_id = ? and client_token = ? and status = 'disconnected'",
                       (session_id, client_token))
            
        return db.execute("select * from patrons where session_id = ? and client_token = ?",
                          (session_id, client_token)).fetchone()


def get_patron(db, patron_id: int) -> Row | None:
    """
    Grab a patron

    Args:
        db (sqlite connection): The open db connection
        patron_id: The patron to look up
    """
    
    return db.execute("select * from patrons where patron_id = ?", (patron_id,)).fetchone()


def get_patron_by_token(db, session_id: int, client_token: str) -> Row | None:
    """
    Grabs a specific anon user that's joined the session

    Args:
        db (sqlite connection): The open db connection
        session_id: The session to search
        client_token: Random Id from browser cookies
    """

    return db.execute("select * from patrons where session_id = ? and client_token = ?",
                      (session_id, client_token)).fetchone()


def set_patron_user(db, patron_id: int, user_id: int | None) -> None:
    """
    Log a connected patron in (user_id) or out (None)

    Args:
        db (sqlite connection): The open db connection
        patron_id: The patron to update
        user_id: The account to log in as, or None to log out 
    """

    db.execute("update patrons set user_id = ?, status = case when ? is null then 'guest' else 'logged_in' end "
               "where patron_id = ?", (user_id, user_id, patron_id))


def disconnect_patron(db, patron_id: int) -> None:
    """
    Mark a patron as gone

    Args:
        db (sqlite connection): The open db connection
        patron_id: The patron that left
    """

    db.execute("update patrons set status = 'disconnected' where patron_id = ?", (patron_id,))


def list_connected_patrons(db, session_id: int) -> list[Row]:
    """
    List out everyone connected to a specific session

    Args:
        db (sqlite connection): The open db connection
        session_id: The session we are listing for
    """

    return db.execute(
        "select p.*, u.username from patrons p left join users u on u.user_id = p.user_id "
        "where p.session_id = ? and p.status <> 'disconnected' order by p.connected_at", (session_id,)).fetchall()
