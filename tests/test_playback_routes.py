import pytest
from capstone_digital_jukebox import dependencies


@pytest.fixture
def player():
    # the FakePlayer the app uses when MUSIC_PROVIDER isn't spotify
    dependencies.music_player.commands.clear()
    dependencies.music_player.broken = False
    # session IDs start at 1 in every test, so forget pauses and ambient timers from the last one
    dependencies.playback_state.paused_sessions.clear()
    dependencies.playback_state.ambient_wait_until.clear()
    dependencies.playback_state.request_started.clear()
    yield dependencies.music_player
    dependencies.music_player.broken = False


@pytest.fixture
def session_id(client, venue_id, player):
    # a running session with two requests and the player online
    session_id = client.post(f"/venues/{venue_id}/session").json()["session_id"]
    for song_id in ("fake-1", "fake-2"):
        client.post(f"/sessions/{session_id}/queue", json={"song_id": song_id})
    client.put(f"/venues/{venue_id}/player/device", json={"device_id": "dev"})
    return session_id


def _sync(client, venue_id, playing=False, ended=None):
    return client.post(f"/venues/{venue_id}/player/sync", json={"playing": playing, "ended_song_id": ended})


def test_sync_starts_the_queue(client, venue_id, session_id, player):
    response = _sync(client, venue_id)
    assert response.status_code == 200
    assert response.json()["song"]["song_id"] == "fake-1"
    assert response.json()["status"] == "playing"
    assert player.commands == [("play", "fake-1", "dev")]

def test_playing_song_leaves_the_waiting_list(client, venue_id, session_id):
    _sync(client, venue_id)
    waiting = client.get(f"/sessions/{session_id}/queue").json()
    assert [item["song"]["song_id"] for item in waiting] == ["fake-2"]
    assert waiting[0]["position"] == 1

def test_now_playing_is_public(client, venue_id, session_id):
    _sync(client, venue_id)
    client.headers.pop("Authorization")
    response = client.get(f"/sessions/{session_id}/now-playing")
    assert response.status_code == 200
    assert response.json()["song"]["song_id"] == "fake-1"

def test_now_playing_when_nothing_is(client, venue_id, session_id):
    assert client.get(f"/sessions/{session_id}/now-playing").json() is None

def test_now_playing_unknown_session(client):
    assert client.get("/sessions/999/now-playing").status_code == 404

def test_song_end_moves_on(client, venue_id, session_id, player):
    _sync(client, venue_id)
    response = _sync(client, venue_id, ended="fake-1")
    assert response.json()["song"]["song_id"] == "fake-2"
    assert player.commands[-1] == ("play", "fake-2", "dev")

def test_sync_with_player_closed(client, venue_id, session_id):
    client.delete(f"/venues/{venue_id}/player/device")
    response = _sync(client, venue_id)
    assert response.status_code == 409
    assert "player isn't open" in response.json()["detail"]

def test_sync_with_no_session(client, venue_id, player):
    response = _sync(client, venue_id)
    assert response.status_code == 200
    assert response.json() is None

def test_skip(client, venue_id, session_id, player):
    _sync(client, venue_id)
    response = client.post(f"/sessions/{session_id}/player/skip")
    assert response.status_code == 200
    assert response.json()["song"]["song_id"] == "fake-2"

def test_skip_during_ambient_plays_the_first_request(client, venue_id, session_id, player):
    response = client.post(f"/sessions/{session_id}/player/skip")
    assert response.status_code == 200
    assert response.json()["song"]["song_id"] == "fake-1"

def test_skip_with_no_requests_skips_the_ambient_song(client, venue_id, player):
    session_id = client.post(f"/venues/{venue_id}/session").json()["session_id"]
    client.put(f"/venues/{venue_id}/player/device", json={"device_id": "dev"})
    response = client.post(f"/sessions/{session_id}/player/skip")
    assert response.status_code == 200
    assert response.json() is None
    assert player.commands == [("next_track", "dev")]

def test_pause_and_resume(client, venue_id, session_id, player):
    assert client.post(f"/sessions/{session_id}/player/pause").json() == {"paused": True}
    assert client.post(f"/sessions/{session_id}/player/resume").json() == {"paused": False}
    assert player.commands == [("pause", "dev"), ("resume", "dev")]

def test_skipped_song_shows_in_my_requests(client, venue_id, player):
    # a patron's request that gets skipped shows up as skipped for them
    session = client.post(f"/venues/{venue_id}/session").json()
    owner = client.headers.pop("Authorization")
    joined = client.post(f"/join/{session['qr_code']}").json()
    client.post(f"/sessions/{session['session_id']}/queue",
                json={"song_id": "fake-1", "client_token": joined["client_token"]})
    client.headers["Authorization"] = owner
    client.put(f"/venues/{venue_id}/player/device", json={"device_id": "dev"})
    _sync(client, venue_id)
    client.post(f"/sessions/{session['session_id']}/player/skip")

    mine = client.get(f"/sessions/{session['session_id']}/my-requests",
                      params={"client_token": joined["client_token"]}).json()
    assert mine[0]["status"] == "skipped"

def test_patrons_cant_control_the_player(client, venue_id, session_id):
    client.headers.pop("Authorization")
    assert client.post(f"/sessions/{session_id}/player/skip").status_code == 401
    assert client.post(f"/sessions/{session_id}/player/pause").status_code == 401
    assert _sync(client, venue_id).status_code == 401

def test_ending_the_session_pauses_the_player(client, venue_id, session_id, player):
    _sync(client, venue_id)
    client.post(f"/sessions/{session_id}/end")
    assert player.commands[-1] == ("pause", "dev")

def test_ending_the_session_without_a_player_still_works(client, venue_id, player):
    session_id = client.post(f"/venues/{venue_id}/session").json()["session_id"]
    assert client.post(f"/sessions/{session_id}/end").status_code == 200


# ---------- ambient music ----------

@pytest.fixture
def playlists(monkeypatch):
    # the venue's Spotify playlists
    monkeypatch.setattr(dependencies, "list_spotify_playlists", lambda: [{"id": "pl-1", "name": "Chill", "total_tracks": 20}])

def test_list_playlists(client, venue_id, playlists):
    response = client.get(f"/venues/{venue_id}/spotify/playlists")
    assert response.status_code == 200
    assert response.json() == [{"id": "pl-1", "name": "Chill", "total_tracks": 20}]

def test_no_ambient_playlist_at_first(client, venue_id):
    assert client.get(f"/venues/{venue_id}/ambient").json() == {"spotify_playlist_id": None, "name": None}

def test_set_and_clear_ambient_playlist(client, venue_id, playlists):
    response = client.put(f"/venues/{venue_id}/ambient", json={"spotify_playlist_id": "pl-1"})
    assert response.json() == {"spotify_playlist_id": "pl-1", "name": "Chill"}
    assert client.get(f"/venues/{venue_id}/ambient").json()["name"] == "Chill"

    response = client.put(f"/venues/{venue_id}/ambient", json={"spotify_playlist_id": None})
    assert response.json() == {"spotify_playlist_id": None, "name": None}

def test_ambient_playlist_must_be_the_venues(client, venue_id, playlists):
    response = client.put(f"/venues/{venue_id}/ambient", json={"spotify_playlist_id": "someone-elses"})
    assert response.status_code == 404

def test_ambient_playlist_unknown_venue(client, venue_id):
    assert client.get("/venues/999/ambient").status_code == 404

def test_ambient_needs_the_owner(client, venue_id):
    client.headers.pop("Authorization")
    assert client.get(f"/venues/{venue_id}/ambient").status_code == 401

def test_quiet_player_plays_the_ambient_playlist(client, venue_id, player, playlists):
    client.post(f"/venues/{venue_id}/session")
    client.put(f"/venues/{venue_id}/player/device", json={"device_id": "dev"})
    client.put(f"/venues/{venue_id}/ambient", json={"spotify_playlist_id": "pl-1"})
    assert _sync(client, venue_id).json() is None
    assert player.commands == [("play_playlist", "pl-1", "dev")]

def test_ambient_generated_from_venue_history(client, venue_id, player, db):
    # a song that played at the venue more than an hour ago comes back as ambient music
    first = client.post(f"/venues/{venue_id}/session").json()["session_id"]
    client.post(f"/sessions/{first}/queue", json={"song_id": "fake-1"})
    client.put(f"/venues/{venue_id}/player/device", json={"device_id": "dev"})
    _sync(client, venue_id)
    _sync(client, venue_id, ended="fake-1")
    db.execute("update queue_items set played_at = datetime('now', '-2 hours')")
    client.post(f"/sessions/{first}/end")
    player.commands.clear()

    client.post(f"/venues/{venue_id}/session")
    _sync(client, venue_id)
    assert player.commands == [("play_songs", ("fake-1",), "dev")]

def test_now_playing_during_ambient_music(client, venue_id, player):
    session_id = client.post(f"/venues/{venue_id}/session").json()["session_id"]
    client.put(f"/venues/{venue_id}/player/device", json={"device_id": "dev"})
    track = {"song_id": "amb-1", "title": "Dreams", "artist": "Fleetwood Mac", "album": "Rumours",
             "album_art_url": None, "duration_seconds": 257}
    client.post(f"/venues/{venue_id}/player/sync", json={"playing": True, "track": track})

    now = client.get(f"/sessions/{session_id}/now-playing").json()
    assert now["source"] == "ambient"
    assert now["song"]["title"] == "Dreams"
    assert now["paused"] is False
    assert now["requested_by"] is None

def test_now_playing_request_has_source(client, venue_id, session_id):
    _sync(client, venue_id)
    now = client.get(f"/sessions/{session_id}/now-playing").json()
    assert now["source"] == "request"
    assert now["item_id"] is not None
