from capstone_digital_jukebox.queries import accounts
from capstone_digital_jukebox.auth import make_token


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
    owner_id, pending_id = accounts.create_owner_with_venue(db, "new", "new@test.com", "x", "New Bar")
    client.headers["Authorization"] = f"Bearer {make_token(owner_id)}"
    response = client.post(f"/venues/{pending_id}/session")
    assert response.status_code == 409

def test_end_session_success(client, venue_id):
    session_id = client.post(f"/venues/{venue_id}/session").json()["session_id"]
    response = client.post(f"/sessions/{session_id}/end")
    assert response.status_code == 200
    assert response.json()["is_active"] is False

def test_end_session_not_found(client, venue_id):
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

def test_start_session_needs_login(client, venue_id):
    del client.headers["Authorization"]
    assert client.post(f"/venues/{venue_id}/session").status_code == 401

def test_other_owner_cannot_start_session(client, db, venue_id):
    other_id, _ = accounts.create_owner_with_venue(db, "other", "other@test.com", "x", "Other Bar")
    response = client.post(f"/venues/{venue_id}/session",
                           headers={"Authorization": f"Bearer {make_token(other_id)}"})
    assert response.status_code == 403

def test_patron_cannot_start_session(client, db, venue_id):
    fan_id = accounts.create_user(db, "fan", "fan@test.com", "x")
    response = client.post(f"/venues/{venue_id}/session",
                           headers={"Authorization": f"Bearer {make_token(fan_id)}"})
    assert response.status_code == 403

def test_admin_can_start_any_session(client, db, venue_id):
    admin_id = accounts.create_user(db, "admin", "admin@test.com", "x", role="admin")
    response = client.post(f"/venues/{venue_id}/session",
                           headers={"Authorization": f"Bearer {make_token(admin_id)}"})
    assert response.status_code == 201

def test_other_owner_cannot_end_session(client, db, venue_id):
    session_id = client.post(f"/venues/{venue_id}/session").json()["session_id"]
    other_id, _ = accounts.create_owner_with_venue(db, "other", "other@test.com", "x", "Other Bar")
    response = client.post(f"/sessions/{session_id}/end",
                           headers={"Authorization": f"Bearer {make_token(other_id)}"})
    assert response.status_code == 403

def test_anyone_can_view_active_session(client, venue_id):
    client.post(f"/venues/{venue_id}/session")
    del client.headers["Authorization"]
    assert client.get(f"/venues/{venue_id}/session").status_code == 200
