from capstone_digital_jukebox.services.SessionService import SessionService
from capstone_digital_jukebox.repositories.SessionRepository import InMemorySessionRepository
from capstone_digital_jukebox.models.Session import SessionAlreadyExistsError, SessionNotFoundError, SessionAlreadyEndedError
import pytest

def test_start_session_creates_new_session():
    repo = InMemorySessionRepository()
    service = SessionService(repo)

    session = service.start_session("s-venue-1")

    assert session.venue_id == "s-venue-1"
    assert session.is_active is True
    assert repo.get(session.session_id) == session

def test_start_session_raises_error_if_active_session_exists():
    repo = InMemorySessionRepository()
    service = SessionService(repo)
    service.start_session("s-venue-1")

    with pytest.raises(SessionAlreadyExistsError):
        service.start_session("s-venue-1")

def test_two_venues_can_have_active_sessions():
    repo = InMemorySessionRepository()
    service = SessionService(repo)

    session1 = service.start_session("s-venue-1")
    session2 = service.start_session("s-venue-2")

    assert session1.venue_id == "s-venue-1"
    assert session2.venue_id == "s-venue-2"
    assert session1.is_active is True
    assert session2.is_active is True

def test_end_session_ends_active_session():
    repo = InMemorySessionRepository()
    service = SessionService(repo)
    session = service.start_session("s-venue-1")

    ended_session = service.end_session(session.session_id)

    assert ended_session.is_active is False
    assert repo.get(session.session_id).is_active is False

def test_venue_can_start_new_session_after_ending_previous():
    repo = InMemorySessionRepository()
    service = SessionService(repo)
    session1 = service.start_session("s-venue-1")
    service.end_session(session1.session_id)

    session2 = service.start_session("s-venue-1")

    assert session2.venue_id == "s-venue-1"
    assert session2.is_active is True
    assert session2.session_id != session1.session_id

def test_end_session_raises_error_if_session_not_found():
    repo = InMemorySessionRepository()
    service = SessionService(repo)

    with pytest.raises(SessionNotFoundError):
        service.end_session("non-existent-session-id")

def test_end_session_raises_error_if_session_already_ended():
    repo = InMemorySessionRepository()
    service = SessionService(repo)
    session = service.start_session("s-venue-1")
    service.end_session(session.session_id)

    with pytest.raises(SessionAlreadyEndedError):
        service.end_session(session.session_id)

def test_get_active_session_returns_active_session():
    repo = InMemorySessionRepository()
    service = SessionService(repo)
    session = service.start_session("s-venue-1")

    active_session = service.get_active_session("s-venue-1")

    assert active_session == session

def test_get_active_session_raises_error_if_no_active_session():
    repo = InMemorySessionRepository()
    service = SessionService(repo)

    with pytest.raises(SessionNotFoundError):
        service.get_active_session("s-venue-1")