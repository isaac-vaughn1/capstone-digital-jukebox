from pydantic import BaseModel, ConfigDict, Field

class SettingsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    paid_mode: bool
    song_price_cents: int
    queue_limit: int
    explicit_allowed: bool
    repeat_cooldown_minutes: int
    allow_untagged_songs: bool
    ambient_playlist_id: int | None = None
    allowed_genres: list[str]

class SettingsUpdate(BaseModel):
    """Leave out anything you aren't changing"""
    paid_mode: bool | None = None
    song_price_cents: int | None = Field(default=None, ge=0)
    queue_limit: int | None = Field(default=None, ge=1)
    explicit_allowed: bool | None = None
    repeat_cooldown_minutes: int | None = Field(default=None, ge=0)
    allow_untagged_songs: bool | None = None
    allowed_genres: list[str] | None = None  # [] = every genre is allowed
