from pydantic import BaseModel, ConfigDict, Field
from capstone_digital_jukebox.models.QueueItem import QueueItemStatus
from capstone_digital_jukebox.schemas.SongSchema import SongResponse
from datetime import datetime

class AddSongRequest(BaseModel):
    song_id: str

class QueueItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    item_id: int
    session_id: int
    song: SongResponse
    status: QueueItemStatus
    added_at: datetime
    position: int | None = None
    patron_id: int | None = None
    requested_by: str | None = None

class MoveItemRequest(BaseModel):
    position: int = Field(ge=1)

class AddSongRequest(BaseModel):
    song_id: str
    client_token: str | None = None  # from POST /join/{code}. Required unless you're the venue's owner
