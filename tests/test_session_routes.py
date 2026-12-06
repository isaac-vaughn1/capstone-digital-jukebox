from fastapi.testclient import TestClient
from capstone_digital_jukebox.main import app

client = TestClient(app)

def test_start_session_success():
    response = client.post("/venues/venue-1/session")
    assert response.status_code == 201
    data = response.json()
    assert data["venue_id"] == "venue-1"
    assert data["is_active"] is True

def test_start_session_conflict():
    client.post("/venues/venue-2/session")
    response = client.post("/venues/venue-2/session")
    assert response.status_code == 409

def test_end_session_success():
    start_response = client.post("/venues/venue-3/session")
    session_id = start_response.json()["session_id"]

    end_response = client.post(f"/sessions/{session_id}/end")
    assert end_response.status_code == 200
    data = end_response.json()
    assert data["is_active"] is False

def test_end_session_not_found():
    response = client.post("/sessions/nonexistent-session-id/end")
    assert response.status_code == 404

def test_end_session_already_ended():
    start_response = client.post("/venues/venue-4/session")
    session_id = start_response.json()["session_id"]

    client.post(f"/sessions/{session_id}/end")
    end_response = client.post(f"/sessions/{session_id}/end")
    assert end_response.status_code == 409

def test_get_active_session_success():
    client.post("/venues/venue-5/session")
    response = client.get("/venues/venue-5/session")
    assert response.status_code == 200
    data = response.json()
    assert data["venue_id"] == "venue-5"
    assert data["is_active"] is True

def test_get_active_session_not_found():
    response = client.get("/venues/venue-6/session")
    assert response.status_code == 404

def test_get_active_session_after_ending():
    start_response = client.post("/venues/venue-7/session")
    session_id = start_response.json()["session_id"]

    client.post(f"/sessions/{session_id}/end")
    response = client.get("/venues/venue-7/session")
    assert response.status_code == 404