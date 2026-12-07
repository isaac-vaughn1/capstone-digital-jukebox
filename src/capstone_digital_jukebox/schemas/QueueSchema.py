from pydantic import BaseModel, ConfigDict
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
