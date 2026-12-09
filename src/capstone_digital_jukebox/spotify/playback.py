import logging
from spotipy.exceptions import SpotifyException
from .client import get_client

#play specific song, used for skip as well
def play(uri: str, device_id: str) -> None:
    sp = get_client()
    try:
        sp.start_playback(device_id=device_id, uris=[uri])
    except SpotifyException as e:
        logging.error(f"Failed to play track {uri} on device {device_id} (HTTP {e.http_status}): {e.msg}")
        raise

#pause music
def pause(device_id: str) -> None:
    sp = get_client()
    try:
        sp.pause_playback(device_id=device_id)
    except SpotifyException as e:
        logging.error(f"Failed to pause playback on device {device_id} (HTTP {e.http_status}): {e.msg}")
        raise

#play a list of songs in order, used for generated ambient music
def play_many(uris: list[str], device_id: str) -> None:
    sp = get_client()
    try:
        sp.start_playback(device_id=device_id, uris=uris)
    except SpotifyException as e:
        logging.error(f"Failed to play {len(uris)} tracks on device {device_id} (HTTP {e.http_status}): {e.msg}")
        raise

#play a whole playlist shuffled, used for the venue's ambient playlist
def play_playlist(playlist_uri: str, device_id: str) -> None:
    sp = get_client()
    _shuffle_quietly(sp, device_id)
    try:
        sp.start_playback(device_id=device_id, context_uri=playlist_uri)
    except SpotifyException as e:
        logging.error(f"Failed to play {playlist_uri} on device {device_id} (HTTP {e.http_status}): {e.msg}")
        raise
    _shuffle_quietly(sp, device_id)

#shuffle only works once the device is playing, so try before and after starting
def _shuffle_quietly(sp, device_id: str) -> None:
    try:
        sp.shuffle(True, device_id=device_id)
    except SpotifyException:
        pass

#next song in whatever spotify is playing, used to skip an ambient song
def next_track(device_id: str) -> None:
    sp = get_client()
    try:
        sp.next_track(device_id=device_id)
    except SpotifyException as e:
        logging.error(f"Failed to skip on device {device_id} (HTTP {e.http_status}): {e.msg}")
        raise

#pick up where pause() stopped
def resume(device_id: str) -> None:
    sp = get_client()
    try:
        sp.start_playback(device_id=device_id)
    except SpotifyException as e:
        logging.error(f"Failed to resume playback on device {device_id} (HTTP {e.http_status}): {e.msg}")
        raise

#set specific timestamp (rewind if null)
def seek(position_sec: int, device_id: str) -> None:
    sp = get_client()
    try:
        sp.seek_track(position_ms=position_sec * 1000, device_id=device_id)
    except SpotifyException as e:
        logging.error(f"Failed to seek playback to {position_sec}s on device {device_id} (HTTP {e.http_status}): {e.msg}")
        raise
