from fastapi import APIRouter, Depends, HTTPException
from capstone_digital_jukebox import spotify
from capstone_digital_jukebox.dependencies import get_device_service, require_venue_manager
from capstone_digital_jukebox.models.Venue import VenueNotFoundError
from capstone_digital_jukebox.services.DeviceService import DeviceService
from capstone_digital_jukebox.schemas.PlayerSchema import DeviceRequest, PlayerResponse, PlayerTokenResponse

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
