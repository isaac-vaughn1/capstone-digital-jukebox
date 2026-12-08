import pytest
from capstone_digital_jukebox.services.QueueService import QueueService
from capstone_digital_jukebox.services.SessionService import SessionService
from capstone_digital_jukebox.repositories.QueueRepository import InMemoryQueueRepository
from capstone_digital_jukebox.repositories.SessionRepository import InMemorySessionRepository
from capstone_digital_jukebox.models.QueueItem import QueueItemStatus, QueueEmptyError, PlayerBusyError, NothingPlayingError, QueueItemNotFoundError, ItemNotWaitingError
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

def test_start_next_song_plays_oldest_queued_song():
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

    # Start the next song
    playing_item = queue_service.start_next_song(session.session_id)

    # Assertions
    assert playing_item is not None
    assert playing_item.song.song_id == "fake-1"
    assert playing_item.status == QueueItemStatus.PLAYING

    with pytest.raises(PlayerBusyError):
        queue_service.start_next_song(session.session_id)

def test_next_song_plays_after_current_song_ends():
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

    # Start the first song
    playing_item1 = queue_service.start_next_song(session.session_id)
    assert playing_item1.song.song_id == "fake-1"
    assert playing_item1.status == QueueItemStatus.PLAYING

    # Simulate ending the first song
    playing_item1 = queue_service.finish_current_song(session.session_id)
    assert playing_item1.status == QueueItemStatus.PLAYED

    # Start the next song
    playing_item2 = queue_service.start_next_song(session.session_id)
    assert playing_item2.song.song_id == "fake-2"
    assert playing_item2.status == QueueItemStatus.PLAYING

def test_skip_current_song_starts_next_song():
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

    # Start the first song
    playing_item1 = queue_service.start_next_song(session.session_id)
    assert playing_item1.song.song_id == "fake-1"
    assert playing_item1.status == QueueItemStatus.PLAYING

    # Skip the current song
    skipped_item = queue_service.skip_current_song(session.session_id)
    assert skipped_item.song.song_id == "fake-1"
    assert skipped_item.status == QueueItemStatus.SKIPPED

    # Start the next song
    playing_item2 = queue_service.start_next_song(session.session_id)
    assert playing_item2.song.song_id == "fake-2"
    assert playing_item2.status == QueueItemStatus.PLAYING

def test_start_next_song_raises_if_no_queued_songs():
    session_repo = InMemorySessionRepository()
    queue_repo = InMemoryQueueRepository()
    provider = FakeProvider()
    session_service = SessionService(session_repo)
    queue_service = QueueService(queue_repo, session_repo, provider)

    # Create a session
    session = session_service.start_session(1)
    assert session.session_id is not None

    # Attempt to start the next song when there are no queued songs
    with pytest.raises(QueueEmptyError):
        queue_service.start_next_song(session.session_id)

def test_finish_current_song_raises_if_nothing_playing():
    session_repo = InMemorySessionRepository()
    queue_repo = InMemoryQueueRepository()
    provider = FakeProvider()
    session_service = SessionService(session_repo)
    queue_service = QueueService(queue_repo, session_repo, provider)

    # Create a session
    session = session_service.start_session(1)
    assert session.session_id is not None

    # Attempt to finish the current song when nothing is playing
    with pytest.raises(NothingPlayingError):
        queue_service.finish_current_song(session.session_id)

def test_skip_current_song_raises_if_nothing_playing():
    session_repo = InMemorySessionRepository()
    queue_repo = InMemoryQueueRepository()
    provider = FakeProvider()
    session_service = SessionService(session_repo)
    queue_service = QueueService(queue_repo, session_repo, provider)

    # Create a session
    session = session_service.start_session(1)
    assert session.session_id is not None

    # Attempt to skip the current song when nothing is playing
    with pytest.raises(NothingPlayingError):
        queue_service.skip_current_song(session.session_id)

def test_get_currently_playing_is_none_if_nothing_playing():
    session_repo = InMemorySessionRepository()
    queue_repo = InMemoryQueueRepository()
    provider = FakeProvider()
    session_service = SessionService(session_repo)
    queue_service = QueueService(queue_repo, session_repo, provider)

    # Create a session
    session = session_service.start_session(1)
    assert session.session_id is not None

    # Attempt to get the currently playing song when nothing is playing
    currently_playing = queue_service.get_currently_playing(session.session_id)
    assert currently_playing is None

def test_get_currently_playing_returns_playing_song():
    session_repo = InMemorySessionRepository()
    queue_repo = InMemoryQueueRepository()
    provider = FakeProvider()
    session_service = SessionService(session_repo)
    queue_service = QueueService(queue_repo, session_repo, provider)

    # Create a session
    session = session_service.start_session(1)
    assert session.session_id is not None

    # Add a song to the queue and start it
    song_id = "fake-1"
    queue_service.add_to_queue(session.session_id, song_id)
    playing_item = queue_service.start_next_song(session.session_id)

    # Get the currently playing song
    currently_playing = queue_service.get_currently_playing(session.session_id)

    # Assertions
    assert currently_playing is not None
    assert currently_playing.song.song_id == song_id
    assert currently_playing.status == QueueItemStatus.PLAYING

def test_playing_song_not_in_queue_while_playing():
    session_repo = InMemorySessionRepository()
    queue_repo = InMemoryQueueRepository()
    provider = FakeProvider()
    session_service = SessionService(session_repo)
    queue_service = QueueService(queue_repo, session_repo, provider)

    # Create a session
    session = session_service.start_session(1)
    assert session.session_id is not None

    # Add a song to the queue and start it
    song_id = "fake-1"
    queue_service.add_to_queue(session.session_id, song_id)
    playing_item = queue_service.start_next_song(session.session_id)

    queue_items = queue_service.get_queue_for_session(session.session_id)
    assert len(queue_items) == 0

def test_unknown_session_raises_on_playback_actions():
    session_repo = InMemorySessionRepository()
    queue_repo = InMemoryQueueRepository()
    provider = FakeProvider()
    queue_service = QueueService(queue_repo, session_repo, provider)

    unknown_session_id = 9999

    with pytest.raises(SessionNotFoundError):
        queue_service.start_next_song(unknown_session_id)

    with pytest.raises(SessionNotFoundError):
        queue_service.finish_current_song(unknown_session_id)

    with pytest.raises(SessionNotFoundError):
        queue_service.skip_current_song(unknown_session_id)

    with pytest.raises(SessionNotFoundError):
        queue_service.get_currently_playing(unknown_session_id)

def test_ended_session_raises_on_playback_actions():
    session_repo = InMemorySessionRepository()
    queue_repo = InMemoryQueueRepository()
    provider = FakeProvider()
    session_service = SessionService(session_repo)
    queue_service = QueueService(queue_repo, session_repo, provider)

    # Create a session and end it
    session = session_service.start_session(1)
    assert session.session_id is not None
    session_service.end_session(session.session_id)

    with pytest.raises(SessionAlreadyEndedError):
        queue_service.start_next_song(session.session_id)

    with pytest.raises(SessionAlreadyEndedError):
        queue_service.finish_current_song(session.session_id)

    with pytest.raises(SessionAlreadyEndedError):
        queue_service.skip_current_song(session.session_id)

def test_multiple_sessions_playback_independently():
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

    # Start playback in both sessions
    playing_item1 = queue_service.start_next_song(session1.session_id)
    playing_item2 = queue_service.start_next_song(session2.session_id)

    # Assertions
    assert playing_item1.song.song_id == "fake-1"
    assert playing_item2.song.song_id == "fake-2"

def _queue_with_three_songs():
    session_repo = InMemorySessionRepository()
    queue_service = QueueService(InMemoryQueueRepository(), session_repo, FakeProvider())
    session_service = SessionService(session_repo)
    session = session_service.start_session(1)
    items = [queue_service.add_to_queue(session.session_id, s) for s in ["fake-1", "fake-2", "fake-3"]]
    return queue_service, session_service, session, items

def _song_ids(queue_service, session_id):
    return [item.song.song_id for item in queue_service.get_queue_for_session(session_id)]

def test_remove_item_takes_it_out_of_the_queue():
    queue_service, _, session, items = _queue_with_three_songs()
    removed = queue_service.remove_item(session.session_id, items[1].item_id)
    assert removed.status == QueueItemStatus.REMOVED
    assert _song_ids(queue_service, session.session_id) == ["fake-1", "fake-3"]

def test_remove_item_twice_raises():
    queue_service, _, session, items = _queue_with_three_songs()
    queue_service.remove_item(session.session_id, items[0].item_id)
    with pytest.raises(ItemNotWaitingError):
        queue_service.remove_item(session.session_id, items[0].item_id)

def test_remove_playing_song_raises():
    queue_service, _, session, items = _queue_with_three_songs()
    queue_service.start_next_song(session.session_id)
    with pytest.raises(ItemNotWaitingError):
        queue_service.remove_item(session.session_id, items[0].item_id)

def test_remove_unknown_item_raises():
    queue_service, _, session, _ = _queue_with_three_songs()
    with pytest.raises(QueueItemNotFoundError):
        queue_service.remove_item(session.session_id, 9999)

def test_remove_item_from_another_session_raises():
    queue_service, session_service, session, items = _queue_with_three_songs()
    other = session_service.start_session(2)
    with pytest.raises(QueueItemNotFoundError):
        queue_service.remove_item(other.session_id, items[0].item_id)

def test_remove_item_in_ended_session_raises():
    queue_service, session_service, session, items = _queue_with_three_songs()
    session_service.end_session(session.session_id)
    with pytest.raises(SessionAlreadyEndedError):
        queue_service.remove_item(session.session_id, items[0].item_id)

def test_move_item_to_front():
    queue_service, _, session, items = _queue_with_three_songs()
    queue_service.move_item(session.session_id, items[2].item_id, 1)
    assert _song_ids(queue_service, session.session_id) == ["fake-3", "fake-1", "fake-2"]

def test_move_item_past_the_end_goes_last():
    queue_service, _, session, items = _queue_with_three_songs()
    queue_service.move_item(session.session_id, items[0].item_id, 99)
    assert _song_ids(queue_service, session.session_id) == ["fake-2", "fake-3", "fake-1"]

def test_next_song_follows_new_order():
    queue_service, _, session, items = _queue_with_three_songs()
    queue_service.move_item(session.session_id, items[2].item_id, 1)
    assert queue_service.start_next_song(session.session_id).song.song_id == "fake-3"
