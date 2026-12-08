from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class SignupRequest(BaseModel):
    username: str = Field(min_length=3, max_length=30)
    email: str = Field(min_length=3, max_length=254)  # plain str, EmailStr needs an extra package
    password: str = Field(min_length=6)
    role: Literal["patron", "owner"] = "patron"     # nobody can sign up as admin
    venue_name: str | None = None

    @model_validator(mode="after")
    def owners_need_a_venue(self):
        if self.role == "owner" and not (self.venue_name and self.venue_name.strip()):
            raise ValueError("venue_name is required when role is owner")
        return self


class LoginRequest(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    user_id: int
    username: str
    email: str
    role: str
    # no password_hash here on purpose


class VenueResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    venue_id: int
    owner_id: int
    name: str
    status: str


class PendingVenueResponse(VenueResponse):
    owner_username: str
    owner_email: str


class MeResponse(BaseModel):
    user: UserResponse
    venue: VenueResponse | None = None


class AuthResponse(MeResponse):
    token: str
