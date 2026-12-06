from pydantic import BaseModel, ConfigDict

class SongResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    song_id: str
    title: str
    artist: str
    genre: str
    duration: float
    is_explicit: bool