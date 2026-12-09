from capstone_digital_jukebox.auth import make_token
from capstone_digital_jukebox.queries import accounts, queue, sessions


def _as_guest(client, method, url, **kwargs):
    # Send a request without the owner's login, like a patron's phone
    owner_auth = client.headers.pop("Authorization", None)
    response = client.request(method, url, **kwargs)
    if owner_auth:
        client.headers["Authorization"] = owner_auth
    return response


def _joined(client, venue_id):
    # A running session with one guest in it
    data = client.post(f"/venues/{venue_id}/session").json()
    joined = _as_guest(client, "POST", f"/join/{data['qr_code']}").json()
    return data["session_id"], joined


def _request(client, session_id, token, song_id):
    return _as_guest(client, "POST", f"/sessions/{session_id}/queue",
                     json={"song_id": song_id, "client_token": token})


def _set(client, venue_id, **fields):
    return client.patch(f"/venues/{venue_id}/settings", json=fields)


# ---------- settings ----------

def test_get_default_settings(client, venue_id):
    response = client.get(f"/venues/{venue_id}/settings")
    assert response.status_code == 200
    data = response.json()
    assert data["queue_limit"] == 50
    assert data["explicit_allowed"] is True
    assert data["allowed_genres"] == []

def test_update_settings(client, venue_id):
    response = _set(client, venue_id, queue_limit=10, explicit_allowed=False, allowed_genres=["Rock", "pop"])
    assert response.status_code == 200
    data = response.json()
    assert data["queue_limit"] == 10
    assert data["explicit_allowed"] is False
    assert data["allowed_genres"] == ["pop", "rock"]
    assert data["repeat_cooldown_minutes"] == 60  # left alone

def test_bad_queue_limit(client, venue_id):
    assert _set(client, venue_id, queue_limit=0).status_code == 422

def test_guest_cannot_see_settings(client, venue_id):
    assert _as_guest(client, "GET", f"/venues/{venue_id}/settings").status_code == 401

def test_other_owner_cannot_change_settings(client, db, venue_id):
    other_id, _ = accounts.create_owner_with_venue(db, "other", "other@test.com", "x", "Other Bar")
    response = client.patch(f"/venues/{venue_id}/settings", json={"queue_limit": 1},
                            headers={"Authorization": f"Bearer {make_token(other_id)}"})
    assert response.status_code == 403

def test_settings_unknown_venue(db, client):
    admin_id = accounts.create_user(db, "boss", "boss@test.com", "x", role="admin")
    response = client.get("/venues/9999/settings", headers={"Authorization": f"Bearer {make_token(admin_id)}"})
    assert response.status_code == 404


# ---------- request rules ----------
# fake songs: even numbers are explicit, every song's genre is "fake genre"

def test_explicit_song_rejected(client, venue_id):
    _set(client, venue_id, explicit_allowed=False)
    session_id, joined = _joined(client, venue_id)
    response = _request(client, session_id, joined["client_token"], "fake-0")
    assert response.status_code == 409
    assert response.json()["detail"] == "This venue doesn't allow explicit songs"
    assert _request(client, session_id, joined["client_token"], "fake-1").status_code == 201

def test_genre_not_allowed(client, venue_id):
    _set(client, venue_id, allowed_genres=["rock"])
    session_id, joined = _joined(client, venue_id)
    response = _request(client, session_id, joined["client_token"], "fake-1")
    assert response.status_code == 409
    assert response.json()["detail"] == "This venue doesn't allow that genre"

def test_allowed_genre_passes(client, venue_id):
    _set(client, venue_id, allowed_genres=["fake genre"])
    session_id, joined = _joined(client, venue_id)
    assert _request(client, session_id, joined["client_token"], "fake-1").status_code == 201

def test_duplicate_request_rejected(client, venue_id):
    session_id, joined = _joined(client, venue_id)
    _request(client, session_id, joined["client_token"], "fake-1")
    response = _request(client, session_id, joined["client_token"], "fake-1")
    assert response.status_code == 409
    assert response.json()["detail"] == "That song is already in the queue"

def test_queue_full(client, venue_id):
    _set(client, venue_id, queue_limit=1)
    session_id, joined = _joined(client, venue_id)
    _request(client, session_id, joined["client_token"], "fake-1")
    response = _request(client, session_id, joined["client_token"], "fake-3")
    assert response.status_code == 409
    assert response.json()["detail"] == "The queue is full, try again after a few songs play"

def test_recently_played_song_rejected(client, db, venue_id):
    session_id, joined = _joined(client, venue_id)
    _request(client, session_id, joined["client_token"], "fake-1")
    queue_id = sessions.get_queue_id(db, session_id)
    queue.start_if_idle(db, queue_id)  # fake-1 starts playing
    queue.advance_queue(db, queue_id)  # and finishes
    response = _request(client, session_id, joined["client_token"], "fake-1")
    assert response.status_code == 409
    assert "played recently" in response.json()["detail"]

def test_no_cooldown_lets_song_repeat(client, db, venue_id):
    _set(client, venue_id, repeat_cooldown_minutes=0)
    session_id, joined = _joined(client, venue_id)
    _request(client, session_id, joined["client_token"], "fake-1")
    queue_id = sessions.get_queue_id(db, session_id)
    queue.start_if_idle(db, queue_id)
    queue.advance_queue(db, queue_id)
    assert _request(client, session_id, joined["client_token"], "fake-1").status_code == 201

def test_owner_skips_rules(client, venue_id):
    _set(client, venue_id, explicit_allowed=False)
    session_id, _ = _joined(client, venue_id)
    response = client.post(f"/sessions/{session_id}/queue", json={"song_id": "fake-0"})
    assert response.status_code == 201
