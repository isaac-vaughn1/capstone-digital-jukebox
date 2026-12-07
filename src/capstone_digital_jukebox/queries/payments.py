"""Flow: add_paid_request -> do the charge -> record_payment_result"""

import sqlite3
from ._transaction import transaction
from .queue import _next_position, _session_is_open, start_if_idle
Row = sqlite3.Row


def add_paid_request(db, queue_id: int, song_id: str, patron_id: int | None, amount_cents: int) -> tuple[int, int]:
    """
    Hold a paid request while the patron pays
    Returns (queue_item_id, payment_id)

    Args:
        db (sqlite connection): The open db connection
        queue_id: The session's queue
        song_id: The requested song
        patron_id: Who requested it
        amount_cents: The price in cents
    """

    with transaction(db):
        if not _session_is_open(db, queue_id):
            raise ValueError("the session has ended")

        item_id = db.execute(
            "insert into queue_items (queue_id, song_id, patron_id, status) values (?, ?, ?, 'awaiting_payment')",
            (queue_id, song_id, patron_id)).lastrowid

        payment_id = db.execute("insert into payments (queue_item_id, amount_cents) values (?, ?)",
                                (item_id, amount_cents)).lastrowid

    return item_id, payment_id


def record_payment_result(db, payment_id: int, approved: bool, venue_share_cents: int | None = None,
                          failed: bool = False) -> None:
    """
    Save the result of a payment

    Args:
        db (sqlite connection): The open db connection
        payment_id: The payment
        approved: True if the payment went through
        venue_share_cents: The venue's cut
        failed: True if the payment errored
    """

    with transaction(db):
        pay = db.execute("select p.*, qi.queue_id from payments p join queue_items qi "
                         "on qi.queue_item_id = p.queue_item_id where p.payment_id = ?", (payment_id,)).fetchone()

        if pay is None or pay["status"] != "pending":
            return

        if approved:
            share = pay["amount_cents"] if venue_share_cents is None else venue_share_cents

            db.execute("update payments set status = 'completed', venue_share_cents = ? where payment_id = ?",
                       (share, payment_id))

            db.execute("update queue_items set status = 'queued', position = ? where queue_item_id = ?",
                       (_next_position(db, pay["queue_id"]), pay["queue_item_id"]))

            start_if_idle(db, pay["queue_id"])
        else:
            db.execute("update payments set status = ? where payment_id = ?",
                       ("failed" if failed else "declined", payment_id))

            db.execute("update queue_items set status = 'rejected' where queue_item_id = ?", (pay["queue_item_id"],))


def get_payment_for_item(db, queue_item_id: int) -> Row | None:
    """
    Grab the payment for a request

    Args:
        db (sqlite connection): The open db connection
        queue_item_id: The request to look up
    """

    return db.execute("select * from payments where queue_item_id = ?", (queue_item_id,)).fetchone()


def list_payments_under_review(db, venue_id: int) -> list[Row]:
    """
    List paid songs that were skipped and need a review decision

    Args:
        db (sqlite connection): The open db connection
        venue_id: The owner's venue
    """

    return db.execute(
        "select p.*, s.title, s.artist from payments p "
        "join queue_items qi on qi.queue_item_id = p.queue_item_id join songs s on s.song_id = qi.song_id "
        "join queues q on q.queue_id = qi.queue_id join sessions ses on ses.session_id = q.session_id "
        "where ses.venue_id = ? and p.status = 'under_review' order by p.created_at", (venue_id,)).fetchall()


def decide_review(db, payment_id: int, refund: bool) -> None:
    """
    Refund or keep a skipped paid song

    Args:
        db (sqlite connection): The open db connection
        payment_id: The payment under review
        refund: True to refund, False to keep it
    """

    db.execute("update payments set status = ? where payment_id = ? and status = 'under_review'",
               ("refunded" if refund else "settled", payment_id))
