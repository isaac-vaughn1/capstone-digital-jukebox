from fastapi import APIRouter, Depends, HTTPException
from capstone_digital_jukebox import spotify
from capstone_digital_jukebox.dependencies import (get_device_service, get_playback_service, require_session_manager,
                                                   require_venue_manager)
from capstone_digital_jukebox.models.QueueItem import NothingPlayingError
from capstone_digital_jukebox.models.Session import SessionNotFoundError, SessionAlreadyEndedError
from capstone_digital_jukebox.models.Venue import VenueNotFoundError
from capstone_digital_jukebox.providers.PlayerInterface import PlayerUnavailableError
from capstone_digital_jukebox.services.DeviceService import DeviceService
from capstone_digital_jukebox.services.PlaybackService import PlaybackService
from capstone_digital_jukebox.schemas.PlayerSchema import (DeviceRequest, PlayerResponse, PlayerTokenResponse,
                                                           SyncRequest, PauseResponse, NowPlayingResponse)
from capstone_digital_jukebox.models.Song import Song
from capstone_digital_jukebox.schemas.QueueSchema import QueueItemResponse

player_router = APIRouter()

@player_router.get("/venues/{venue_id}/player", response_model=PlayerResponse,
                   dependencies=[Depends(require_venue_manager)])
def get_player(venue_id: int, device_service: DeviceService = Depends(get_device_service)):
    return {"online": device_service.is_online(venue_id)}

# the player page asks for this whenever the Web Playback SDK needs a token
@player_router.get("/venues/{venue_id}/player/token", response_model=PlayerTokenResponse,
                   dependencies=[Depends(require_venue_manager)])
def player_token(venue_id: int):
    try:
        return {"access_token": spotify.get_frontend_token()}
    except spotify.SpotifyNotConnectedError:
        raise HTTPException(status_code=409, detail="Connect Spotify on the venue dashboard first")

@player_router.put("/venues/{venue_id}/player/device", response_model=PlayerResponse,
                   dependencies=[Depends(require_venue_manager)])
def register_device(venue_id: int, request: DeviceRequest, device_service: DeviceService = Depends(get_device_service)):
    try:
        device_service.register(venue_id, request.device_id)
    except VenueNotFoundError:
        raise HTTPException(status_code=404, detail="Venue not found")
    return {"online": True}

@player_router.delete("/venues/{venue_id}/player/device", response_model=PlayerResponse,
                      dependencies=[Depends(require_venue_manager)])
def player_offline(venue_id: int, device_service: DeviceService = Depends(get_device_service)):
    device_service.go_offline(venue_id)
    return {"online": False}

# the player tab calls this every couple of seconds and whenever a song ends
@player_router.post("/venues/{venue_id}/player/sync", response_model=QueueItemResponse | None,
                    dependencies=[Depends(require_venue_manager)])
def sync_player(venue_id: int, request: SyncRequest,
                playback_service: PlaybackService = Depends(get_playback_service)):
    track = Song(**request.track.model_dump()) if request.track else None
    try:
        return playback_service.sync(venue_id, request.playing, request.ended_song_id, track)
    except PlayerUnavailableError as error:
        raise HTTPException(status_code=409, detail=str(error))

@player_router.post("/sessions/{session_id}/player/skip", response_model=QueueItemResponse | None,
                    dependencies=[Depends(require_session_manager)])
def skip_song(session_id: int, playback_service: PlaybackService = Depends(get_playback_service)):
    try:
        return playback_service.skip(session_id)
    except Exception as error:
        _raise_player_error(error)

@player_router.post("/sessions/{session_id}/player/pause", response_model=PauseResponse,
                    dependencies=[Depends(require_session_manager)])
def pause_music(session_id: int, playback_service: PlaybackService = Depends(get_playback_service)):
    try:
        playback_service.pause(session_id)
    except Exception as error:
        _raise_player_error(error)
    return {"paused": True}

@player_router.post("/sessions/{session_id}/player/resume", response_model=PauseResponse,
                    dependencies=[Depends(require_session_manager)])
def resume_music(session_id: int, playback_service: PlaybackService = Depends(get_playback_service)):
    try:
        playback_service.resume(session_id)
    except Exception as error:
        _raise_player_error(error)
    return {"paused": False}

# public so patrons can see what's on
@player_router.get("/sessions/{session_id}/now-playing", response_model=NowPlayingResponse | None)
def now_playing(session_id: int, playback_service: PlaybackService = Depends(get_playback_service)):
    try:
        return playback_service.now_playing(session_id)
    except SessionNotFoundError:
        raise HTTPException(status_code=404, detail="Session not found")


def _raise_player_error(error: Exception):
    if isinstance(error, SessionNotFoundError):
        raise HTTPException(status_code=404, detail="Session not found")
    if isinstance(error, SessionAlreadyEndedError):
        raise HTTPException(status_code=409, detail="Session has already ended")
    if isinstance(error, NothingPlayingError):
        raise HTTPException(status_code=409, detail="Nothing is playing")
    if isinstance(error, PlayerUnavailableError):
        raise HTTPException(status_code=409, detail=str(error))
    raise error
