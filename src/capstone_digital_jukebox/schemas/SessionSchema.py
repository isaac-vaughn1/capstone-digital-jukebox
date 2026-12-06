from pydantic import BaseModel, ConfigDict

class SessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    session_id: str
    venue_id: str
    is_active: bool