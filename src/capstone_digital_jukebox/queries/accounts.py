"""Users and owner signup"""

import sqlite3
from ._transaction import transaction
Row = sqlite3.Row


def create_user(db, username: str, email: str, password_hash: str, role: str = "patron") -> int:
    """
    Create an account and return its user_id

    Args:
        db (sqlite connection): The open db connection
        username: Login name
        email: The user's email
        password_hash: Already hashed password
        role: 'patron', 'owner' or 'admin'
    """

    return db.execute("insert into users (username, email, password_hash, role) values (?, ?, ?, ?)",
                      (username, email, password_hash, role)).lastrowid


def create_owner_with_venue(db, username: str, email: str, password_hash: str,
                            venue_name: str) -> tuple[int, int]:
    """
    Owner sign-up: creates the account and its venue (pending verification) together and
    returns (user_id, venue_id). The venue's settings row is created automatically

    Args:
        db (sqlite connection): The open db connection
        username: Login name
        email: The owner's email
        password_hash: Already hashed password
        venue_name: Display name of the venue
    """

    with transaction(db):
        user_id = create_user(db, username, email, password_hash, role="owner")
        venue_id = db.execute("insert into venues (owner_id, name) values (?, ?)",
                              (user_id, venue_name)).lastrowid

    return user_id, venue_id


def get_user(db, user_id: int) -> Row | None:
    """
    Grab an account, or None if it doesn't exist

    Args:
        db (sqlite connection): The open db connection
        user_id: The account to look up
    """

    return db.execute("select * from users where user_id = ?", (user_id,)).fetchone()


def get_user_by_username(db, username: str) -> Row | None:
    """
    Grab an account by username, for login (not case-sensitive)

    Args:
        db (sqlite connection): The open db connection
        username: The login name typed in
    """

    return db.execute("select * from users where username = ?", (username,)).fetchone()


def get_user_by_email(db, email: str) -> Row | None:
    """
    Grab an account by email (not case-sensitive)

    Args:
        db (sqlite connection): The open db connection
        email: The email to look up
    """

    return db.execute("select * from users where email = ?", (email,)).fetchone()


def update_password_hash(db, user_id: int, password_hash: str) -> None:
    """
    Store a new password

    Args:
        db (sqlite connection): The open db connection
        user_id: The account to update
        password_hash: The new password, already hashed
    """

    db.execute("update users set password_hash = ? where user_id = ?", (password_hash, user_id))


def delete_user(db, user_id: int) -> None:
    """
    Delete an account

    Args:
        db (sqlite connection): The open db connection
        user_id: The account to delete
    """

    db.execute("delete from users where user_id = ?", (user_id,))
