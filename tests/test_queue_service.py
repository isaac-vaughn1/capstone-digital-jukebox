import pytest
from capstone_digital_jukebox.services.QueueService import QueueService
from capstone_digital_jukebox.services.SessionService import SessionService
from capstone_digital_jukebox.repositories.QueueRepository import InMemoryQueueRepository
from capstone_digital_jukebox.repositories.SessionRepository import InMemorySessionRepository
from capstone_digital_jukebox.models.QueueItem import QueueItemStatus
from capstone_digital_jukebox.models.Song import SongNotFoundError
from capstone_digital_jukebox.providers.FakeProvider import FakeProvider
from capstone_digital_jukebox.models.Session import SessionNotFoundError, SessionAlreadyEndedError


def test_add_song_to_queue():
    # Setup
    session_repo = InMemorySessionRepository()
    queue_repo = InMemoryQueueRepository()
    provider = FakeProvider()
    session_service = SessionService(session_repo)
    queue_service = QueueService(queue_repo, session_repo, provider)

    # Create a session
    session = session_service.start_session(1)
    assert session.session_id is not None

    # Add a song to the queue
    song_id = "fake-1"
    queue_item = queue_service.add_to_queue(session.session_id, song_id)

    # Assertions
    assert queue_item is not None
    assert queue_item.song.song_id == song_id
    assert queue_item.session_id == session.session_id
    assert queue_item.status == QueueItemStatus.QUEUED

def test_add_song_to_queue_with_invalid_session():
    session_repo = InMemorySessionRepository()
    queue_repo = InMemoryQueueRepository()
    provider = FakeProvider()
    queue_service = QueueService(queue_repo, session_repo, provider)

    song_id = "fake-1"
    invalid_session_id = 9999

    with pytest.raises(SessionNotFoundError):
        queue_service.add_to_queue(invalid_session_id, song_id)

def test_songs_returned_in_queue_order():
    session_repo = InMemorySessionRepository()
    queue_repo = InMemoryQueueRepository()
    provider = FakeProvider()
    session_service = SessionService(session_repo)
    queue_service = QueueService(queue_repo, session_repo, provider)

    # Create a session
    session = session_service.start_session(1)
    assert session.session_id is not None

    # Add multiple songs to the queue
    song_ids = ["fake-1", "fake-2", "fake-3"]
    for song_id in song_ids:
        queue_service.add_to_queue(session.session_id, song_id)

    # Retrieve the queue
    queue_items = queue_service.get_queue_for_session(session.session_id)

    # Assertions
    assert len(queue_items) == len(song_ids)
    for i, queue_item in enumerate(queue_items):
        assert queue_item.song.song_id == song_ids[i]
        assert queue_item.status == QueueItemStatus.QUEUED

def test_same_song_added_multiple_times():
    session_repo = InMemorySessionRepository()
    queue_repo = InMemoryQueueRepository()
    provider = FakeProvider()
    session_service = SessionService(session_repo)
    queue_service = QueueService(queue_repo, session_repo, provider)

    # Create a session
    session = session_service.start_session(1)
    assert session.session_id is not None

    # Add the same song multiple times to the queue
    song_id = "fake-1"
    for _ in range(3):
        queue_service.add_to_queue(session.session_id, song_id)

    # Retrieve the queue
    queue_items = queue_service.get_queue_for_session(session.session_id)

    # Assertions
    assert len(queue_items) == 3
    assert len({item.item_id for item in queue_items}) == 3
    assert all(item.song.song_id == song_id for item in queue_items)

def test_two_sessions_have_separate_queues():
    session_repo = InMemorySessionRepository()
    queue_repo = InMemoryQueueRepository()
    provider = FakeProvider()
    session_service = SessionService(session_repo)
    queue_service = QueueService(queue_repo, session_repo, provider)

    # Create two sessions
    session1 = session_service.start_session(1)
    assert session1.session_id is not None
    session2 = session_service.start_session(2)
    assert session2.session_id is not None

    # Add songs to both queues
    queue_service.add_to_queue(session1.session_id, "fake-1")
    queue_service.add_to_queue(session2.session_id, "fake-2")

    # Retrieve the queues
    queue_items_session1 = queue_service.get_queue_for_session(session1.session_id)
    queue_items_session2 = queue_service.get_queue_for_session(session2.session_id)

    # Assertions
    assert len(queue_items_session1) == 1
    assert len(queue_items_session2) == 1
    assert queue_items_session1[0].song.song_id == "fake-1"
    assert queue_items_session2[0].song.song_id == "fake-2"
    assert queue_items_session1[0].session_id != queue_items_session2[0].session_id


def test_new_session_queue_is_empty():
    session_repo = InMemorySessionRepository()
    queue_repo = InMemoryQueueRepository()
    provider = FakeProvider()
    session_service = SessionService(session_repo)
    queue_service = QueueService(queue_repo, session_repo, provider)

    # Create a new session
    session = session_service.start_session(1)
    assert session.session_id is not None

    # Retrieve the queue for the new session
    queue_items = queue_service.get_queue_for_session(session.session_id)

    # Assertions
    assert len(queue_items) == 0

def test_unknown_session_raises_on_retrieve_queue():
    session_repo = InMemorySessionRepository()
    queue_repo = InMemoryQueueRepository()
    provider = FakeProvider()
    queue_service = QueueService(queue_repo, session_repo, provider)

    unknown_session_id = 9999

    with pytest.raises(SessionNotFoundError):
        queue_service.get_queue_for_session(unknown_session_id)

def test_unknown_session_raises_on_add_to_queue():
    session_repo = InMemorySessionRepository()
    queue_repo = InMemoryQueueRepository()
    provider = FakeProvider()
    queue_service = QueueService(queue_repo, session_repo, provider)

    unknown_session_id = 9999
    song_id = "fake-1"

    with pytest.raises(SessionNotFoundError):
        queue_service.add_to_queue(unknown_session_id, song_id)


def test_add_song_to_queue_with_invalid_song():
    session_repo = InMemorySessionRepository()
    queue_repo = InMemoryQueueRepository()
    provider = FakeProvider()
    session_service = SessionService(session_repo)
    queue_service = QueueService(queue_repo, session_repo, provider)

    # Create a session
    session = session_service.start_session(1)
    assert session.session_id is not None

    # Attempt to add an invalid song to the queue
    invalid_song_id = "invalid-song-id"

    with pytest.raises(SongNotFoundError):
        queue_service.add_to_queue(session.session_id, invalid_song_id)

    assert len(queue_service.get_queue_for_session(session.session_id)) == 0

def test_add_to_ended_session_raises():
    session_repo = InMemorySessionRepository()
    queue_repo = InMemoryQueueRepository()
    provider = FakeProvider()
    session_service = SessionService(session_repo)
    queue_service = QueueService(queue_repo, session_repo, provider)

    # Create a session and end it
    session = session_service.start_session(1)
    assert session.session_id is not None
    session_service.end_session(session.session_id)

    # Attempt to add a song to the ended session
    song_id = "fake-1"

    with pytest.raises(SessionAlreadyEndedError):
        queue_service.add_to_queue(session.session_id, song_id)

def test_ended_session_queue_is_accessible():
    session_repo = InMemorySessionRepository()
    queue_repo = InMemoryQueueRepository()
    provider = FakeProvider()
    session_service = SessionService(session_repo)
    queue_service = QueueService(queue_repo, session_repo, provider)

    # Create a session and end it
    session = session_service.start_session(1)
    assert session.session_id is not None
    queue_service.add_to_queue(session.session_id, "fake-1")
    session_service.end_session(session.session_id)

    # Retrieve the queue for the ended session
    queue_items = queue_service.get_queue_for_session(session.session_id)

    # Assertions
    assert len(queue_items) == 1