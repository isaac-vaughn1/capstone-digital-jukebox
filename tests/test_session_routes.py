from capstone_digital_jukebox.queries import accounts


def test_start_session_success(client, venue_id):
    response = client.post(f"/venues/{venue_id}/session")
    assert response.status_code == 201
    data = response.json()
    assert data["venue_id"] == venue_id
    assert data["is_active"] is True

def test_start_session_conflict(client, venue_id):
    client.post(f"/venues/{venue_id}/session")
    response = client.post(f"/venues/{venue_id}/session")
    assert response.status_code == 409

def test_start_session_unapproved_venue(client, db):
    _, pending_id = accounts.create_owner_with_venue(db, "new", "new@test.com", "x", "New Bar")
    response = client.post(f"/venues/{pending_id}/session")
    assert response.status_code == 409

def test_end_session_success(client, venue_id):
    session_id = client.post(f"/venues/{venue_id}/session").json()["session_id"]
    response = client.post(f"/sessions/{session_id}/end")
    assert response.status_code == 200
    assert response.json()["is_active"] is False

def test_end_session_not_found(client):
    response = client.post("/sessions/9999/end")
    assert response.status_code == 404

def test_end_session_already_ended(client, venue_id):
    session_id = client.post(f"/venues/{venue_id}/session").json()["session_id"]
    client.post(f"/sessions/{session_id}/end")
    response = client.post(f"/sessions/{session_id}/end")
    assert response.status_code == 409

def test_get_active_session_success(client, venue_id):
    client.post(f"/venues/{venue_id}/session")
    response = client.get(f"/venues/{venue_id}/session")
    assert response.status_code == 200
    data = response.json()
    assert data["venue_id"] == venue_id
    assert data["is_active"] is True

def test_get_active_session_not_found(client, venue_id):
    response = client.get(f"/venues/{venue_id}/session")
    assert response.status_code == 404

def test_get_active_session_after_ending(client, venue_id):
    session_id = client.post(f"/venues/{venue_id}/session").json()["session_id"]
    client.post(f"/sessions/{session_id}/end")
    response = client.get(f"/venues/{venue_id}/session")
    assert response.status_code == 404
