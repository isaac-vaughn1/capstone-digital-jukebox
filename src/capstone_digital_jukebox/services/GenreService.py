from pathlib import Path
from capstone_digital_jukebox.providers.ProviderInterface import ProviderInterface

GENRES_PATH = Path(__file__).resolve().parents[1] / "data" / "genres.txt"
MAX_RESULTS = 20


def load_genres(path: Path = GENRES_PATH) -> list[str]:
    """The genre list, skipping blank lines and # comments"""
    lines = path.read_text(encoding="utf-8").splitlines()
    return [line.strip().lower() for line in lines if line.strip() and not line.startswith("#")]


def clean_genre(name: str) -> str:
    """Lowercase with single spaces, the way genres are saved"""
    return " ".join(name.lower().split())


class GenreService:
    """Finds genre names for the settings page. Spotify has no genre list, so we keep our own"""

    def __init__(self, genres: list[str], music_provider: ProviderInterface):
        self.genres = genres
        self.music_provider = music_provider

    def search(self, text: str) -> list[str]:
        """Listed genres containing the text, ones starting with it first ("indie" -> "indie pop", ...)"""
        text = clean_genre(text)
        if not text:
            return []
        matches = [genre for genre in self.genres if text in genre]
        matches.sort(key=lambda genre: (not genre.startswith(text), genre))
        return matches[:MAX_RESULTS]

    def check(self, name: str) -> tuple[str, bool]:
        """The cleaned up name, and whether Spotify knows it. Listed genres don't need asking"""
        name = clean_genre(name)
        if name in self.genres:
            return name, True
        return name, self.music_provider.genre_exists(name)
