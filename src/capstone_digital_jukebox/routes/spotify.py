import secrets
import time
from html import escape
from fastapi import APIRouter, Depends
from fastapi.responses import HTMLResponse
from spotipy.oauth2 import SpotifyOauthError
from capstone_digital_jukebox import spotify
from capstone_digital_jukebox.dependencies import require_role
from capstone_digital_jukebox.models.User import User
from capstone_digital_jukebox.schemas.PlayerSchema import SpotifyLoginResponse, SpotifyStatusResponse

# the venue's Spotify login. The whole app shares one account, saved in .spotify_cache
spotify_router = APIRouter(prefix="/spotify")

LOGIN_LINK_SECONDS = 10 * 60

# random state sent to Spotify -> when it stops working, so the callback only accepts logins we started
_pending_logins: dict[str, float] = {}


@spotify_router.get("/login-url", response_model=SpotifyLoginResponse)
def login_url(user: User = Depends(require_role("owner", "admin"))):
    state = secrets.token_urlsafe(16)
    _pending_logins[state] = time.time() + LOGIN_LINK_SECONDS
    return {"url": spotify.get_login_url(state)}


# Spotify sends the browser here, so there's no login token. The state proves we started it
@spotify_router.get("/callback", response_class=HTMLResponse)
def callback(state: str = "", code: str | None = None, error: str | None = None):
    expires = _pending_logins.pop(state, 0)
    if expires < time.time():
        return _page("That Spotify login link has expired. Start again from the venue dashboard.", 400)
    if error or not code:
        return _page("Spotify login was cancelled.", 400)
    try:
        spotify.finish_login(code)
    except SpotifyOauthError:
        return _page("Spotify didn't accept that login. Try again from the venue dashboard.", 400)
    return _page("Spotify is connected. You can close this tab and go back to the dashboard.")


@spotify_router.get("/status", response_model=SpotifyStatusResponse)
def status(user: User = Depends(require_role("owner", "admin"))):
    if not spotify.is_connected():
        return {"connected": False}
    me = spotify.get_client().current_user()
    return {"connected": True, "account": me.get("display_name") or me.get("id")}


def _page(message: str, status_code: int = 200) -> HTMLResponse:
    return HTMLResponse(f"<!DOCTYPE html><html><head><title>Digital Jukebox - Spotify</title></head>"
                        f"<body><p>{escape(message)}</p></body></html>", status_code=status_code)
