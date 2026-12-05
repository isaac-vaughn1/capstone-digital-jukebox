from fastapi import FastAPI
from capstone_digital_jukebox.models.Session import Session

app = FastAPI()

@app.get("/health")
async def health_check():
    return {"status": "ok"}

@app.post("/venues/{venue_id}/session")
async def create_session(venue_id: str):
    session = Session(venue_id)