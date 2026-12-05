import pytest
from capstone_digital_jukebox.repositories.SessionRepository import InMemorySessionRepository
from capstone_digital_jukebox.models.Session import Session


def test_finds_active_session_for_venue():
    repo = InMemorySessionRepository()
    session = Session("venue-1", active=True)
    repo.save(session)

    found = repo.find_active_by_venue("venue-1")

    assert found == session

def test_venue_with_no_active_session_returns_none():
   repo = InMemorySessionRepository()
   session = Session("venue-1", active=False)
   repo.save(session)
   found = repo.find_active_by_venue("venue-1")
   assert found == None

def test_ended_session_not_found():
    repo = InMemorySessionRepository()
    session = Session("venue-1", active=True)
    repo.save(session)
    session.end_session()
    repo.save(session)
    found = repo.find_active_by_venue("venue-1")

    assert found == None

def test_ignores_other_venues():
    repo = InMemorySessionRepository()
    session = Session("venue-1", active=True)
    repo.save(session)

    found = repo.find_active_by_venue("venue-2")


    assert found == None