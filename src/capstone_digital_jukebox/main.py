from fastapi import FastAPI
from capstone_digital_jukebox.routes.sessions import session_router
from capstone_digital_jukebox.routes.songs import song_router
from capstone_digital_jukebox.routes.queue import queue_router

app = FastAPI()
app.include_router(session_router)
app.include_router(song_router)
app.include_router(queue_router)

@app.get("/health")
async def health_check():
    return {"status": "ok"}

