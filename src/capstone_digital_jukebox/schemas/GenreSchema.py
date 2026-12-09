from pydantic import BaseModel

class GenreCheckResponse(BaseModel):
    name: str     # lowercase with single spaces, the way it would be saved
    exists: bool  # Spotify has songs in this genre
