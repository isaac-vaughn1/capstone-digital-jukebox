import logging
import random
import time
from typing import Callable
from capstone_digital_jukebox.models.Venue import VenueNotFoundError
from capstone_digital_jukebox.providers.ProviderInterface import ProviderInterface
from capstone_digital_jukebox.repositories.AmbientRepository import AmbientRepository
from capstone_digital_jukebox.repositories.SettingsRepository import SettingsRepository

MAX_GENERATED_SONGS = 50


class PlaylistNotFoundError(Exception):
    pass


class Ambient:
    """Either a Spotify playlist or a list of songs to play when nobody has requested anything"""

    def __init__(self, spotify_playlist_id: str | None = None, song_ids: list[str] | None = None,
                 started_over: bool = False):
        self.spotify_playlist_id = spotify_playlist_id
        self.song_ids = song_ids or []
        self.started_over = started_over  # every song had played already, so it picked from all of them again


def _shuffled(song_ids: list[str], started_over: bool = False) -> Ambient:
    song_ids = list(song_ids)
    random.shuffle(song_ids)
    return Ambient(song_ids=song_ids[:MAX_GENERATED_SONGS], started_over=started_over)


class AmbientService:
    def __init__(self, ambient_repo: AmbientRepository, settings_repo: SettingsRepository,
                 music_provider: ProviderInterface, list_playlists: Callable[[], list[dict]],
                 playlist_songs: Callable[[str], list[dict]] = lambda playlist_id: []):
        self.ambient_repo = ambient_repo
        self.settings_repo = settings_repo
        self.music_provider = music_provider
        self.list_playlists = list_playlists  # the Spotify account's playlists: [{"id", "name", "total_tracks"}]
        self.playlist_songs = playlist_songs  # a playlist's songs: [{"song_id", "uri", ...}]

    def get_playlist(self, venue_id: int) -> dict | None:
        self._check_venue(venue_id)
        return self.ambient_repo.get_playlist(venue_id)

    def set_playlist(self, venue_id: int, spotify_playlist_id: str | None) -> dict | None:
        """Pick one of the account's playlists, None to generate ambient music instead"""
        self._check_venue(venue_id)
        if spotify_playlist_id is None:
            self.ambient_repo.set_playlist(venue_id, None, None)
            return None
        playlist = next((p for p in self.list_playlists() if p["id"] == spotify_playlist_id), None)
        if playlist is None:
            raise PlaylistNotFoundError(f"No playlist {spotify_playlist_id} on the venue's Spotify account.")
        self.ambient_repo.set_playlist(venue_id, playlist["id"], playlist["name"])
        return self.ambient_repo.get_playlist(venue_id)

    def pick(self, venue_id: int, already_played: dict[str, float] | None = None) -> Ambient | None:
        """Shuffled songs from the venue's playlist, or from its allowed genres and past requests.
        None if there's nothing to play.
        already_played is song_id -> when it last played as ambient music. The playlist leaves those out until
        it has played everything, then starts over. Generated music leaves out songs inside the venue's repeat
        cooldown and goes quiet when it runs out, so it never loops the same few songs"""
        already_played = already_played or {}
        playlist = self.ambient_repo.get_playlist(venue_id)
        if playlist:
            song_ids = self._playlist_song_ids(playlist["spotify_playlist_id"])
            if not song_ids:  # couldn't read its songs, let Spotify shuffle it instead
                return Ambient(spotify_playlist_id=playlist["spotify_playlist_id"])
            song_ids = list(dict.fromkeys(song_ids))
            not_played = [song_id for song_id in song_ids if song_id not in already_played]
            return _shuffled(not_played or song_ids, started_over=not not_played)

        settings = self.settings_repo.get(venue_id)
        if settings is None:
            return None
        cooldown_ends = time.time() - settings.repeat_cooldown_minutes * 60
        song_ids = [song_id for song_id in dict.fromkeys(self._generated_song_ids(venue_id, settings))
                    if already_played.get(song_id, 0) <= cooldown_ends]
        return _shuffled(song_ids) if song_ids else None

    def _playlist_song_ids(self, spotify_playlist_id: str) -> list[str]:
        try:
            songs = self.playlist_songs(spotify_playlist_id)
        except Exception:
            logging.exception(f"Couldn't read the songs in playlist {spotify_playlist_id}")
            return []
        # playlists can also hold podcast episodes, only tracks get played
        return [song["song_id"] for song in songs if song["uri"].startswith("spotify:track:")]

    def _generated_song_ids(self, venue_id: int, settings) -> list[str]:
        song_ids = []
        for genre in settings.allowed_genres:
            song_ids += [song.song_id for song in self.music_provider.search(f'genre:"{genre}"')
                         if settings.explicit_allowed or not song.is_explicit]
        song_ids += self.ambient_repo.history(venue_id, settings.repeat_cooldown_minutes,
                                              settings.explicit_allowed, MAX_GENERATED_SONGS)
        return song_ids

    def _check_venue(self, venue_id: int) -> None:
        if self.settings_repo.get(venue_id) is None:
            raise VenueNotFoundError(f"No venue {venue_id}.")
