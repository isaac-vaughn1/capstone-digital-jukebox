from capstone_digital_jukebox.providers.PlayerInterface import PlayerInterface, PlayerUnavailableError


class FakePlayer(PlayerInterface):
    """Remembers the commands instead of playing anything, for tests and running without Spotify"""

    def __init__(self):
        self.commands: list[tuple] = []
        self.broken = False  # set to True to act like the player tab is closed

    def _send(self, *command) -> None:
        if self.broken:
            raise PlayerUnavailableError("The venue's player isn't open. Open it and click Start Player")
        self.commands.append(command)

    def play(self, song_id, device_id):
        self._send("play", song_id, device_id)

    def play_songs(self, song_ids, device_id):
        self._send("play_songs", tuple(song_ids), device_id)

    def play_playlist(self, spotify_playlist_id, device_id):
        self._send("play_playlist", spotify_playlist_id, device_id)

    def next_track(self, device_id):
        self._send("next_track", device_id)

    def pause(self, device_id):
        self._send("pause", device_id)

    def resume(self, device_id):
        self._send("resume", device_id)
