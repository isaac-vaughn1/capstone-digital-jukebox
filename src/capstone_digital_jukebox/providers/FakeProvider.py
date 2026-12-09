from capstone_digital_jukebox.providers.ProviderInterface import ProviderInterface
from capstone_digital_jukebox.models.Song import Song


class FakeProvider(ProviderInterface):
    def __init__(self):
        self.songs = []
        for i in range(5):
            self.songs.append(Song(
                song_id=f"fake-{i}",
                title=f"Fake Song {i}",
                artist=f"Fake Artist {i % 2}",
                album=f"Fake Album {i}",
                duration_seconds=180 + i,
                is_explicit=i % 2 == 0,
                genres=["fake genre"]
            ))

    def get_song(self, song_id: str) -> Song | None:
        # Return a fake song for testing purposes
        for song in self.songs:
            if song.song_id == song_id:
                return song
        return None

    def genre_exists(self, genre: str) -> bool:
        return any(genre in song.genres for song in self.songs)

    def search(self, query: str):
        # Return a list of fake songs for testing purposes
        query = query.strip().lower()
        if not query:
            return []
        return [song for song in self.songs if query.lower() in song.title.lower() or query.lower() in song.artist.lower()]
