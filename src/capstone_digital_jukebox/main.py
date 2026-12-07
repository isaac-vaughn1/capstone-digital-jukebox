from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from capstone_digital_jukebox.routes.sessions import session_router
from capstone_digital_jukebox.routes.songs import song_router

app = FastAPI()
app.include_router(session_router)
app.include_router(song_router)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

@app.get("/health")
async def health_check():
    return {"status": "ok"}

