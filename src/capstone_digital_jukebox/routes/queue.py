from fastapi import APIRouter, Depends, HTTPException, Query
from capstone_digital_jukebox.dependencies import get_queue_service, require_session_manager, is_session_manager
from capstone_digital_jukebox.services.QueueService import QueueService
from capstone_digital_jukebox.schemas.QueueSchema import AddSongRequest, QueueItemResponse, MoveItemRequest
from capstone_digital_jukebox.models.Song import SongNotFoundError
from capstone_digital_jukebox.models.Session import SessionNotFoundError, SessionAlreadyEndedError
from capstone_digital_jukebox.models.QueueItem import QueueItemNotFoundError, ItemNotWaitingError
from capstone_digital_jukebox.models.Patron import PatronNotFoundError
from capstone_digital_jukebox.models.Ban import PatronBannedError
from capstone_digital_jukebox.models.VenueSettings import RequestRejectedError
from capstone_digital_jukebox.providers.ProviderInterface import MusicUnavailableError

queue_router = APIRouter()

# plain def (not async) since it may ask Spotify about the song, see routes/songs.py
@queue_router.post("/sessions/{session_id}/queue", status_code=201, response_model=QueueItemResponse)
def add_song_to_queue(session_id: int, request: AddSongRequest,
                      queue_service: QueueService = Depends(get_queue_service),
                      is_manager: bool = Depends(is_session_manager)):
    try:
        # patrons need their client_token, the venue's owner can add songs without one
        queue_item = queue_service.add_to_queue(session_id, request.song_id, request.client_token,
                                                require_patron=not is_manager)
        return queue_item
    except SessionNotFoundError:
        raise HTTPException(status_code=404, detail="Session not found")
    except SongNotFoundError:
        raise HTTPException(status_code=404, detail="Song not found")
    except PatronNotFoundError:
        raise HTTPException(status_code=403, detail="Join the session before requesting songs")
    except SessionAlreadyEndedError:
        raise HTTPException(status_code=409, detail="Session has already ended")
    except PatronBannedError:
        raise HTTPException(status_code=403, detail="You've been blocked at this venue")
    except RequestRejectedError as error:
        raise HTTPException(status_code=409, detail=str(error))
    except MusicUnavailableError as error:
        raise HTTPException(status_code=503, detail=str(error))

@queue_router.get("/sessions/{session_id}/queue", response_model=list[QueueItemResponse])
async def get_queue(session_id: int, queue_service: QueueService = Depends(get_queue_service)):
    try:
        queue_items = queue_service.get_queue_for_session(session_id)
        return queue_items
    except SessionNotFoundError:
        raise HTTPException(status_code=404, detail="Session not found")

@queue_router.get("/sessions/{session_id}/my-requests", response_model=list[QueueItemResponse])
async def my_requests(session_id: int, client_token: str = Query(min_length=8, max_length=64),
                      queue_service: QueueService = Depends(get_queue_service)):
    try:
        return queue_service.list_my_requests(session_id, client_token)
    except SessionNotFoundError:
        raise HTTPException(status_code=404, detail="Session not found")
    except PatronNotFoundError:
        raise HTTPException(status_code=403, detail="Join the session to see your requests")

@queue_router.delete("/sessions/{session_id}/queue/{item_id}", response_model=QueueItemResponse,
                     dependencies=[Depends(require_session_manager)])
async def remove_song(session_id: int, item_id: int, queue_service: QueueService = Depends(get_queue_service)):
    try:
        return queue_service.remove_item(session_id, item_id)
    except Exception as error:
        _raise_queue_error(error)


@queue_router.patch("/sessions/{session_id}/queue/{item_id}", response_model=list[QueueItemResponse],
                    dependencies=[Depends(require_session_manager)])
async def move_song(session_id: int, item_id: int, request: MoveItemRequest,
                    queue_service: QueueService = Depends(get_queue_service)):
    try:
        return queue_service.move_item(session_id, item_id, request.position)
    except Exception as error:
        _raise_queue_error(error)


def _raise_queue_error(error: Exception):
    if isinstance(error, SessionNotFoundError):
        raise HTTPException(status_code=404, detail="Session not found")
    if isinstance(error, QueueItemNotFoundError):
        raise HTTPException(status_code=404, detail="Queue item not found")
    if isinstance(error, SessionAlreadyEndedError):
        raise HTTPException(status_code=409, detail="Session has already ended")
    if isinstance(error, ItemNotWaitingError):
        raise HTTPException(status_code=409, detail="That song isn't waiting in the queue")
    raise error
