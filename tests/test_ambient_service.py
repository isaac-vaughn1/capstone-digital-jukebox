import time
import pytest
from capstone_digital_jukebox.models.Song import Song
from capstone_digital_jukebox.models.Venue import VenueNotFoundError
from capstone_digital_jukebox.models.VenueSettings import VenueSettings
from capstone_digital_jukebox.repositories.AmbientRepository import InMemoryAmbientRepository
from capstone_digital_jukebox.services.AmbientService import AmbientService, PlaylistNotFoundError, MAX_GENERATED_SONGS

VENUE = 1
NOW = time.time()
PLAYLISTS = [{"id": "pl-1", "name": "Chill", "total_tracks": 20}, {"id": "pl-2", "name": "Rock", "total_tracks": 9}]


class _Settings:
    def __init__(self, **fields):
        self.settings = VenueSettings(VENUE, **fields)

    def get(self, venue_id):
        return self.settings if venue_id == VENUE else None


class _Catalog:
    # search results per genre, and a log of searches
    def __init__(self, by_genre):
        self.by_genre = by_genre
        self.searches = []

    def search(self, query):
        self.searches.append(query)
        genre = query.split('"')[1]
        return [Song(song_id, song_id, "artist", 180, is_explicit=song_id.startswith("x"))
                for song_id in self.by_genre.get(genre, [])]


def _service(catalog=None, history=(), playlist_songs=lambda playlist_id: [], **settings):
    repo = InMemoryAmbientRepository()
    repo.played[VENUE] = list(history)
    return AmbientService(repo, _Settings(**settings), catalog or _Catalog({}), lambda: PLAYLISTS,
                          playlist_songs), repo


def _tracks(*song_ids):
    # what spotify.get_playlist_songs gives back
    return lambda playlist_id: [{"song_id": song_id, "uri": f"spotify:track:{song_id}"} for song_id in song_ids]


# ---------- choosing a playlist ----------

def test_no_playlist_at_first():
    service, _ = _service()
    assert service.get_playlist(VENUE) is None

def test_pick_a_playlist():
    service, _ = _service()
    assert service.set_playlist(VENUE, "pl-2") == {"spotify_playlist_id": "pl-2", "name": "Rock"}
    assert service.get_playlist(VENUE)["name"] == "Rock"

def test_playlist_must_be_on_the_account():
    service, _ = _service()
    with pytest.raises(PlaylistNotFoundError):
        service.set_playlist(VENUE, "someone-elses")

def test_clear_the_playlist():
    service, _ = _service()
    service.set_playlist(VENUE, "pl-1")
    assert service.set_playlist(VENUE, None) is None
    assert service.get_playlist(VENUE) is None

def test_unknown_venue():
    service, _ = _service()
    with pytest.raises(VenueNotFoundError):
        service.get_playlist(2)


# ---------- what plays ----------

def test_playlist_wins():
    service, _ = _service(history=["h1"], allowed_genres=["rock"])
    service.set_playlist(VENUE, "pl-1")
    ambient = service.pick(VENUE)
    assert ambient.spotify_playlist_id == "pl-1"
    assert ambient.song_ids == []

def test_generated_from_genres():
    catalog = _Catalog({"rock": ["r1", "r2"], "pop": ["p1"]})
    service, _ = _service(catalog, allowed_genres=["pop", "rock"])
    assert sorted(service.pick(VENUE).song_ids) == ["p1", "r1", "r2"]
    assert catalog.searches == ['genre:"pop"', 'genre:"rock"']

def test_generated_from_history():
    service, _ = _service(history=["h1", "h2"])
    assert sorted(service.pick(VENUE).song_ids) == ["h1", "h2"]

def test_generated_from_both_without_repeats():
    service, _ = _service(_Catalog({"rock": ["r1", "h1"]}), history=["h1", "h2"], allowed_genres=["rock"])
    assert sorted(service.pick(VENUE).song_ids) == ["h1", "h2", "r1"]

def test_explicit_genre_songs_left_out_when_not_allowed():
    service, _ = _service(_Catalog({"rock": ["r1", "x-explicit"]}), allowed_genres=["rock"], explicit_allowed=False)
    assert service.pick(VENUE).song_ids == ["r1"]

def test_nothing_to_generate_from():
    service, _ = _service()
    assert service.pick(VENUE) is None

def test_generated_list_is_capped():
    service, _ = _service(history=[f"h{i}" for i in range(MAX_GENERATED_SONGS + 20)])
    assert len(service.pick(VENUE).song_ids) == MAX_GENERATED_SONGS


# ---------- playlist songs in a fresh order ----------

def test_playlist_songs_are_shuffled_from_the_playlist():
    service, _ = _service(playlist_songs=_tracks("a", "b", "c"))
    service.set_playlist(VENUE, "pl-1")
    ambient = service.pick(VENUE)
    assert ambient.spotify_playlist_id is None
    assert sorted(ambient.song_ids) == ["a", "b", "c"]
    assert ambient.started_over is False

def test_playlist_songs_already_played_are_left_out():
    service, _ = _service(playlist_songs=_tracks("a", "b", "c"))
    service.set_playlist(VENUE, "pl-1")
    assert service.pick(VENUE, already_played={"a": NOW, "c": NOW}).song_ids == ["b"]

def test_playlist_starts_over_once_everything_played():
    service, _ = _service(playlist_songs=_tracks("a", "b"))
    service.set_playlist(VENUE, "pl-1")
    ambient = service.pick(VENUE, already_played={"a": NOW, "b": NOW})
    assert sorted(ambient.song_ids) == ["a", "b"]
    assert ambient.started_over is True

def test_playlist_podcast_episodes_are_skipped():
    songs = lambda playlist_id: [{"song_id": "a", "uri": "spotify:track:a"}, {"song_id": "e", "uri": "spotify:episode:e"}]
    service, _ = _service(playlist_songs=songs)
    service.set_playlist(VENUE, "pl-1")
    assert service.pick(VENUE).song_ids == ["a"]

def test_unreadable_playlist_is_played_by_spotify():
    def broken(playlist_id):
        raise RuntimeError("spotify is down")
    service, _ = _service(playlist_songs=broken)
    service.set_playlist(VENUE, "pl-1")
    assert service.pick(VENUE).spotify_playlist_id == "pl-1"

def test_generated_songs_already_played_are_left_out():
    service, _ = _service(history=["h1", "h2"])
    assert service.pick(VENUE, already_played={"h1": NOW}).song_ids == ["h2"]

def test_generated_music_goes_quiet_instead_of_looping():
    # the bug: one song in the history, no playlist or genres, and it played over and over
    service, _ = _service(history=["you-may-die"])
    assert service.pick(VENUE).song_ids == ["you-may-die"]
    assert service.pick(VENUE, already_played={"you-may-die": NOW}) is None

def test_generated_song_comes_back_after_the_cooldown():
    service, _ = _service(history=["h1"], repeat_cooldown_minutes=60)
    assert service.pick(VENUE, already_played={"h1": NOW - 61 * 60}).song_ids == ["h1"]
    assert service.pick(VENUE, already_played={"h1": NOW - 59 * 60}) is None
