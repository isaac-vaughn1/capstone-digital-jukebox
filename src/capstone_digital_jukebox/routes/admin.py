from fastapi import APIRouter, Depends, HTTPException

from capstone_digital_jukebox.dependencies import get_venue_service, require_role
from capstone_digital_jukebox.models.Venue import VenueNotFoundError, VenueNotPendingError
from capstone_digital_jukebox.schemas.AuthSchema import PendingVenueResponse, VenueResponse
from capstone_digital_jukebox.services.VenueService import VenueService

# every route in here needs an admin
admin_router = APIRouter(prefix="/admin", dependencies=[Depends(require_role("admin"))])


@admin_router.get("/venues/pending", response_model=list[PendingVenueResponse])
async def list_pending(venue_service: VenueService = Depends(get_venue_service)):
    return venue_service.list_pending()


@admin_router.post("/venues/{venue_id}/approve", response_model=VenueResponse)
async def approve(venue_id: int, venue_service: VenueService = Depends(get_venue_service)):
    return _decide(venue_service.approve, venue_id)


@admin_router.post("/venues/{venue_id}/reject", response_model=VenueResponse)
async def reject(venue_id: int, venue_service: VenueService = Depends(get_venue_service)):
    return _decide(venue_service.reject, venue_id)


def _decide(action, venue_id: int):
    try:
        return action(venue_id)
    except VenueNotFoundError:
        raise HTTPException(status_code=404, detail="Venue not found")
    except VenueNotPendingError:
        raise HTTPException(status_code=409, detail="Venue isn't waiting for approval")
