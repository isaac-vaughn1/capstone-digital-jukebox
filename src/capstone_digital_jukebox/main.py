from fastapi import FastAPI
from capstone_digital_jukebox.models.Session import Session
from capstone_digital_jukebox.routes.sessions import session_router

app = FastAPI()
app.include_router(session_router)

@app.get("/health")
async def health_check():
    return {"status": "ok"}

