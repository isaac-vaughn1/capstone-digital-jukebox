import pytest
from pytest import raises
from capstone_digital_jukebox import dependencies
from capstone_digital_jukebox.repositories.QueueRepository import InMemoryQueueRepository

@pytest.fixture(autouse=True)
def fresh_queue_repo(monkeypatch):
    monkeypatch.setattr(dependencies, "queue_repo", InMemoryQueueRepository())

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

def test_get_queue_for_ended_session(client, venue_id):
    response = client.post(f"/venues/{venue_id}/session")
    session_id = response.json()["session_id"]

    client.post(f"/sessions/{session_id}/queue", json={"song_id": "fake-1"})

    client.post(f"/sessions/{session_id}/end")

    get_queue_response = client.get(f"/sessions/{session_id}/queue")
    assert get_queue_response.status_code == 200
    data = get_queue_response.json()
    assert isinstance(data, list)
    assert len(data) == 1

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
