from capstone_digital_jukebox.auth import make_token
from capstone_digital_jukebox.models.Session import JOIN_CODE_LETTERS
from capstone_digital_jukebox.queries import accounts


def _start(client, venue_id):
    # Start a session as the owner and give back its id and join code
    data = client.post(f"/venues/{venue_id}/session").json()
    return data["session_id"], data["qr_code"]


def _join(client, code, **body):
    # Join like a guest's phone would, without the owner's login
    owner_auth = client.headers.pop("Authorization", None)
    response = client.post(f"/join/{code}", json=body or None)
    if owner_auth:
        client.headers["Authorization"] = owner_auth
    return response


def test_join_code_is_short(client, venue_id):
    _, code = _start(client, venue_id)
    assert len(code) == 6
    assert set(code) <= set(JOIN_CODE_LETTERS)

def test_join_with_code(client, venue_id):
    session_id, code = _start(client, venue_id)
    response = _join(client, code)
    assert response.status_code == 200
    data = response.json()
    assert data["session_id"] == session_id
    assert data["venue_name"] == "Test Bar"
    assert data["display_name"] == f"Guest #{data['patron_id']}"
    assert data["client_token"]

def test_join_code_ignores_case(client, venue_id):
    _, code = _start(client, venue_id)
    assert _join(client, code.lower()).status_code == 200

def test_joining_again_keeps_same_patron(client, venue_id):
    _, code = _start(client, venue_id)
    first = _join(client, code).json()
    again = _join(client, code, client_token=first["client_token"]).json()
    assert again["patron_id"] == first["patron_id"]

def test_join_unknown_code(client):
    assert _join(client, "ZZZZZZ").status_code == 404

def test_join_ended_session(client, venue_id):
    session_id, code = _start(client, venue_id)
    client.post(f"/sessions/{session_id}/end")
    assert _join(client, code).status_code == 409

def test_logged_in_patron_shows_username(client, db, venue_id):
    _, code = _start(client, venue_id)
    user_id = accounts.create_user(db, "sam", "sam@test.com", "x")
    response = client.post(f"/join/{code}", headers={"Authorization": f"Bearer {make_token(user_id)}"})
    assert response.json()["display_name"] == "sam"

def test_request_is_tagged_with_patron(client, venue_id):
    session_id, code = _start(client, venue_id)
    joined = _join(client, code).json()
    item = client.post(f"/sessions/{session_id}/queue",
                       json={"song_id": "fake-1", "client_token": joined["client_token"]}).json()
    assert item["patron_id"] == joined["patron_id"]
    assert item["requested_by"] == joined["display_name"]

def test_request_with_unknown_token(client, venue_id):
    session_id, _ = _start(client, venue_id)
    response = client.post(f"/sessions/{session_id}/queue",
                           json={"song_id": "fake-1", "client_token": "not-a-real-token"})
    assert response.status_code == 403

def test_venue_request_has_no_patron(client, venue_id):
    session_id, _ = _start(client, venue_id)
    item = client.post(f"/sessions/{session_id}/queue", json={"song_id": "fake-1"}).json()
    assert item["requested_by"] is None

def test_owner_lists_patrons(client, venue_id):
    session_id, code = _start(client, venue_id)
    joined = _join(client, code).json()
    response = client.get(f"/sessions/{session_id}/patrons")
    assert response.status_code == 200
    assert [p["patron_id"] for p in response.json()] == [joined["patron_id"]]

def test_guest_cannot_list_patrons(client, venue_id):
    session_id, _ = _start(client, venue_id)
    del client.headers["Authorization"]
    assert client.get(f"/sessions/{session_id}/patrons").status_code == 401

def test_other_owner_cannot_list_patrons(client, db, venue_id):
    session_id, _ = _start(client, venue_id)
    other_id, _ = accounts.create_owner_with_venue(db, "other", "other@test.com", "x", "Other Bar")
    response = client.get(f"/sessions/{session_id}/patrons",
                          headers={"Authorization": f"Bearer {make_token(other_id)}"})
    assert response.status_code == 403

def test_public_session_hides_join_code(client, venue_id):
    client.post(f"/venues/{venue_id}/session")
    del client.headers["Authorization"]
    assert client.get(f"/venues/{venue_id}/session").json()["qr_code"] is None

def test_owner_sees_join_code(client, venue_id):
    client.post(f"/venues/{venue_id}/session")
    assert client.get(f"/venues/{venue_id}/session").json()["qr_code"]

def test_leave_session(client, venue_id):
    session_id, code = _start(client, venue_id)
    joined = _join(client, code).json()
    response = client.post(f"/sessions/{session_id}/leave", json={"client_token": joined["client_token"]})
    assert response.status_code == 200
    assert client.get(f"/sessions/{session_id}/patrons").json() == []

def test_leave_with_unknown_token(client, venue_id):
    session_id, _ = _start(client, venue_id)
    response = client.post(f"/sessions/{session_id}/leave", json={"client_token": "not-a-real-token"})
    assert response.status_code == 404
    assert response.json()["detail"] == "Patron not found"

def test_leave_unknown_session(client):
    response = client.post("/sessions/9999/leave", json={"client_token": "not-a-real-token"})
    assert response.status_code == 404

def test_rejoin_after_leaving_keeps_patron(client, venue_id):
    session_id, code = _start(client, venue_id)
    joined = _join(client, code).json()
    client.post(f"/sessions/{session_id}/leave", json={"client_token": joined["client_token"]})
    again = _join(client, code, client_token=joined["client_token"]).json()
    assert again["patron_id"] == joined["patron_id"]
    assert [p["patron_id"] for p in client.get(f"/sessions/{session_id}/patrons").json()] == [joined["patron_id"]]


def _my_requests(client, session_id, token):
    return client.get(f"/sessions/{session_id}/my-requests", params={"client_token": token})

def _add(client, session_id, token, song_id):
    return client.post(f"/sessions/{session_id}/queue", json={"song_id": song_id, "client_token": token}).json()


def test_my_requests_lists_only_mine_newest_first(client, venue_id):
    session_id, code = _start(client, venue_id)
    me = _join(client, code).json()
    someone = _join(client, code).json()
    _add(client, session_id, me["client_token"], "fake-1")
    _add(client, session_id, someone["client_token"], "fake-2")
    _add(client, session_id, me["client_token"], "fake-3")
    response = _my_requests(client, session_id, me["client_token"])
    assert response.status_code == 200
    assert [i["song"]["song_id"] for i in response.json()] == ["fake-3", "fake-1"]

def test_my_requests_shows_removed_songs(client, venue_id):
    session_id, code = _start(client, venue_id)
    me = _join(client, code).json()
    item = _add(client, session_id, me["client_token"], "fake-1")
    client.delete(f"/sessions/{session_id}/queue/{item['item_id']}")  # the owner removes it
    mine = _my_requests(client, session_id, me["client_token"]).json()
    assert mine[0]["status"] == "removed"
    assert mine[0]["position"] is None

def test_my_requests_shows_place_in_line(client, venue_id):
    session_id, code = _start(client, venue_id)
    me = _join(client, code).json()
    client.post(f"/sessions/{session_id}/queue", json={"song_id": "fake-2"})  # the venue adds one first
    _add(client, session_id, me["client_token"], "fake-1")
    assert _my_requests(client, session_id, me["client_token"]).json()[0]["position"] == 2

def test_my_requests_unknown_token(client, venue_id):
    session_id, _ = _start(client, venue_id)
    response = _my_requests(client, session_id, "not-a-real-token")
    assert response.status_code == 403
    assert response.json()["detail"] == "Join the session to see your requests"

def test_my_requests_needs_token(client, venue_id):
    session_id, _ = _start(client, venue_id)
    assert client.get(f"/sessions/{session_id}/my-requests").status_code == 422

def test_my_requests_unknown_session(client):
    assert _my_requests(client, 9999, "not-a-real-token").status_code == 404
