import pytest
from capstone_digital_jukebox.models.Session import Session, SessionNotFoundError, SessionAlreadyEndedError
from capstone_digital_jukebox.repositories.PatronRepository import InMemoryPatronRepository
from capstone_digital_jukebox.repositories.SessionRepository import InMemorySessionRepository
from capstone_digital_jukebox.services.PatronService import PatronService


def _setup(active=True):
    session_repo = InMemorySessionRepository()
    session = Session(venue_id=1, active=active, qr_code="ABC234")
    session_repo.save(session)
    return PatronService(InMemoryPatronRepository(), session_repo), session

def test_join_makes_a_guest():
    service, session = _setup()
    joined_session, patron = service.join("abc234", None, None)
    assert joined_session.session_id == session.session_id
    assert patron.status == "guest"
    assert patron.client_token

def test_same_token_same_patron():
    service, _ = _setup()
    _, first = service.join("ABC234", None, None)
    _, again = service.join("ABC234", first.client_token, None)
    assert again.patron_id == first.patron_id

def test_join_bad_code():
    service, _ = _setup()
    with pytest.raises(SessionNotFoundError):
        service.join("NOPE22", None, None)

def test_join_ended_session():
    service, _ = _setup(active=False)
    with pytest.raises(SessionAlreadyEndedError):
        service.join("ABC234", None, None)

def test_leave_disconnects_patron():
    service, session = _setup()
    _, patron = service.join("ABC234", None, None)
    service.leave(session.session_id, patron.client_token)
    assert service.list_connected(session.session_id) == []
