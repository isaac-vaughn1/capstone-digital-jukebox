from fastapi import APIRouter, Depends, HTTPException
from capstone_digital_jukebox import spotify
from capstone_digital_jukebox.dependencies import get_ambient_service, require_venue_manager
from capstone_digital_jukebox.models.Venue import VenueNotFoundError
from capstone_digital_jukebox.services.AmbientService import AmbientService, PlaylistNotFoundError
from capstone_digital_jukebox.schemas.AmbientSchema import AmbientRequest, AmbientResponse, PlaylistResponse

# what plays when nobody has requested anything: the venue's playlist, or songs picked from its genres and history
ambient_router = APIRouter()

@ambient_router.get("/venues/{venue_id}/spotify/playlists", response_model=list[PlaylistResponse],
                    dependencies=[Depends(require_venue_manager)])
def list_playlists(venue_id: int, ambient_service: AmbientService = Depends(get_ambient_service)):
    try:
        return ambient_service.list_playlists()
    except spotify.SpotifyNotConnectedError:
        raise HTTPException(status_code=409, detail="Connect Spotify on the venue dashboard first")

@ambient_router.get("/venues/{venue_id}/ambient", response_model=AmbientResponse,
                    dependencies=[Depends(require_venue_manager)])
def get_ambient(venue_id: int, ambient_service: AmbientService = Depends(get_ambient_service)):
    try:
        return ambient_service.get_playlist(venue_id) or {}
    except VenueNotFoundError:
        raise HTTPException(status_code=404, detail="Venue not found")

@ambient_router.put("/venues/{venue_id}/ambient", response_model=AmbientResponse,
                    dependencies=[Depends(require_venue_manager)])
def set_ambient(venue_id: int, request: AmbientRequest, ambient_service: AmbientService = Depends(get_ambient_service)):
    try:
        return ambient_service.set_playlist(venue_id, request.spotify_playlist_id) or {}
    except VenueNotFoundError:
        raise HTTPException(status_code=404, detail="Venue not found")
    except PlaylistNotFoundError:
        raise HTTPException(status_code=404, detail="That playlist isn't on the venue's Spotify account")
    except spotify.SpotifyNotConnectedError:
        raise HTTPException(status_code=409, detail="Connect Spotify on the venue dashboard first")
