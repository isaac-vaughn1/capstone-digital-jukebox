"""Open and create the database"""

import sqlite3
from pathlib import Path
from werkzeug.security import generate_password_hash

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "jukebox.db"
SCHEMA_PATH = ROOT / "database" / "schema.sql"
SEED_PATH = ROOT / "database" / "seed.sql"


def connect(path=DB_PATH):
    """
    Open a connection with the settings every query function expects

    Args:
        path: Where the db file lives
    """

    db = sqlite3.connect(path, isolation_level=None, check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.execute("pragma foreign_keys = on")
    db.execute("pragma busy_timeout = 5000")

    return db


def create_tables(db) -> None:
    """
    Run schema.sql to build all the db stuff

    Args:
        db (sqlite connection): The open db connection
    """

    db.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))


def init_db(path=DB_PATH) -> None:
    """
    Create the db file with the tables and demo logins

    Args:
        path: Where the db file lives
    """

    if Path(path).exists():
        return

    db = connect(path)
    create_tables(db)
    seed = SEED_PATH.read_text(encoding="utf-8").replace("__HASH__", generate_password_hash("password"))
    db.executescript(seed)
    db.close()


def get_db():
    """
    One connection that gets closed when the request ends
    """

    db = connect()

    try:
        yield db
    finally:
        db.close()


if __name__ == "__main__":
    init_db()
    print(f"database ready at {DB_PATH}")
