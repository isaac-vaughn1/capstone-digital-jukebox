"""Transaction helper"""

from contextlib import contextmanager


@contextmanager
def transaction(db):
    """
    Run everything inside the with block as one unit
    If already inside a transaction, it just joins that one

    Args:
        db (sqlite connection): The open db connection
    """

    if db.in_transaction:
        yield db

        return

    db.execute("begin immediate")

    try:
        yield db
    except BaseException:
        db.execute("rollback")
        raise

    db.execute("commit")
