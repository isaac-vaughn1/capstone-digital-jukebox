from fastapi import APIRouter, Depends, HTTPException

from capstone_digital_jukebox.auth import make_token
from capstone_digital_jukebox.dependencies import get_auth_service, get_venue_service, require_user
from capstone_digital_jukebox.models.User import (
    User, UsernameTakenError, EmailTakenError, InvalidLoginError,
)
from capstone_digital_jukebox.schemas.AuthSchema import (
    SignupRequest, LoginRequest, AuthResponse, MeResponse, UserResponse, VenueResponse,
)
from capstone_digital_jukebox.services.AuthService import AuthService
from capstone_digital_jukebox.services.VenueService import VenueService

auth_router = APIRouter(prefix="/auth")


def _me(user, venue) -> dict:
    return {
        "user": UserResponse.model_validate(user),
        "venue": VenueResponse.model_validate(venue) if venue else None,
    }


@auth_router.post("/signup", status_code=201, response_model=AuthResponse)
async def sign_up(body: SignupRequest, auth_service: AuthService = Depends(get_auth_service)):
    try:
        user, venue = auth_service.sign_up(body.username, body.email, body.password,
                                           body.role, body.venue_name)
    except UsernameTakenError:
        raise HTTPException(status_code=409, detail="That username is taken")
    except EmailTakenError:
        raise HTTPException(status_code=409, detail="That email already has an account")
    return {"token": make_token(user.user_id), **_me(user, venue)}


@auth_router.post("/login", status_code=200, response_model=AuthResponse)
async def log_in(body: LoginRequest,
                 auth_service: AuthService = Depends(get_auth_service),
                 venue_service: VenueService = Depends(get_venue_service)):
    try:
        user = auth_service.log_in(body.username, body.password)
    except InvalidLoginError:
        raise HTTPException(status_code=401, detail="Wrong username or password")
    return {"token": make_token(user.user_id), **_me(user, venue_service.get_my_venue(user))}


@auth_router.get("/me", status_code=200, response_model=MeResponse)
async def me(user: User = Depends(require_user),
             venue_service: VenueService = Depends(get_venue_service)):
    return _me(user, venue_service.get_my_venue(user))
