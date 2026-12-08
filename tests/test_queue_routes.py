from capstone_digital_jukebox.auth import make_token
from capstone_digital_jukebox.queries import accounts


def test_add_song_to_queue_success(client, venue_id):
    response = client.post(f"/venues/{venue_id}/session")
    session_id = response.json()["session_id"]

    add_song_response = client.post(f"/sessions/{session_id}/queue", json={"song_id": "fake-1"})
    assert add_song_response.status_code == 201
    data = add_song_response.json()
    assert data["song"]["song_id"] == "fake-1"

def test_add_song_to_queue_session_not_found(client):
    response = client.post("/sessions/9999/queue", json={"song_id": "fake-1"})
    assert response.status_code == 404
    data = response.json()
    assert data["detail"] == "Session not found"

def test_get_queue_success(client, venue_id):
    response = client.post(f"/venues/{venue_id}/session")
    session_id = response.json()["session_id"]

    client.post(f"/sessions/{session_id}/queue", json={"song_id": "fake-1"})
    client.post(f"/sessions/{session_id}/queue", json={"song_id": "fake-2"})

    get_queue_response = client.get(f"/sessions/{session_id}/queue")
    assert get_queue_response.status_code == 200
    data = get_queue_response.json()
    assert isinstance(data, list)
    assert len(data) == 2
    assert data[0]["song"]["song_id"] == "fake-1"
    assert data[0]["status"] == "queued"
    assert data[1]["song"]["song_id"] == "fake-2"
    assert data[1]["status"] == "queued"

def test_same_song_added_multiple_times(client, venue_id):
    response = client.post(f"/venues/{venue_id}/session")
    session_id = response.json()["session_id"]

    client.post(f"/sessions/{session_id}/queue", json={"song_id": "fake-1"})
    client.post(f"/sessions/{session_id}/queue", json={"song_id": "fake-1"})

    get_queue_response = client.get(f"/sessions/{session_id}/queue")
    assert get_queue_response.status_code == 200
    data = get_queue_response.json()
    assert isinstance(data, list)
    assert len(data) == 2
    assert data[0]["song"]["song_id"] == "fake-1"
    assert data[0]["status"] == "queued"
    assert data[1]["song"]["song_id"] == "fake-1"
    assert data[1]["status"] == "queued"

def test_new_session_starts_with_empty_queue(client, venue_id):
    response = client.post(f"/venues/{venue_id}/session")
    session_id = response.json()["session_id"]

    get_queue_response = client.get(f"/sessions/{session_id}/queue")
    assert get_queue_response.status_code == 200
    data = get_queue_response.json()
    assert isinstance(data, list)
    assert len(data) == 0

def test_get_queue_session_not_found(client):
    response = client.get("/sessions/9999/queue")
    assert response.status_code == 404
    data = response.json()
    assert data["detail"] == "Session not found"

def test_add_unknown_song_to_queue(client, venue_id):
    response = client.post(f"/venues/{venue_id}/session")
    session_id = response.json()["session_id"]

    add_song_response = client.post(f"/sessions/{session_id}/queue", json={"song_id": "nonexistent-song-id"})
    assert add_song_response.status_code == 404
    data = add_song_response.json()
    assert data["detail"] == "Song not found"
    assert len(client.get(f"/sessions/{session_id}/queue").json()) == 0

def test_add_song_to_ended_session(client, venue_id):
    response = client.post(f"/venues/{venue_id}/session")
    session_id = response.json()["session_id"]

    client.post(f"/sessions/{session_id}/end")

    add_song_response = client.post(f"/sessions/{session_id}/queue", json={"song_id": "fake-1"})
    assert add_song_response.status_code == 409
    data = add_song_response.json()
    assert data["detail"] == "Session has already ended"

def test_ended_session_queue_is_empty(client, venue_id):
    response = client.post(f"/venues/{venue_id}/session")
    session_id = response.json()["session_id"]

    client.post(f"/sessions/{session_id}/queue", json={"song_id": "fake-1"})

    client.post(f"/sessions/{session_id}/end")

    get_queue_response = client.get(f"/sessions/{session_id}/queue")
    assert get_queue_response.status_code == 200
    assert get_queue_response.json() == []

def test_add_song_no_body(client, venue_id):
    response = client.post(f"/venues/{venue_id}/session")
    session_id = response.json()["session_id"]

    add_song_response = client.post(f"/sessions/{session_id}/queue", json={})
    assert add_song_response.status_code == 422
    data = add_song_response.json()
    assert data["detail"][0]["loc"] == ["body", "song_id"]



def test_queue_order_preserved(client, venue_id):
    response = client.post(f"/venues/{venue_id}/session")
    session_id = response.json()["session_id"]

    client.post(f"/sessions/{session_id}/queue", json={"song_id": "fake-1"})
    client.post(f"/sessions/{session_id}/queue", json={"song_id": "fake-2"})
    client.post(f"/sessions/{session_id}/queue", json={"song_id": "fake-3"})

    get_queue_response = client.get(f"/sessions/{session_id}/queue")
    assert get_queue_response.status_code == 200
    data = get_queue_response.json()
    assert isinstance(data, list)
    assert len(data) == 3
    assert data[0]["song"]["song_id"] == "fake-1"
    assert data[1]["song"]["song_id"] == "fake-2"
    assert data[2]["song"]["song_id"] == "fake-3"

def _session_with_songs(client, venue_id):
    session_id = client.post(f"/venues/{venue_id}/session").json()["session_id"]
    item_ids = [client.post(f"/sessions/{session_id}/queue", json={"song_id": s}).json()["item_id"]
                for s in ["fake-1", "fake-2", "fake-3"]]
    return session_id, item_ids

def _song_ids(client, session_id):
    return [item["song"]["song_id"] for item in client.get(f"/sessions/{session_id}/queue").json()]

def test_owner_removes_song(client, venue_id):
    session_id, item_ids = _session_with_songs(client, venue_id)
    response = client.delete(f"/sessions/{session_id}/queue/{item_ids[1]}")
    assert response.status_code == 200
    assert response.json()["status"] == "removed"
    assert _song_ids(client, session_id) == ["fake-1", "fake-3"]

def test_owner_moves_song(client, venue_id):
    session_id, item_ids = _session_with_songs(client, venue_id)
    response = client.patch(f"/sessions/{session_id}/queue/{item_ids[2]}", json={"position": 1})
    assert response.status_code == 200
    assert [item["song"]["song_id"] for item in response.json()] == ["fake-3", "fake-1", "fake-2"]
    assert _song_ids(client, session_id) == ["fake-3", "fake-1", "fake-2"]

def test_queue_items_have_positions(client, venue_id):
    session_id, _ = _session_with_songs(client, venue_id)
    queue = client.get(f"/sessions/{session_id}/queue").json()
    assert [item["position"] for item in queue] == [1, 2, 3]

def test_remove_song_needs_login(client, venue_id):
    session_id, item_ids = _session_with_songs(client, venue_id)
    del client.headers["Authorization"]
    assert client.delete(f"/sessions/{session_id}/queue/{item_ids[0]}").status_code == 401

def test_patron_cannot_remove_song(client, db, venue_id):
    session_id, item_ids = _session_with_songs(client, venue_id)
    fan_id = accounts.create_user(db, "fan", "fan@test.com", "x")
    response = client.delete(f"/sessions/{session_id}/queue/{item_ids[0]}",
                             headers={"Authorization": f"Bearer {make_token(fan_id)}"})
    assert response.status_code == 403

def test_other_owner_cannot_move_song(client, db, venue_id):
    session_id, item_ids = _session_with_songs(client, venue_id)
    other_id, _ = accounts.create_owner_with_venue(db, "other", "other@test.com", "x", "Other Bar")
    response = client.patch(f"/sessions/{session_id}/queue/{item_ids[0]}", json={"position": 3},
                            headers={"Authorization": f"Bearer {make_token(other_id)}"})
    assert response.status_code == 403

def test_remove_unknown_item(client, venue_id):
    session_id, _ = _session_with_songs(client, venue_id)
    response = client.delete(f"/sessions/{session_id}/queue/9999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Queue item not found"

def test_remove_item_from_an_old_session(client, venue_id):
    old_session_id, item_ids = _session_with_songs(client, venue_id)
    client.post(f"/sessions/{old_session_id}/end")
    new_session_id = client.post(f"/venues/{venue_id}/session").json()["session_id"]
    assert client.delete(f"/sessions/{new_session_id}/queue/{item_ids[0]}").status_code == 404

def test_remove_song_twice(client, venue_id):
    session_id, item_ids = _session_with_songs(client, venue_id)
    client.delete(f"/sessions/{session_id}/queue/{item_ids[0]}")
    response = client.delete(f"/sessions/{session_id}/queue/{item_ids[0]}")
    assert response.status_code == 409
    assert response.json()["detail"] == "That song isn't waiting in the queue"

def test_remove_song_from_ended_session(client, venue_id):
    session_id, item_ids = _session_with_songs(client, venue_id)
    client.post(f"/sessions/{session_id}/end")
    response = client.delete(f"/sessions/{session_id}/queue/{item_ids[0]}")
    assert response.status_code == 409
    assert response.json()["detail"] == "Session has already ended"

def test_remove_song_missing_session(client, venue_id):
    assert client.delete("/sessions/9999/queue/1").status_code == 404

def test_move_position_must_be_positive(client, venue_id):
    session_id, item_ids = _session_with_songs(client, venue_id)
    response = client.patch(f"/sessions/{session_id}/queue/{item_ids[0]}", json={"position": 0})
    assert response.status_code == 422
