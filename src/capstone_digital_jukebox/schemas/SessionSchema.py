from pydantic import BaseModel, ConfigDict

class SessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    session_id: int
    venue_id: int
    qr_code: str | None = None
    is_active: bool
