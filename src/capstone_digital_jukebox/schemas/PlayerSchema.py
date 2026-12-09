from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
from capstone_digital_jukebox.schemas.SongSchema import SongResponse

class DeviceRequest(BaseModel):
    device_id: str = Field(min_length=1, max_length=100)  # from the Web Playback SDK's ready event

class PlayerResponse(BaseModel):
    online: bool

class TrackReport(BaseModel):
    """The song the player tab is on, from the Web Playback SDK"""
    song_id: str = Field(max_length=100)
    title: str = Field(max_length=300)
    artist: str = Field(max_length=300)
    album: str | None = Field(default=None, max_length=300)
    album_art_url: str | None = Field(default=None, max_length=500)
    duration_seconds: int = Field(ge=0)

class SyncRequest(BaseModel):
    playing: bool                     # the player tab is playing something right now
    ended_song_id: str | None = None  # the song that just finished, if one did
    track: TrackReport | None = None  # the song it's on, shown as now playing during ambient music

class NowPlayingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    source: Literal["request", "ambient"]
    song: SongResponse
    paused: bool
    item_id: int | None = None        # these three are only set for requests
    patron_id: int | None = None
    requested_by: str | None = None

class PauseResponse(BaseModel):
    paused: bool

class PlayerTokenResponse(BaseModel):
    access_token: str

class SpotifyStatusResponse(BaseModel):
    connected: bool
    account: str | None = None

class SpotifyLoginResponse(BaseModel):
    url: str
