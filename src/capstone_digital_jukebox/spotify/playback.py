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
