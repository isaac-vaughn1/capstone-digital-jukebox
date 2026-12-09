import pytest
from capstone_digital_jukebox.models.QueueItem import QueueItemStatus
from capstone_digital_jukebox.models.Session import SessionAlreadyEndedError
from capstone_digital_jukebox.providers.FakePlayer import FakePlayer
from capstone_digital_jukebox.providers.FakeProvider import FakeProvider
from capstone_digital_jukebox.providers.PlayerInterface import PlayerUnavailableError
from capstone_digital_jukebox.repositories.DeviceRepository import InMemoryDeviceRepository
from capstone_digital_jukebox.repositories.QueueRepository import InMemoryQueueRepository
from capstone_digital_jukebox.repositories.SessionRepository import InMemorySessionRepository
from capstone_digital_jukebox.services.PlaybackService import PlaybackService, PlaybackState
from capstone_digital_jukebox.services.AmbientService import AmbientService
from capstone_digital_jukebox.repositories.AmbientRepository import InMemoryAmbientRepository
from capstone_digital_jukebox.models.VenueSettings import VenueSettings
from capstone_digital_jukebox.models.Song import Song
from capstone_digital_jukebox.services.QueueService import QueueService
from capstone_digital_jukebox.services.SessionService import SessionService

VENUE = 1


class _Settings:
    # just enough of a settings repo for AmbientService
    def __init__(self, **fields):
        self.settings = VenueSettings(VENUE, **fields)

    def get(self, venue_id):
        return self.settings if venue_id == VENUE else None


class Jukebox:
    # a running session at venue 1 with its player online. ambient=True adds ambient music
    def __init__(self, songs=(), ambient=False, playlist_songs=lambda playlist_id: []):
        self.session_repo = InMemorySessionRepository()
        self.session_id = SessionService(self.session_repo).start_session(VENUE).session_id
        self.queue_repo = InMemoryQueueRepository()
        self.queue = QueueService(self.queue_repo, self.session_repo, FakeProvider())
        self.devices = InMemoryDeviceRepository()
        self.devices.set_device(VENUE, "dev")
        self.player = FakePlayer()
        self.ambient_repo = InMemoryAmbientRepository()
        ambient_service = AmbientService(self.ambient_repo, _Settings(), FakeProvider(), lambda: [],
                                         playlist_songs) if ambient else None
        self.playback = PlaybackService(self.queue, self.session_repo, self.devices, self.player, PlaybackState(),
                                        ambient_service)
        self.items = [self.queue.add_to_queue(self.session_id, song_id) for song_id in songs]

    def ambient_playlist(self, spotify_playlist_id="pl-1"):
        self.ambient_repo.set_playlist(VENUE, spotify_playlist_id, "Chill")
        return self

    def playing(self):
        item = self.playback.now_playing(self.session_id)
        return item.song.song_id if item else None

    def waiting(self):
        return [item.song.song_id for item in self.queue.get_queue_for_session(self.session_id)]


# ---------- sync ----------

def test_idle_player_starts_the_first_request():
    box = Jukebox(["fake-1", "fake-2"])
    box.playback.sync(VENUE, playing=False)
    assert box.player.commands == [("play", "fake-1", "dev")]
    assert box.playing() == "fake-1"
    assert box.waiting() == ["fake-2"]

def test_sync_does_nothing_while_a_song_plays():
    box = Jukebox(["fake-1", "fake-2"])
    box.playback.sync(VENUE, playing=False)
    box.playback.sync(VENUE, playing=True)
    assert box.player.commands == [("play", "fake-1", "dev")]

def test_empty_queue_stays_quiet():
    box = Jukebox()
    assert box.playback.sync(VENUE, playing=False) is None
    assert box.player.commands == []

def test_doesnt_interrupt_when_the_player_is_busy():
    # something else is playing (later: ambient music), requests wait for it to end
    box = Jukebox(["fake-1"])
    box.playback.sync(VENUE, playing=True)
    assert box.player.commands == []
    assert box.playing() is None

def test_song_ending_plays_the_next_one():
    box = Jukebox(["fake-1", "fake-2"])
    box.playback.sync(VENUE, playing=False)
    now = box.playback.sync(VENUE, playing=False, ended_song_id="fake-1")
    assert now.song.song_id == "fake-2"
    assert box.player.commands[-1] == ("play", "fake-2", "dev")
    assert box.queue_repo.get(box.items[0].item_id).status == QueueItemStatus.PLAYED

def test_last_song_ending_pauses_the_player():
    box = Jukebox(["fake-1"])
    box.playback.sync(VENUE, playing=False)
    assert box.playback.sync(VENUE, playing=True, ended_song_id="fake-1") is None
    assert box.player.commands[-1] == ("pause", "dev")
    assert box.queue_repo.get(box.items[0].item_id).status == QueueItemStatus.PLAYED

def test_old_end_reports_are_ignored():
    box = Jukebox(["fake-1", "fake-2"])
    box.playback.sync(VENUE, playing=False)
    box.playback.sync(VENUE, playing=False, ended_song_id="fake-1")
    box.playback.sync(VENUE, playing=True, ended_song_id="fake-1")  # the same end reported twice
    assert box.playing() == "fake-2"
    assert len(box.player.commands) == 2

def test_sync_without_a_session():
    box = Jukebox(["fake-1"])
    assert box.playback.sync(2, playing=False) is None

def test_failed_play_leaves_the_song_waiting():
    box = Jukebox(["fake-1"])
    box.player.broken = True
    with pytest.raises(PlayerUnavailableError):
        box.playback.sync(VENUE, playing=False)
    assert box.playing() is None
    assert box.waiting() == ["fake-1"]

def test_player_offline():
    box = Jukebox(["fake-1"])
    box.devices.set_offline(VENUE)
    with pytest.raises(PlayerUnavailableError):
        box.playback.sync(VENUE, playing=False)
    assert box.waiting() == ["fake-1"]


# ---------- owner controls ----------

def test_skip_plays_the_next_song():
    box = Jukebox(["fake-1", "fake-2"])
    box.playback.sync(VENUE, playing=False)
    now = box.playback.skip(box.session_id)
    assert now.song.song_id == "fake-2"
    assert box.player.commands[-1] == ("play", "fake-2", "dev")
    assert box.queue_repo.get(box.items[0].item_id).status == QueueItemStatus.SKIPPED

def test_skipping_the_last_song_pauses():
    box = Jukebox(["fake-1"])
    box.playback.sync(VENUE, playing=False)
    assert box.playback.skip(box.session_id) is None
    assert box.player.commands[-1] == ("pause", "dev")

def test_skip_with_no_request_playing_skips_the_ambient_song():
    box = Jukebox()
    assert box.playback.skip(box.session_id) is None
    assert box.player.commands == [("next_track", "dev")]

def test_skip_during_ambient_plays_the_waiting_request():
    box = Jukebox(["fake-1"])
    assert box.playback.skip(box.session_id).song.song_id == "fake-1"
    assert box.player.commands == [("play", "fake-1", "dev")]

def test_failed_skip_keeps_the_song_playing():
    box = Jukebox(["fake-1", "fake-2"])
    box.playback.sync(VENUE, playing=False)
    box.player.broken = True
    with pytest.raises(PlayerUnavailableError):
        box.playback.skip(box.session_id)
    assert box.playing() == "fake-1"

def test_pause_and_resume():
    box = Jukebox()
    box.playback.pause(box.session_id)
    box.playback.resume(box.session_id)
    assert box.player.commands == [("pause", "dev"), ("resume", "dev")]

def test_controls_need_an_open_session():
    box = Jukebox()
    SessionService(box.session_repo).end_session(box.session_id)
    with pytest.raises(SessionAlreadyEndedError):
        box.playback.pause(box.session_id)

def test_stop_never_fails():
    box = Jukebox()
    box.devices.set_offline(VENUE)
    box.playback.stop(VENUE)
    assert box.player.commands == []

def test_pause_keeps_the_player_tab_from_restarting_music():
    box = Jukebox(["fake-1"])
    box.playback.pause(box.session_id)
    box.playback.sync(VENUE, playing=False)
    assert box.playing() is None
    box.playback.resume(box.session_id)
    box.playback.sync(VENUE, playing=False)
    assert box.playing() == "fake-1"


# ---------- ambient music ----------

def test_quiet_player_with_no_requests_starts_the_ambient_playlist():
    box = Jukebox(ambient=True).ambient_playlist()
    box.playback.sync(VENUE, playing=False)
    assert box.player.commands == [("play_playlist", "pl-1", "dev")]
    assert box.playing() is None

def test_ambient_isnt_restarted_while_spotify_catches_up():
    box = Jukebox(ambient=True).ambient_playlist()
    box.playback.sync(VENUE, playing=False)
    box.playback.sync(VENUE, playing=False)  # the player hasn't reported it's playing yet
    assert len(box.player.commands) == 1

def test_request_waits_for_the_ambient_song_to_end():
    box = Jukebox(ambient=True).ambient_playlist()
    box.playback.sync(VENUE, playing=False)
    box.queue.add_to_queue(box.session_id, "fake-1")

    box.playback.sync(VENUE, playing=True)  # ambient song still going
    assert box.playing() is None

    box.playback.sync(VENUE, playing=True, ended_song_id="ambient-song")  # spotify moved to the next ambient song
    assert box.playing() == "fake-1"
    assert box.player.commands[-1] == ("play", "fake-1", "dev")

def test_ambient_comes_back_after_the_last_request():
    box = Jukebox(["fake-1"], ambient=True).ambient_playlist()
    box.playback.sync(VENUE, playing=False)
    box.playback.sync(VENUE, playing=False, ended_song_id="fake-1")
    assert box.player.commands[-1] == ("play_playlist", "pl-1", "dev")
    assert box.playing() is None

def test_skipping_the_last_request_goes_to_ambient():
    box = Jukebox(["fake-1"], ambient=True).ambient_playlist()
    box.playback.sync(VENUE, playing=False)
    box.playback.skip(box.session_id)
    assert box.player.commands[-1] == ("play_playlist", "pl-1", "dev")

def test_nothing_to_play_as_ambient_stays_quiet():
    box = Jukebox(ambient=True)  # no playlist, genres or history
    box.playback.sync(VENUE, playing=False)
    assert box.player.commands == []

def test_generated_ambient_plays_song_lists():
    box = Jukebox(ambient=True)
    box.ambient_repo.played[VENUE] = ["fake-1", "fake-2"]
    box.playback.sync(VENUE, playing=False)
    command, song_ids, device = box.player.commands[0]
    assert command == "play_songs"
    assert sorted(song_ids) == ["fake-1", "fake-2"]


# ---------- what's playing during ambient music ----------

def _song(song_id):
    return Song(song_id, f"Title {song_id}", "Artist", 200)

def test_now_playing_shows_the_ambient_song():
    box = Jukebox(ambient=True).ambient_playlist()
    box.playback.sync(VENUE, playing=True, track=_song("amb-1"))
    now = box.playback.now_playing(box.session_id)
    assert now.source == "ambient"
    assert now.song.title == "Title amb-1"
    assert now.paused is False
    assert now.requested_by is None

def test_now_playing_shows_paused_ambient():
    box = Jukebox(ambient=True).ambient_playlist()
    box.playback.sync(VENUE, playing=False, track=_song("amb-1"))
    assert box.playback.now_playing(box.session_id).paused is True

def test_requests_win_over_the_reported_track():
    box = Jukebox(["fake-1"])
    box.playback.sync(VENUE, playing=False, track=_song("amb-1"))
    now = box.playback.now_playing(box.session_id)
    assert now.source == "request"
    assert now.song.song_id == "fake-1"

def test_nothing_reported_means_nothing_playing():
    box = Jukebox(ambient=True)
    box.playback.sync(VENUE, playing=False)
    assert box.playback.now_playing(box.session_id) is None

def test_ambient_songs_heard_go_last_next_time():
    box = Jukebox(ambient=True, playlist_songs=lambda playlist_id: [
        {"song_id": s, "uri": f"spotify:track:{s}"} for s in ("a", "b", "c")]).ambient_playlist()
    box.playback.sync(VENUE, playing=True, track=_song("a"))
    box.playback.sync(VENUE, playing=True, track=_song("b"))
    box.playback.state.ambient_wait_until.clear()

    box.playback.sync(VENUE, playing=False)  # ambient starts again, e.g. after a request
    assert box.player.commands[-1] == ("play_songs", ("c",), "dev")

def test_ambient_starts_over_after_everything_played():
    box = Jukebox(ambient=True, playlist_songs=lambda playlist_id: [
        {"song_id": s, "uri": f"spotify:track:{s}"} for s in ("a", "b")]).ambient_playlist()
    box.playback.sync(VENUE, playing=True, track=_song("a"))
    box.playback.sync(VENUE, playing=True, track=_song("b"))
    box.playback.state.ambient_wait_until.clear()

    box.playback.sync(VENUE, playing=False)
    assert sorted(box.player.commands[-1][1]) == ["a", "b"]
    assert box.playback.state.ambient_played.get(VENUE) is None


# ---------- player reopened mid-request ----------

def test_reopened_player_gets_the_request_again():
    box = Jukebox(["fake-1"])
    box.playback.sync(VENUE, playing=False)
    box.playback.state.request_started.clear()  # as if it started a while ago
    box.playback.sync(VENUE, playing=False, track=None)  # a fresh player has nothing loaded
    assert box.player.commands == [("play", "fake-1", "dev"), ("play", "fake-1", "dev")]
    assert box.playing() == "fake-1"

def test_just_started_request_isnt_sent_twice():
    box = Jukebox(["fake-1"])
    box.playback.sync(VENUE, playing=False)
    box.playback.sync(VENUE, playing=False, track=None)  # the player hasn't caught up yet
    assert len(box.player.commands) == 1

def test_no_replay_while_the_player_has_the_song():
    box = Jukebox(["fake-1"])
    box.playback.sync(VENUE, playing=False)
    box.playback.state.request_started.clear()
    box.playback.sync(VENUE, playing=False, track=_song("fake-1"))  # paused on it, not reopened
    assert len(box.player.commands) == 1


def test_one_song_history_doesnt_loop():
    # the "You May Die" bug: generated ambient music with one old song in the history
    box = Jukebox(ambient=True)
    box.ambient_repo.played[VENUE] = ["you-may-die"]
    box.playback.sync(VENUE, playing=False)
    assert box.player.commands == [("play_songs", ("you-may-die",), "dev")]

    box.playback.sync(VENUE, playing=True, track=_song("you-may-die"))  # it plays
    box.playback.state.ambient_wait_until.clear()
    box.playback.sync(VENUE, playing=False, ended_song_id="you-may-die")  # and ends
    box.playback.sync(VENUE, playing=False)
    assert len(box.player.commands) == 1  # not played again, the player goes quiet
