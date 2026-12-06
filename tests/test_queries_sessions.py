import pytest
from capstone_digital_jukebox.queries import accounts, sessions, venues


def test_start_session_makes_queue_and_hosts(db, venue_id):
    session_id = sessions.start_session(db, venue_id, "qr-1")

    assert sessions.get_queue_id(db, session_id) is not None
    assert venues.get_venue(db, venue_id)["status"] == "hosting"


def test_cannot_start_twice(db, venue_id):
    sessions.start_session(db, venue_id, "qr-1")

    with pytest.raises(ValueError):
        sessions.start_session(db, venue_id, "qr-2")


def test_cannot_start_unapproved_venue(db):
    _, pending_id = accounts.create_owner_with_venue(db, "new", "new@test.com", "x", "New Bar")

    with pytest.raises(ValueError):
        sessions.start_session(db, pending_id, "qr-1")


def test_end_session_resets_venue(db, venue_id):
    session_id = sessions.start_session(db, venue_id, "qr-1")
    sessions.end_session(db, session_id)

    assert sessions.get_session(db, session_id)["status"] == "ended"
    assert sessions.get_active_session(db, venue_id) is None
    assert venues.get_venue(db, venue_id)["status"] == "idle"
