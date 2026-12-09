from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

class BanRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=200)
    minutes: int | None = Field(default=None, ge=1)  # leave out to block for good

class BanResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    ban_id: int
    patron_id: int | None = None
    display_name: str
    reason: str
    expires_at: datetime | None = None
    created_at: datetime
    is_active: bool
