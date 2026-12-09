from fastapi import APIRouter, Depends, HTTPException
from capstone_digital_jukebox.dependencies import get_patron_service, get_current_user, require_session_manager
from capstone_digital_jukebox.models.User import User
from capstone_digital_jukebox.models.Session import SessionNotFoundError, SessionAlreadyEndedError
from capstone_digital_jukebox.services.PatronService import PatronService
from capstone_digital_jukebox.schemas.PatronSchema import JoinRequest, JoinResponse, PatronResponse, LeaveRequest
from capstone_digital_jukebox.models.Ban import PatronBannedError
from capstone_digital_jukebox.models.Patron import PatronNotFoundError

patron_router = APIRouter()

@patron_router.post("/join/{code}", response_model=JoinResponse)
async def join_session(code: str, request: JoinRequest | None = None,
                       user: User | None = Depends(get_current_user),
                       patron_service: PatronService = Depends(get_patron_service)):
    try:
        session, patron = patron_service.join(code, request.client_token if request else None, user)
    except SessionNotFoundError:
        raise HTTPException(status_code=404, detail="That join code doesn't match a session")
    except SessionAlreadyEndedError:
        raise HTTPException(status_code=409, detail="That session has ended")
    except PatronBannedError:
        raise HTTPException(status_code=403, detail="You've been blocked at this venue")
    return JoinResponse(session_id=session.session_id, venue_id=session.venue_id, venue_name=session.venue_name,
                        patron_id=patron.patron_id, client_token=patron.client_token,
                        display_name=patron.display_name)

@patron_router.get("/sessions/{session_id}/patrons", response_model=list[PatronResponse],
                   dependencies=[Depends(require_session_manager)])
async def list_patrons(session_id: int, patron_service: PatronService = Depends(get_patron_service)):
    try:
        return patron_service.list_connected(session_id)
    except SessionNotFoundError:
        raise HTTPException(status_code=404, detail="Session not found")

@patron_router.post("/sessions/{session_id}/leave")
async def leave_session(session_id: int, request: LeaveRequest,
                        patron_service: PatronService = Depends(get_patron_service)):
    try:
        patron_service.leave(session_id, request.client_token)
    except SessionNotFoundError:
        raise HTTPException(status_code=404, detail="Session not found")
    except PatronNotFoundError:
        raise HTTPException(status_code=404, detail="Patron not found")
    return {"left": True}  # a body instead of 204 because callApi always reads json
