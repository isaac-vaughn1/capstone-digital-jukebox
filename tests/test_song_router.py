from fastapi.testclient import TestClient
from capstone_digital_jukebox.main import app

client = TestClient(app)

def test_song_search_success():
    response = client.get("/songs?q=fake")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 5
    for song in data:
        assert "song_id" in song
        assert "title" in song
        assert "artist" in song
        assert "duration_seconds" in song
        assert "is_explicit" in song
        assert "genres" in song

def test_song_search_no_results():
    response = client.get("/songs?q=nonexistent")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 0

def test_song_search_missing_query():
    response = client.get("/songs")
    assert response.status_code == 422
    data = response.json()
    assert data["detail"][0]["loc"] == ["query", "q"]

def test_song_search_blank_query():
    response = client.get("/songs?q=   ")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 0   
    response = client.get("/songs?q=")
    assert response.status_code == 200
    assert response.json() == []

def test_get_song_success():
    response = client.get("/songs/fake-1")
    assert response.status_code == 200
    data = response.json()
    assert data["song_id"] == "fake-1"
    assert data["title"] == "Fake Song 1"
    assert data["artist"] == "Fake Artist 1"
    assert data["genres"] == ["fake genre"]
    assert data["duration_seconds"] == 181
    assert data["is_explicit"] is False     

def test_get_song_not_found():
    response = client.get("/songs/nonexistent")
    assert response.status_code == 404
    data = response.json()
    assert data["detail"] == "Song not found"   

def test_get_song_invalid_id():
    response = client.get("/songs/   ")
    assert response.status_code == 404
    data = response.json()
    assert data["detail"] == "Song not found"


from capstone_digital_jukebox.dependencies import get_music_provider
from capstone_digital_jukebox.providers.FakeProvider import FakeProvider
from capstone_digital_jukebox.providers.ProviderInterface import MusicUnavailableError


class _DownProvider(FakeProvider):
    # a music catalog that can't be reached
    def search(self, query):
        raise MusicUnavailableError("Music search isn't available right now, try again in a minute")

    def get_song(self, song_id):
        raise MusicUnavailableError("Music search isn't available right now, try again in a minute")


def test_search_when_music_is_unavailable():
    app.dependency_overrides[get_music_provider] = lambda: _DownProvider()
    try:
        response = client.get("/songs?q=locked")
        assert response.status_code == 503
        assert response.json()["detail"] == "Music search isn't available right now, try again in a minute"
        assert client.get("/songs/abc").status_code == 503
    finally:
        app.dependency_overrides.pop(get_music_provider)
