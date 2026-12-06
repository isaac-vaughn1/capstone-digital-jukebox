from fastapi import APIRouter, Depends, HTTPException
from capstone_digital_jukebox.dependencies import get_music_provider
from capstone_digital_jukebox.schemas.SongSchema import SongResponse
from capstone_digital_jukebox.providers.ProviderInterface import ProviderInterface

song_router = APIRouter()

@song_router.get("/songs/{song_id}", response_model=SongResponse)
async def get_song(song_id: str, music_provider: ProviderInterface = Depends(get_music_provider)):
    song = music_provider.get_song(song_id)
    if not song:
        raise HTTPException(status_code=404, detail="Song not found")
    return song

@song_router.get("/songs", response_model=list[SongResponse])
async def search_songs(q: str, music_provider: ProviderInterface = Depends(get_music_provider)):
    songs = music_provider.search(q)
    return songs