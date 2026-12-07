import pytest
from capstone_digital_jukebox.queries import queue, sessions, songs


@pytest.fixture
def session_id(db, venue_id):
    songs.upsert_song(db, {"song_id": "s1", "title": "One", "artist": "A", "duration_seconds": 180})
    songs.upsert_song(db, {"song_id": "s2", "title": "Two", "artist": "B", "duration_seconds": 200})

    return sessions.start_session(db, venue_id, "qr-1")


def test_add_waits_in_line(db, session_id):
    queue_id = sessions.get_queue_id(db, session_id)
    item_id = queue.add_queue_item(db, queue_id, "s1", None)

    assert queue.get_queue_item(db, item_id)["status"] == "queued"
    assert queue.now_playing(db, queue_id) is None


def test_list_session_items_oldest_first(db, session_id):
    queue_id = sessions.get_queue_id(db, session_id)
    first = queue.add_queue_item(db, queue_id, "s1", None)
    second = queue.add_queue_item(db, queue_id, "s2", None)

    assert [row["queue_item_id"] for row in queue.list_session_items(db, queue_id)] == [first, second]


def test_playing_moves_song_out_of_line(db, session_id):
    queue_id = sessions.get_queue_id(db, session_id)
    first = queue.add_queue_item(db, queue_id, "s1", None)
    second = queue.add_queue_item(db, queue_id, "s2", None)
    queue.set_item_status(db, first, "playing")

    assert queue.now_playing(db, queue_id)["queue_item_id"] == first
    assert queue.get_queue_item(db, second)["position"] == 1
    assert sessions.get_session(db, session_id)["status"] == "playing_request"


def test_finished_song_sets_session_back_to_ambient(db, session_id):
    queue_id = sessions.get_queue_id(db, session_id)
    item_id = queue.add_queue_item(db, queue_id, "s1", None)
    queue.set_item_status(db, item_id, "playing")
    queue.set_item_status(db, item_id, "played")

    assert queue.get_queue_item(db, item_id)["status"] == "played"
    assert sessions.get_session(db, session_id)["status"] == "ambient"


def test_set_item_status_rejects_other_statuses(db, session_id):
    queue_id = sessions.get_queue_id(db, session_id)
    item_id = queue.add_queue_item(db, queue_id, "s1", None)

    with pytest.raises(ValueError):
        queue.set_item_status(db, item_id, "removed")
