import pytest
from capstone_digital_jukebox import dependencies
from capstone_digital_jukebox.providers.FakeProvider import FakeProvider
from capstone_digital_jukebox.providers.ProviderInterface import MusicUnavailableError
from capstone_digital_jukebox.services.GenreService import GenreService, load_genres, clean_genre

GENRES = ["indie mexicano", "indie pop", "indie rock", "pop", "dance pop", "rock"]


class _Catalog(FakeProvider):
    # a catalog that knows a few genres that aren't on the list, and counts how often it's asked
    def __init__(self, known=("shoegaze revival",)):
        super().__init__()
        self.known = known
        self.asked = []

    def genre_exists(self, genre):
        self.asked.append(genre)
        return genre in self.known


# ---------- the list ----------

def test_genre_list_loads():
    genres = load_genres()
    assert len(genres) > 100
    assert "indie mexicano" in genres
    assert all(genre == clean_genre(genre) for genre in genres)
    assert len(genres) == len(set(genres))

def test_genre_list_skips_comments_and_blanks(tmp_path):
    path = tmp_path / "genres.txt"
    path.write_text("# a comment\n\nIndie Pop\n  rock  \n", encoding="utf-8")
    assert load_genres(path) == ["indie pop", "rock"]


# ---------- search ----------

def test_search_finds_every_genre_containing_the_text():
    assert GenreService(GENRES, _Catalog()).search("indie") == ["indie mexicano", "indie pop", "indie rock"]

def test_search_puts_genres_starting_with_the_text_first():
    assert GenreService(GENRES, _Catalog()).search("pop") == ["pop", "dance pop", "indie pop"]

def test_search_ignores_case_and_spaces():
    assert GenreService(GENRES, _Catalog()).search("  INDIE   pop ") == ["indie pop"]

def test_blank_search():
    assert GenreService(GENRES, _Catalog()).search("   ") == []

def test_search_is_capped():
    genres = [f"rock {i:03}" for i in range(50)]
    assert len(GenreService(genres, _Catalog()).search("rock")) == 20


# ---------- check ----------

def test_listed_genre_doesnt_ask_spotify():
    catalog = _Catalog()
    assert GenreService(GENRES, catalog).check("Indie Pop") == ("indie pop", True)
    assert catalog.asked == []

def test_unlisted_genre_spotify_knows():
    assert GenreService(GENRES, _Catalog()).check("Shoegaze  Revival") == ("shoegaze revival", True)

def test_made_up_genre():
    assert GenreService(GENRES, _Catalog()).check("not a genre") == ("not a genre", False)


# ---------- routes ----------

def test_search_route(client, venue_id):
    response = client.get("/genres", params={"q": "indie"})
    assert response.status_code == 200
    assert "indie mexicano" in response.json()
    assert all("indie" in genre for genre in response.json())

def test_check_route_listed(client, venue_id):
    assert client.get("/genres/check", params={"name": "Indie Rock"}).json() == {"name": "indie rock", "exists": True}

def test_check_route_unlisted(client, venue_id):
    # the fake catalog's songs are all "fake genre"
    assert client.get("/genres/check", params={"name": "fake genre"}).json() == {"name": "fake genre", "exists": True}
    assert client.get("/genres/check", params={"name": "nope"}).json() == {"name": "nope", "exists": False}

def test_check_route_needs_a_name(client, venue_id):
    assert client.get("/genres/check").status_code == 422

def test_check_route_when_spotify_is_down(client, venue_id, monkeypatch):
    def down(genre):
        raise MusicUnavailableError("Music search isn't available right now, try again in a minute")
    monkeypatch.setattr(dependencies.music_provider, "genre_exists", down)
    assert client.get("/genres/check", params={"name": "nope"}).status_code == 503

def test_genres_need_an_owner(client):
    assert client.get("/genres", params={"q": "indie"}).status_code == 401
