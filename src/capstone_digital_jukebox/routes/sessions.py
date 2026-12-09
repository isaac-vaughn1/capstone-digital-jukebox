from fastapi import APIRouter, Depends, HTTPException
from capstone_digital_jukebox.dependencies import (get_current_user, get_session_service, get_venue_service,
                                                   require_role, get_playback_service)
from capstone_digital_jukebox.services.PlaybackService import PlaybackService
from capstone_digital_jukebox.models.User import User
from capstone_digital_jukebox.models.Venue import NotVenueOwnerError
from capstone_digital_jukebox.services.VenueService import VenueService
from capstone_digital_jukebox.services.SessionService import SessionService, VenueNotReadyError
from capstone_digital_jukebox.models.Session import SessionNotFoundError, SessionAlreadyExistsError, SessionAlreadyEndedError
from capstone_digital_jukebox.schemas.SessionSchema import SessionResponse

session_router = APIRouter()

@session_router.post("/venues/{venue_id}/session", status_code=201, response_model=SessionResponse)
async def create_session(venue_id: int,
                         user: User = Depends(require_role("owner", "admin")),
                         venue_service: VenueService = Depends(get_venue_service),
                         session_service: SessionService = Depends(get_session_service)):
    try:
        venue_service.check_can_manage(user, venue_id)
    except NotVenueOwnerError:
        raise HTTPException(status_code=403, detail="You can only manage your own venue")
    try:
        session = session_service.start_session(venue_id)
        return session
    except SessionAlreadyExistsError:
        raise HTTPException(status_code=409, detail="Session already exists for this venue")
    except VenueNotReadyError:
        raise HTTPException(status_code=409, detail="Venue must be approved before starting a session")

@session_router.post("/sessions/{session_id}/end", status_code=200, response_model=SessionResponse)
async def end_session(session_id: int,
                      user: User = Depends(require_role("owner", "admin")),
                      venue_service: VenueService = Depends(get_venue_service),
                      session_service: SessionService = Depends(get_session_service),
                      playback_service: PlaybackService = Depends(get_playback_service)):
    try:
        venue_service.check_can_manage_session(user, session_id)
    except NotVenueOwnerError:
        raise HTTPException(status_code=403, detail="You can only manage your own venue")
    try:
        session = session_service.end_session(session_id)
        playback_service.stop(session.venue_id)
        return session
    except SessionNotFoundError:
        raise HTTPException(status_code=404, detail="Session not found")
    except SessionAlreadyEndedError:
        raise HTTPException(status_code=409, detail="Session has already ended")

@session_router.get("/venues/{venue_id}/session", status_code=200, response_model=SessionResponse)
async def get_active_session(venue_id: int,
                             user: User | None = Depends(get_current_user),
                             venue_service: VenueService = Depends(get_venue_service),
                             session_service: SessionService = Depends(get_session_service)):
    try:
        session = session_service.get_active_session(venue_id)
    except SessionNotFoundError:
        raise HTTPException(status_code=404, detail="Session not found")

    response = SessionResponse.model_validate(session)
    if not _can_manage(venue_service, user, venue_id):
        response.qr_code = None  # the join code is only for people at the venue
    return response


def _can_manage(venue_service: VenueService, user: User | None, venue_id: int) -> bool:
    if user is None or user.role not in ("owner", "admin"):
        return False
    try:
        venue_service.check_can_manage(user, venue_id)
        return True
    except NotVenueOwnerError:
        return False
