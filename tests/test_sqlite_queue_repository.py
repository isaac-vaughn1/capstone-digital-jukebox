import pytest
from capstone_digital_jukebox.models.QueueItem import QueueItem, QueueItemStatus
from capstone_digital_jukebox.models.Session import Session, SessionAlreadyEndedError
from capstone_digital_jukebox.providers.FakeProvider import FakeProvider
from capstone_digital_jukebox.queries import sessions, songs
from capstone_digital_jukebox.repositories.SqliteQueueRepository import SqliteQueueRepository
from capstone_digital_jukebox.repositories.SqliteSessionRepository import SqliteSessionRepository
from capstone_digital_jukebox.services.QueueService import QueueService


@pytest.fixture
def session_id(db, venue_id):
    session = Session(venue_id, active=True)
    SqliteSessionRepository(db).save(session)

    return session.session_id


@pytest.fixture
def service(db):
    return QueueService(SqliteQueueRepository(db), SqliteSessionRepository(db), FakeProvider())


def _item(session_id, song_id="fake-1"):
    return QueueItem(song=FakeProvider().get_song(song_id), session_id=session_id, status=QueueItemStatus.QUEUED)


def _end(db, session_id):
    repo = SqliteSessionRepository(db)
    session = repo.get(session_id)
    session.end_session()
    repo.save(session)


def test_save_gives_item_an_id_and_caches_the_song(db, session_id):
    item = _item(session_id)
    SqliteQueueRepository(db).save(item)

    assert item.item_id is not None
    assert songs.get_song(db, "fake-1") is not None


def test_new_items_wait_in_line(db, session_id):
    repo = SqliteQueueRepository(db)
    first = _item(session_id, "fake-1")
    second = _item(session_id, "fake-2")
    repo.save(first)
    repo.save(second)

    assert first.status == QueueItemStatus.QUEUED
    assert second.status == QueueItemStatus.QUEUED


def test_list_by_session_oldest_first(db, session_id):
    repo = SqliteQueueRepository(db)

    for song_id in ["fake-1", "fake-2", "fake-3"]:
        repo.save(_item(session_id, song_id))

    assert [item.song.song_id for item in repo.list_by_session(session_id)] == ["fake-1", "fake-2", "fake-3"]


def test_get_returns_item_with_song_details(db, session_id):
    repo = SqliteQueueRepository(db)
    item = _item(session_id)
    repo.save(item)
    found = repo.get(item.item_id)

    assert found.session_id == session_id
    assert found.song.title == "Fake Song 1"
    assert found.song.genres == ["fake genre"]


def test_service_plays_skips_and_finishes(db, session_id, service):
    service.add_to_queue(session_id, "fake-1")
    service.add_to_queue(session_id, "fake-2")

    first = service.start_next_song(session_id)
    assert first.song.song_id == "fake-1"
    assert sessions.get_session(db, session_id)["status"] == "playing_request"

    service.skip_current_song(session_id)
    second = service.start_next_song(session_id)
    assert second.song.song_id == "fake-2"

    service.finish_current_song(session_id)
    assert service.get_currently_playing(session_id) is None
    assert service.get_queue_for_session(session_id) == []
    assert sessions.get_session(db, session_id)["status"] == "ambient"


def test_playback_is_saved_in_the_db(db, session_id, service):
    service.add_to_queue(session_id, "fake-1")
    service.start_next_song(session_id)

    # a brand new service and repos, like a new request, still sees the playing song
    fresh = QueueService(SqliteQueueRepository(db), SqliteSessionRepository(db), FakeProvider())

    assert fresh.get_currently_playing(session_id).song.song_id == "fake-1"


def test_ended_session_has_no_waiting_songs(db, session_id, service):
    service.add_to_queue(session_id, "fake-1")
    _end(db, session_id)

    assert service.get_queue_for_session(session_id) == []


def test_save_to_ended_session_raises(db, session_id):
    _end(db, session_id)

    with pytest.raises(SessionAlreadyEndedError):
        SqliteQueueRepository(db).save(_item(session_id))

def test_remove_is_saved_in_the_db(db, session_id, service):
    for song_id in ["fake-1", "fake-2", "fake-3"]:
        service.add_to_queue(session_id, song_id)
    first = service.get_queue_for_session(session_id)[0]

    service.remove_item(session_id, first.item_id)

    assert [i.song.song_id for i in service.get_queue_for_session(session_id)] == ["fake-2", "fake-3"]
    assert SqliteQueueRepository(db).get(first.item_id).status == QueueItemStatus.REMOVED


def test_move_is_saved_in_the_db(db, session_id, service):
    for song_id in ["fake-1", "fake-2", "fake-3"]:
        service.add_to_queue(session_id, song_id)
    last = service.get_queue_for_session(session_id)[-1]

    service.move_item(session_id, last.item_id, 1)

    queue = service.get_queue_for_session(session_id)
    assert [i.song.song_id for i in queue] == ["fake-3", "fake-1", "fake-2"]
    assert [i.position for i in queue] == [1, 2, 3]
