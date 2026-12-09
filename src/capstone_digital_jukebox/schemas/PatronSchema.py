from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

class JoinRequest(BaseModel):
    client_token: str | None = Field(default=None, min_length=8, max_length=64)

class LeaveRequest(BaseModel):
    client_token: str = Field(min_length=8, max_length=64)

class JoinResponse(BaseModel):
    session_id: int
    venue_id: int
    venue_name: str | None = None
    patron_id: int
    client_token: str
    display_name: str

class PatronResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    patron_id: int
    display_name: str
    status: str
    connected_at: datetime
