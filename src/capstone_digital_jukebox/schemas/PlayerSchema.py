from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
from capstone_digital_jukebox.schemas.SongSchema import SongResponse

class DeviceRequest(BaseModel):
    device_id: str = Field(min_length=1, max_length=100)  # from the Web Playback SDK's ready event

class PlayerResponse(BaseModel):
    online: bool

class SyncRequest(BaseModel):
    playing: bool                     # the player tab is playing something right now
    ended_song_id: str | None = None  # the song that just finished, if one did

class NowPlayingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    source: Literal["request"]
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
