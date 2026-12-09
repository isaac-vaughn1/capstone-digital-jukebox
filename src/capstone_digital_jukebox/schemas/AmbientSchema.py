from pydantic import BaseModel, Field

class PlaylistResponse(BaseModel):
    id: str
    name: str
    total_tracks: int

class AmbientRequest(BaseModel):
    spotify_playlist_id: str | None = Field(default=None, max_length=100)  # None = generate ambient music

class AmbientResponse(BaseModel):
    spotify_playlist_id: str | None = None
    name: str | None = None
