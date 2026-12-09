from spotipy.exceptions import SpotifyException
from capstone_digital_jukebox import spotify
from capstone_digital_jukebox.providers.PlayerInterface import PlayerInterface, PlayerUnavailableError


def _send(command, *args) -> None:
    try:
        command(*args)
    except spotify.SpotifyNotConnectedError as error:
        raise PlayerUnavailableError("Connect Spotify on the venue dashboard first") from error
    except SpotifyException as error:
        if error.http_status == 404:
            raise PlayerUnavailableError("The venue's player isn't open. Open it and click Start Player") from error
        if error.http_status == 403 and error.reason == "PREMIUM_REQUIRED":
            raise PlayerUnavailableError("Spotify refused to play. The account needs Premium") from error
        if error.http_status == 403:  # e.g. pausing something already paused
            raise PlayerUnavailableError("Spotify can't do that right now") from error
        raise


class SpotifyPlayer(PlayerInterface):
    def play(self, song_id, device_id):
        _send(spotify.play, f"spotify:track:{song_id}", device_id)

    def play_songs(self, song_ids, device_id):
        _send(spotify.play_many, [f"spotify:track:{song_id}" for song_id in song_ids], device_id)

    def play_playlist(self, spotify_playlist_id, device_id):
        _send(spotify.play_playlist, f"spotify:playlist:{spotify_playlist_id}", device_id)

    def next_track(self, device_id):
        _send(spotify.next_track, device_id)

    def pause(self, device_id):
        _send(spotify.pause, device_id)

    def resume(self, device_id):
        _send(spotify.resume, device_id)
