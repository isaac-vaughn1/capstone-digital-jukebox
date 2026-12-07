from fastapi import APIRouter, Depends, HTTPException
from capstone_digital_jukebox.dependencies import get_queue_service
from capstone_digital_jukebox.services.QueueService import QueueService
from capstone_digital_jukebox.schemas.QueueSchema import AddSongRequest, QueueItemResponse
from capstone_digital_jukebox.models.Song import SongNotFoundError
from capstone_digital_jukebox.models.Session import SessionNotFoundError, SessionAlreadyEndedError



queue_router = APIRouter()

@queue_router.post("/sessions/{session_id}/queue", status_code=201, response_model=QueueItemResponse)
async def add_song_to_queue(session_id: int, request: AddSongRequest, queue_service: QueueService = Depends(get_queue_service)):
    try:
        queue_item = queue_service.add_to_queue(session_id, request.song_id)
        return queue_item
    except SessionNotFoundError:
        raise HTTPException(status_code=404, detail="Session not found")
    except SongNotFoundError:
        raise HTTPException(status_code=404, detail="Song not found")
    except SessionAlreadyEndedError:
        raise HTTPException(status_code=409, detail="Session has already ended")
    
@queue_router.get("/sessions/{session_id}/queue", response_model=list[QueueItemResponse])
async def get_queue(session_id: int, queue_service: QueueService = Depends(get_queue_service)):
    try:
        queue_items = queue_service.get_queue_for_session(session_id)
        return queue_items
    except SessionNotFoundError:
        raise HTTPException(status_code=404, detail="Session not found")