from fastapi import APIRouter, Depends, HTTPException
from capstone_digital_jukebox.dependencies import get_settings_service, require_venue_manager
from capstone_digital_jukebox.models.Venue import VenueNotFoundError
from capstone_digital_jukebox.services.SettingsService import SettingsService
from capstone_digital_jukebox.schemas.SettingsSchema import SettingsResponse, SettingsUpdate

settings_router = APIRouter()

@settings_router.get("/venues/{venue_id}/settings", response_model=SettingsResponse,
                     dependencies=[Depends(require_venue_manager)])
async def get_settings(venue_id: int, settings_service: SettingsService = Depends(get_settings_service)):
    try:
        return settings_service.get(venue_id)
    except VenueNotFoundError:
        raise HTTPException(status_code=404, detail="Venue not found")

@settings_router.patch("/venues/{venue_id}/settings", response_model=SettingsResponse,
                       dependencies=[Depends(require_venue_manager)])
async def update_settings(venue_id: int, request: SettingsUpdate,
                          settings_service: SettingsService = Depends(get_settings_service)):
    try:
        return settings_service.update(venue_id, request.model_dump(exclude_none=True))
    except VenueNotFoundError:
        raise HTTPException(status_code=404, detail="Venue not found")
