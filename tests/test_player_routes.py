import pytest
from spotipy.oauth2 import SpotifyOauthError
from capstone_digital_jukebox import spotify
from capstone_digital_jukebox.auth import make_token
from capstone_digital_jukebox.queries import accounts


@pytest.fixture
def fake_spotify(monkeypatch):
    # stand-in for the venue's Spotify login
    state = {"connected": True, "logins": []}

    def get_frontend_token():
        if not state["connected"]:
            raise spotify.SpotifyNotConnectedError()
        return "access-123"

    class Client:
        def current_user(self):
            return {"id": "marco", "display_name": "Marco"}

    monkeypatch.setattr(spotify, "get_frontend_token", get_frontend_token)
    monkeypatch.setattr(spotify, "is_connected", lambda: state["connected"])
    monkeypatch.setattr(spotify, "get_client", lambda: Client())
    monkeypatch.setattr(spotify, "get_login_url", lambda s: f"https://accounts.spotify.com/authorize?state={s}")
    monkeypatch.setattr(spotify, "finish_login", lambda code: state["logins"].append(code))
    return state


def _other_owner(client, db):
    # log the client in as the owner of a different venue
    owner_id, _ = accounts.create_owner_with_venue(db, "other", "other@test.com", "x", "Other Bar")
    client.headers["Authorization"] = f"Bearer {make_token(owner_id)}"


# ---------- player device ----------

def test_player_starts_offline(client, venue_id):
    response = client.get(f"/venues/{venue_id}/player")
    assert response.status_code == 200
    assert response.json() == {"online": False}

def test_register_device_puts_player_online(client, venue_id):
    response = client.put(f"/venues/{venue_id}/player/device", json={"device_id": "dev-1"})
    assert response.status_code == 200
    assert client.get(f"/venues/{venue_id}/player").json() == {"online": True}

def test_registering_again_replaces_the_device(client, venue_id, db):
    client.put(f"/venues/{venue_id}/player/device", json={"device_id": "dev-1"})
    client.put(f"/venues/{venue_id}/player/device", json={"device_id": "dev-2"})
    rows = db.execute("select spotify_device_id from devices where venue_id = ?", (venue_id,)).fetchall()
    assert [row[0] for row in rows] == ["dev-2"]

def test_player_goes_offline(client, venue_id):
    client.put(f"/venues/{venue_id}/player/device", json={"device_id": "dev-1"})
    response = client.delete(f"/venues/{venue_id}/player/device")
    assert response.json() == {"online": False}
    assert client.get(f"/venues/{venue_id}/player").json() == {"online": False}

def test_device_id_is_required(client, venue_id):
    response = client.put(f"/venues/{venue_id}/player/device", json={"device_id": ""})
    assert response.status_code == 422

def test_unknown_venue_device_is_404(client, venue_id):
    response = client.put("/venues/999/player/device", json={"device_id": "dev-1"})
    assert response.status_code == 404

def test_only_the_venue_owner_manages_its_player(client, venue_id, db):
    _other_owner(client, db)
    assert client.get(f"/venues/{venue_id}/player").status_code == 403
    assert client.put(f"/venues/{venue_id}/player/device", json={"device_id": "x"}).status_code == 403

def test_guests_cant_see_the_player(client, venue_id):
    client.headers.pop("Authorization")
    assert client.get(f"/venues/{venue_id}/player").status_code == 401


# ---------- player token ----------

def test_player_token(client, venue_id, fake_spotify):
    response = client.get(f"/venues/{venue_id}/player/token")
    assert response.status_code == 200
    assert response.json() == {"access_token": "access-123"}

def test_player_token_needs_spotify_connected(client, venue_id, fake_spotify):
    fake_spotify["connected"] = False
    response = client.get(f"/venues/{venue_id}/player/token")
    assert response.status_code == 409
    assert response.json()["detail"] == "Connect Spotify on the venue dashboard first"

def test_player_token_is_only_for_the_venue_owner(client, venue_id, db, fake_spotify):
    _other_owner(client, db)
    assert client.get(f"/venues/{venue_id}/player/token").status_code == 403


# ---------- spotify login ----------

def test_status_connected(client, venue_id, fake_spotify):
    assert client.get("/spotify/status").json() == {"connected": True, "account": "Marco"}

def test_status_not_connected(client, venue_id, fake_spotify):
    fake_spotify["connected"] = False
    assert client.get("/spotify/status").json() == {"connected": False, "account": None}

def test_status_needs_owner(client, fake_spotify):
    assert client.get("/spotify/status").status_code == 401

def _state(client):
    url = client.get("/spotify/login-url").json()["url"]
    return url.split("state=")[1]

def test_login_then_callback_connects(client, venue_id, fake_spotify):
    response = client.get(f"/spotify/callback?state={_state(client)}&code=abc")
    assert response.status_code == 200
    assert "connected" in response.text
    assert fake_spotify["logins"] == ["abc"]

def test_callback_needs_a_state_we_made(client, venue_id, fake_spotify):
    response = client.get("/spotify/callback?state=made-up&code=abc")
    assert response.status_code == 400
    assert fake_spotify["logins"] == []

def test_callback_state_only_works_once(client, venue_id, fake_spotify):
    state = _state(client)
    client.get(f"/spotify/callback?state={state}&code=abc")
    assert client.get(f"/spotify/callback?state={state}&code=abc").status_code == 400

def test_callback_when_user_cancels(client, venue_id, fake_spotify):
    response = client.get(f"/spotify/callback?state={_state(client)}&error=access_denied")
    assert response.status_code == 400
    assert fake_spotify["logins"] == []

def test_callback_when_spotify_rejects_the_code(client, venue_id, fake_spotify, monkeypatch):
    def reject(code):
        raise SpotifyOauthError("bad code")
    monkeypatch.setattr(spotify, "finish_login", reject)
    assert client.get(f"/spotify/callback?state={_state(client)}&code=abc").status_code == 400
