from capstone_digital_jukebox.auth import make_token
from capstone_digital_jukebox.queries import accounts, moderation


def _start(client, venue_id):
    # Start a session as the owner and give back its id and join code
    data = client.post(f"/venues/{venue_id}/session").json()
    return data["session_id"], data["qr_code"]


def _as_guest(client, method, url, **kwargs):
    # Send a request without the owner's login, like a patron's phone
    owner_auth = client.headers.pop("Authorization", None)
    response = client.request(method, url, **kwargs)
    if owner_auth:
        client.headers["Authorization"] = owner_auth
    return response


def _joined(client, venue_id):
    # A running session with one guest in it
    session_id, code = _start(client, venue_id)
    joined = _as_guest(client, "POST", f"/join/{code}").json()
    return session_id, code, joined


def _ban(client, session_id, patron_id, **body):
    return client.post(f"/sessions/{session_id}/patrons/{patron_id}/ban", json=body or None)


def _request(client, session_id, token):
    return _as_guest(client, "POST", f"/sessions/{session_id}/queue",
                     json={"song_id": "fake-1", "client_token": token})


def test_owner_bans_patron(client, venue_id):
    session_id, _, joined = _joined(client, venue_id)
    response = _ban(client, session_id, joined["patron_id"], reason="Spamming")
    assert response.status_code == 201
    ban = response.json()
    assert ban["display_name"] == joined["display_name"]
    assert ban["reason"] == "Spamming"
    assert ban["expires_at"] is None
    assert ban["is_active"] is True

def test_ban_default_reason(client, venue_id):
    session_id, _, joined = _joined(client, venue_id)
    assert _ban(client, session_id, joined["patron_id"]).json()["reason"] == "Blocked by staff"

def test_timed_ban_has_expiry(client, venue_id):
    session_id, _, joined = _joined(client, venue_id)
    assert _ban(client, session_id, joined["patron_id"], minutes=60).json()["expires_at"] is not None

def test_bad_ban_length(client, venue_id):
    session_id, _, joined = _joined(client, venue_id)
    assert _ban(client, session_id, joined["patron_id"], minutes=0).status_code == 422

def test_banned_patron_leaves_connected_list(client, venue_id):
    session_id, _, joined = _joined(client, venue_id)
    _ban(client, session_id, joined["patron_id"])
    assert client.get(f"/sessions/{session_id}/patrons").json() == []

def test_banned_patron_cannot_request(client, venue_id):
    session_id, _, joined = _joined(client, venue_id)
    _ban(client, session_id, joined["patron_id"])
    response = _request(client, session_id, joined["client_token"])
    assert response.status_code == 403
    assert response.json()["detail"] == "You've been blocked at this venue"

def test_banned_patron_cannot_rejoin(client, venue_id):
    session_id, code, joined = _joined(client, venue_id)
    _ban(client, session_id, joined["patron_id"])
    response = _as_guest(client, "POST", f"/join/{code}", json={"client_token": joined["client_token"]})
    assert response.status_code == 403

def test_ban_follows_account(client, db, venue_id):
    session_id, code = _start(client, venue_id)
    user_id = accounts.create_user(db, "sam", "sam@test.com", "x")
    sam = {"Authorization": f"Bearer {make_token(user_id)}"}
    joined = client.post(f"/join/{code}", headers=sam).json()
    _ban(client, session_id, joined["patron_id"])
    # a new browser (no client_token) is still blocked while logged in as sam
    assert client.post(f"/join/{code}", headers=sam).status_code == 403

def test_list_bans(client, venue_id):
    session_id, _, joined = _joined(client, venue_id)
    ban_id = _ban(client, session_id, joined["patron_id"]).json()["ban_id"]
    response = client.get(f"/venues/{venue_id}/bans")
    assert response.status_code == 200
    assert [b["ban_id"] for b in response.json()] == [ban_id]

def test_lift_ban(client, venue_id):
    session_id, _, joined = _joined(client, venue_id)
    ban_id = _ban(client, session_id, joined["patron_id"]).json()["ban_id"]
    response = client.delete(f"/venues/{venue_id}/bans/{ban_id}")
    assert response.status_code == 200
    assert response.json()["is_active"] is False
    assert client.get(f"/venues/{venue_id}/bans").json() == []
    assert _request(client, session_id, joined["client_token"]).status_code == 201

def test_lift_ban_twice(client, venue_id):
    session_id, _, joined = _joined(client, venue_id)
    ban_id = _ban(client, session_id, joined["patron_id"]).json()["ban_id"]
    client.delete(f"/venues/{venue_id}/bans/{ban_id}")
    assert client.delete(f"/venues/{venue_id}/bans/{ban_id}").status_code == 404

def test_lift_unknown_ban(client, venue_id):
    assert client.delete(f"/venues/{venue_id}/bans/9999").status_code == 404

def test_ban_unknown_patron(client, venue_id):
    session_id, _ = _start(client, venue_id)
    response = _ban(client, session_id, 9999)
    assert response.status_code == 404
    assert response.json()["detail"] == "Patron not found"

def test_guest_cannot_ban(client, venue_id):
    session_id, _, joined = _joined(client, venue_id)
    response = _as_guest(client, "POST", f"/sessions/{session_id}/patrons/{joined['patron_id']}/ban")
    assert response.status_code == 401

def test_other_owner_cannot_see_bans(client, db, venue_id):
    other_id, _ = accounts.create_owner_with_venue(db, "other", "other@test.com", "x", "Other Bar")
    response = client.get(f"/venues/{venue_id}/bans", headers={"Authorization": f"Bearer {make_token(other_id)}"})
    assert response.status_code == 403

def test_guest_needs_token_to_request(client, venue_id):
    session_id, _ = _start(client, venue_id)
    response = _as_guest(client, "POST", f"/sessions/{session_id}/queue", json={"song_id": "fake-1"})
    assert response.status_code == 403

def test_lift_ban_reconnects_patron(client, venue_id):
    session_id, _, joined = _joined(client, venue_id)
    ban_id = _ban(client, session_id, joined["patron_id"]).json()["ban_id"]
    client.delete(f"/venues/{venue_id}/bans/{ban_id}")
    patrons = client.get(f"/sessions/{session_id}/patrons").json()
    assert [p["patron_id"] for p in patrons] == [joined["patron_id"]]

def test_expired_ban_reconnects_on_request(client, db, venue_id):
    session_id, _, joined = _joined(client, venue_id)
    ban_id = _ban(client, session_id, joined["patron_id"], minutes=60).json()["ban_id"]
    moderation.lift_ban(db, ban_id)  # same as the hour running out
    assert client.get(f"/sessions/{session_id}/patrons").json() == []
    assert _request(client, session_id, joined["client_token"]).status_code == 201
    patrons = client.get(f"/sessions/{session_id}/patrons").json()
    assert [p["patron_id"] for p in patrons] == [joined["patron_id"]]
