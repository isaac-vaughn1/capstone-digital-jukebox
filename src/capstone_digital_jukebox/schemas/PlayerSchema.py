from pydantic import BaseModel, Field

class DeviceRequest(BaseModel):
    device_id: str = Field(min_length=1, max_length=100)  # from the Web Playback SDK's ready event

class PlayerResponse(BaseModel):
    online: bool

class PlayerTokenResponse(BaseModel):
    access_token: str

class SpotifyStatusResponse(BaseModel):
    connected: bool
    account: str | None = None

class SpotifyLoginResponse(BaseModel):
    url: str
