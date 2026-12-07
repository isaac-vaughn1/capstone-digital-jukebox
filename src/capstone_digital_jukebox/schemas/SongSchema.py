from pydantic import BaseModel, ConfigDict

class SongResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    song_id: str
    title: str
    artist: str
    album: str | None = None
    album_art_url: str | None = None
    duration_seconds: int
    is_explicit: bool
    genres: list[str] = []
