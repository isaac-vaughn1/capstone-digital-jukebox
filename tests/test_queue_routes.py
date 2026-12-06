from fastapi.testclient import TestClient
from pytest import raises
from capstone_digital_jukebox.main import app

client = TestClient(app)

def test_add_song_to_queue_success():
    response = client.post("/venues/q-venue-1/session")
    session_id = response.json()["session_id"]

    add_song_response = client.post(f"/sessions/{session_id}/queue", json={"song_id": "fake-1"})
    assert add_song_response.status_code == 201
    data = add_song_response.json()
    assert data["song"]["song_id"] == "fake-1"

def test_add_song_to_queue_session_not_found():
    response = client.post("/sessions/nonexistent-session-id/queue", json={"song_id": "fake-1"})
    assert response.status_code == 404
    data = response.json()
    assert data["detail"] == "Session not found"

def test_get_queue_success():
    response = client.post("/venues/q-venue-2/session")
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

def test_same_song_added_multiple_times():
    response = client.post("/venues/q-venue-3/session")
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

def test_new_session_starts_with_empty_queue():
    response = client.post("/venues/q-venue-4/session")
    session_id = response.json()["session_id"]

    get_queue_response = client.get(f"/sessions/{session_id}/queue")
    assert get_queue_response.status_code == 200
    data = get_queue_response.json()
    assert isinstance(data, list)
    assert len(data) == 0

def test_get_queue_session_not_found():
    response = client.get("/sessions/nonexistent-session-id/queue")
    assert response.status_code == 404
    data = response.json()
    assert data["detail"] == "Session not found"

def test_add_unknown_song_to_queue():
    response = client.post("/venues/q-venue-5/session")
    session_id = response.json()["session_id"]

    add_song_response = client.post(f"/sessions/{session_id}/queue", json={"song_id": "nonexistent-song-id"})
    assert add_song_response.status_code == 404
    data = add_song_response.json()
    assert data["detail"] == "Song not found"
    assert len(client.get(f"/sessions/{session_id}/queue").json()) == 0

def test_add_song_to_ended_session():
    response = client.post("/venues/q-venue-6/session")
    session_id = response.json()["session_id"]

    client.post(f"/sessions/{session_id}/end")

    add_song_response = client.post(f"/sessions/{session_id}/queue", json={"song_id": "fake-1"})
    assert add_song_response.status_code == 409
    data = add_song_response.json()
    assert data["detail"] == "Session has already ended"

def test_get_queue_for_ended_session():
    response = client.post("/venues/q-venue-7/session")
    session_id = response.json()["session_id"]

    client.post(f"/sessions/{session_id}/queue", json={"song_id": "fake-1"})

    client.post(f"/sessions/{session_id}/end")

    get_queue_response = client.get(f"/sessions/{session_id}/queue")
    assert get_queue_response.status_code == 200
    data = get_queue_response.json()
    assert isinstance(data, list)
    assert len(data) == 1

def test_add_song_no_body():
    response = client.post("/venues/q-venue-8/session")
    session_id = response.json()["session_id"]

    add_song_response = client.post(f"/sessions/{session_id}/queue", json={})
    assert add_song_response.status_code == 422
    data = add_song_response.json()
    assert data["detail"][0]["loc"] == ["body", "song_id"]



def test_queue_order_preserved():
    response = client.post("/venues/q-venue-9/session")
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