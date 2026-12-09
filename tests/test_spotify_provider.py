import pytest
from capstone_digital_jukebox.providers.SpotifyProvider import SpotifyProvider
from capstone_digital_jukebox.spotify import song_catalog
from capstone_digital_jukebox.models.VenueSettings import VenueSettings
from capstone_digital_jukebox.repositories.QueueRepository import InMemoryQueueRepository
from capstone_digital_jukebox.repositories.SessionRepository import InMemorySessionRepository
from capstone_digital_jukebox.services.QueueService import QueueService
from capstone_digital_jukebox.services.SessionService import SessionService


def _found(song_id, title="Locked Out of Heaven", artist="Bruno Mars", explicit=False):
    # the shape song_catalog.search / get_track give back
    return {"song_id": song_id, "uri": f"spotify:track:{song_id}", "title": title, "artist": artist,
            "primary_artist": artist.split(", ")[0], "primary_artist_id": "artist-1", "album": "Unorthodox",
            "duration_ms": 233478, "explicit_flag": explicit, "album_art_url": "https://img/cover.jpg"}


@pytest.fixture
def calls(monkeypatch):
    # fake spotify, and a log of what got asked
    log = {"search": [], "get_track": [], "has_genre": []}
    results = [_found("a1"), _found("a2", title="LOCKED OUT OF HEAVEN"), _found("b1", title="Grenade", explicit=True)]

    def search(query):
        log["search"].append(query)
        return results if query.strip() else []

    def get_track(track_id):
        log["get_track"].append(track_id)
        return _found(track_id, title="Treasure") if track_id == "t1" else None

    def has_genre(title, artist, genre):
        log["has_genre"].append((title, artist, genre))
        return genre == "pop"

    monkeypatch.setattr(song_catalog, "search", search)
    monkeypatch.setattr(song_catalog, "get_track", get_track)
    monkeypatch.setattr(song_catalog, "has_genre", has_genre)
    return log


def test_search_maps_spotify_fields_to_songs(calls):
    songs = SpotifyProvider().search("locked out")
    song = songs[0]
    assert song.song_id == "a1"
    assert song.duration_seconds == 233
    assert song.is_explicit is False
    assert song.album == "Unorthodox"
    assert song.album_art_url == "https://img/cover.jpg"
    assert song.genres == []
    assert songs[1].is_explicit is True


def test_search_collapses_versions_of_the_same_song(calls):
    songs = SpotifyProvider().search("locked out")
    assert [song.song_id for song in songs] == ["a1", "b1"]


def test_blank_search_returns_empty_list(calls):
    assert SpotifyProvider().search("   ") == []


def test_get_song_uses_search_results_without_calling_spotify(calls):
    provider = SpotifyProvider()
    provider.search("locked out")
    assert provider.get_song("b1").title == "Grenade"
    assert calls["get_track"] == []


def test_get_song_looks_up_unseen_tracks_once(calls):
    provider = SpotifyProvider()
    assert provider.get_song("t1").title == "Treasure"
    assert provider.get_song("t1").title == "Treasure"
    assert calls["get_track"] == ["t1"]


def test_get_song_not_found(calls):
    assert SpotifyProvider().get_song("nope") is None


def test_tag_genres_checks_each_genre_once(calls):
    provider = SpotifyProvider()
    song = provider.search("locked out")[0]
    assert provider.tag_genres(song, ["pop", "rock"]) == ["pop"]
    assert provider.tag_genres(song, ["pop", "rock"]) == ["pop"]
    assert calls["has_genre"] == [("Locked Out of Heaven", "Bruno Mars", "pop"),
                                  ("Locked Out of Heaven", "Bruno Mars", "rock")]


def test_tag_genres_uses_the_main_artist(calls, monkeypatch):
    monkeypatch.setattr(song_catalog, "search", lambda query: [_found("c1", title="Locked Away",
                                                                      artist="R. City, Adam Levine")])
    provider = SpotifyProvider()
    provider.tag_genres(provider.search("locked away")[0], ["pop"])
    assert calls["has_genre"] == [("Locked Away", "R. City", "pop")]


class _Settings:
    # just enough of a settings repo for QueueService
    def __init__(self, allowed_genres):
        self.allowed_genres = allowed_genres

    def get(self, venue_id):
        return VenueSettings(venue_id, allowed_genres=self.allowed_genres)

    def request_facts(self, session_id, song):
        return None


def _queue_service(provider, allowed_genres):
    session_repo = InMemorySessionRepository()
    session = SessionService(session_repo).start_session(1)
    service = QueueService(InMemoryQueueRepository(), session_repo, provider, settings_repo=_Settings(allowed_genres))
    return service, session.session_id


def test_patron_request_gets_tagged_with_venue_genres(calls, monkeypatch):
    provider = SpotifyProvider()
    provider.search("locked out")
    service, session_id = _queue_service(provider, ["pop", "rock"])
    monkeypatch.setattr(service, "_patron_id", lambda session, token, required: 7)

    item = service.add_to_queue(session_id, "a1", "browser-token")
    assert item.song.genres == ["pop"]


def test_no_genre_checks_when_every_genre_is_allowed(calls, monkeypatch):
    provider = SpotifyProvider()
    provider.search("locked out")
    service, session_id = _queue_service(provider, [])
    monkeypatch.setattr(service, "_patron_id", lambda session, token, required: 7)

    service.add_to_queue(session_id, "a1", "browser-token")
    assert calls["has_genre"] == []


def test_owner_adds_skip_genre_checks(calls):
    provider = SpotifyProvider()
    provider.search("locked out")
    service, session_id = _queue_service(provider, ["pop"])

    service.add_to_queue(session_id, "a1")
    assert calls["has_genre"] == []


# ---------- when Spotify isn't there ----------

from spotipy.exceptions import SpotifyException
from capstone_digital_jukebox.providers.ProviderInterface import MusicUnavailableError
from capstone_digital_jukebox.providers import SpotifyProvider as provider_module
from capstone_digital_jukebox.spotify.client import SpotifyNotConnectedError


def _fails_with(error):
    def call(*args):
        raise error
    return call

def test_spotify_errors_become_music_unavailable(calls, monkeypatch):
    monkeypatch.setattr(song_catalog, "search", _fails_with(SpotifyException(503, -1, "down")))
    with pytest.raises(MusicUnavailableError):
        SpotifyProvider().search("locked out")

def test_not_logged_in_becomes_music_unavailable(calls, monkeypatch):
    monkeypatch.setattr(song_catalog, "get_track", _fails_with(SpotifyNotConnectedError()))
    with pytest.raises(MusicUnavailableError, match="hasn't connected Spotify"):
        SpotifyProvider().get_song("t1")

def test_same_search_is_answered_from_the_cache(calls):
    provider = SpotifyProvider()
    provider.search("locked out")
    provider.search("Locked  Out ")
    assert calls["search"] == ["locked out"]

def test_search_cache_runs_out(calls, monkeypatch):
    provider = SpotifyProvider()
    provider.search("locked out")
    monkeypatch.setattr(provider_module, "SEARCH_CACHE_SECONDS", 0)
    provider.search("locked out")
    assert len(calls["search"]) == 2

def test_genre_exists_asks_spotify_once(calls, monkeypatch):
    asked = []
    monkeypatch.setattr(song_catalog, "search", lambda query, limit=10: asked.append((query, limit)) or ["a hit"])
    provider = SpotifyProvider()
    assert provider.genre_exists("indie mexicano") is True
    assert provider.genre_exists("indie mexicano") is True
    assert asked == [('genre:"indie mexicano"', 1)]

def test_genre_without_songs(calls, monkeypatch):
    monkeypatch.setattr(song_catalog, "search", lambda query, limit=10: [])
    assert SpotifyProvider().genre_exists("not a genre") is False
