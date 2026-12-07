import pytest
from capstone_digital_jukebox.providers.FakeProvider import FakeProvider
from capstone_digital_jukebox.models.Song import Song

def test_get_song():
    provider = FakeProvider()
    song = provider.get_song("fake-1")
    assert isinstance(song, Song)
    assert song.song_id == "fake-1"
    assert song.title == "Fake Song 1"
    assert song.artist == "Fake Artist 1"
    assert song.genres == ["fake genre"]
    assert song.duration_seconds == 181
    assert song.is_explicit is False

def test_get_song_not_found():
    provider = FakeProvider()
    song = provider.get_song("nonexistent")
    assert song is None

def test_search():
    provider = FakeProvider()
    assert len(provider.search("song 3")) == 1
    assert provider.search("song 3")[0].song_id == "fake-3"
    assert len(provider.search("artist 0")) == 3
    assert len(provider.search("FAKE")) == 5
    assert len(provider.search("nonexistent")) == 0

def test_blank_search_returns_empty_list():
    provider = FakeProvider()
    assert provider.search("") == []
    assert provider.search("   ") == []

def test_search_case_insensitive():
    provider = FakeProvider()
    assert len(provider.search("fAkE sOnG 2")) == 1
    assert provider.search("fAkE sOnG 2")[0].song_id == "fake-2"

def test_search_partial_match():
    provider = FakeProvider()
    assert len(provider.search("Fake Song")) == 5
    assert len(provider.search("Fake Artist 1")) == 2
