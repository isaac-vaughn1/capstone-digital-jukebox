from fastapi import APIRouter, Depends, HTTPException, Query
from capstone_digital_jukebox.dependencies import get_genre_service, require_role
from capstone_digital_jukebox.providers.ProviderInterface import MusicUnavailableError
from capstone_digital_jukebox.services.GenreService import GenreService
from capstone_digital_jukebox.schemas.GenreSchema import GenreCheckResponse

# genre names for the settings page. Spotify has no genre list, so we keep our own
genre_router = APIRouter(prefix="/genres", dependencies=[Depends(require_role("owner", "admin"))])

@genre_router.get("", response_model=list[str])
def search_genres(q: str = "", genre_service: GenreService = Depends(get_genre_service)):
    return genre_service.search(q)

@genre_router.get("/check", response_model=GenreCheckResponse)
def check_genre(name: str = Query(min_length=1, max_length=100),
                genre_service: GenreService = Depends(get_genre_service)):
    try:
        clean, exists = genre_service.check(name)
    except MusicUnavailableError as error:
        raise HTTPException(status_code=503, detail=str(error))
    return {"name": clean, "exists": exists}
