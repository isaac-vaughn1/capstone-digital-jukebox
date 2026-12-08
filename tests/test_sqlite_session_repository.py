import pytest
from capstone_digital_jukebox.models.Session import Session
from capstone_digital_jukebox.queries import accounts
from capstone_digital_jukebox.repositories.SqliteSessionRepository import SqliteSessionRepository
from capstone_digital_jukebox.services.SessionService import VenueNotReadyError


def test_save_gives_new_session_an_id(db, venue_id):
    repo = SqliteSessionRepository(db)
    session = Session(venue_id, active=True)
    repo.save(session)

    assert session.session_id is not None
    assert session.qr_code is not None
    assert repo.find_active_by_venue(venue_id).session_id == session.session_id


def test_ended_session_not_active(db, venue_id):
    repo = SqliteSessionRepository(db)
    session = Session(venue_id, active=True)
    repo.save(session)
    session.end_session()
    repo.save(session)

    assert repo.find_active_by_venue(venue_id) is None
    assert repo.get(session.session_id).is_active is False


def test_unapproved_venue_raises(db):
    _, pending_id = accounts.create_owner_with_venue(db, "new", "new@test.com", "x", "New Bar")
    repo = SqliteSessionRepository(db)

    with pytest.raises(VenueNotReadyError):
        repo.save(Session(pending_id, active=True))

def test_find_by_code(db, venue_id):
    repo = SqliteSessionRepository(db)
    session = Session(venue_id, active=True)
    repo.save(session)

    found = repo.find_by_code(session.qr_code)

    assert found.session_id == session.session_id
    assert found.venue_name == "Test Bar"
    assert repo.find_by_code("ZZZZZZ") is None
