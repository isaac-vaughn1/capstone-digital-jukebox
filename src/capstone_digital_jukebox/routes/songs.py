from fastapi import APIRouter, Depends, HTTPException
from capstone_digital_jukebox.dependencies import get_music_provider
from capstone_digital_jukebox.schemas.SongSchema import SongResponse
from capstone_digital_jukebox.providers.ProviderInterface import ProviderInterface, MusicUnavailableError

song_router = APIRouter()

# plain def (not async) so a slow Spotify call runs on its own thread instead of holding up every other request
@song_router.get("/songs/{song_id}", response_model=SongResponse)
def get_song(song_id: str, music_provider: ProviderInterface = Depends(get_music_provider)):
    try:
        song = music_provider.get_song(song_id)
    except MusicUnavailableError as error:
        raise HTTPException(status_code=503, detail=str(error))
    if not song:
        raise HTTPException(status_code=404, detail="Song not found")
    return song

@song_router.get("/songs", response_model=list[SongResponse])
def search_songs(q: str, music_provider: ProviderInterface = Depends(get_music_provider)):
    try:
        songs = music_provider.search(q)
    except MusicUnavailableError as error:
        raise HTTPException(status_code=503, detail=str(error))
    return songs
