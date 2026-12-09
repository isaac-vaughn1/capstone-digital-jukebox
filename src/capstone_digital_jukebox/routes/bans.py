from fastapi import APIRouter, Depends, HTTPException
from capstone_digital_jukebox.dependencies import get_ban_service, require_session_manager, require_venue_manager
from capstone_digital_jukebox.models.Ban import BanNotFoundError
from capstone_digital_jukebox.models.Patron import PatronNotFoundError
from capstone_digital_jukebox.models.Session import SessionNotFoundError
from capstone_digital_jukebox.services.BanService import BanService
from capstone_digital_jukebox.schemas.BanSchema import BanRequest, BanResponse

ban_router = APIRouter()

@ban_router.post("/sessions/{session_id}/patrons/{patron_id}/ban", status_code=201, response_model=BanResponse,
                 dependencies=[Depends(require_session_manager)])
async def ban_patron(session_id: int, patron_id: int, request: BanRequest | None = None,
                     ban_service: BanService = Depends(get_ban_service)):
    request = request or BanRequest()
    try:
        return ban_service.ban_patron(session_id, patron_id, request.reason, request.minutes)
    except SessionNotFoundError:
        raise HTTPException(status_code=404, detail="Session not found")
    except PatronNotFoundError:
        raise HTTPException(status_code=404, detail="Patron not found")

@ban_router.get("/venues/{venue_id}/bans", response_model=list[BanResponse],
                dependencies=[Depends(require_venue_manager)])
async def list_bans(venue_id: int, ban_service: BanService = Depends(get_ban_service)):
    return ban_service.list_bans(venue_id)

@ban_router.delete("/venues/{venue_id}/bans/{ban_id}", response_model=BanResponse,
                   dependencies=[Depends(require_venue_manager)])
async def lift_ban(venue_id: int, ban_id: int, ban_service: BanService = Depends(get_ban_service)):
    try:
        return ban_service.lift_ban(venue_id, ban_id)
    except BanNotFoundError:
        raise HTTPException(status_code=404, detail="Ban not found")
