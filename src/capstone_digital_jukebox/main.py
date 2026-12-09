from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from capstone_digital_jukebox.db import init_db
from capstone_digital_jukebox.routes.sessions import session_router
from capstone_digital_jukebox.routes.songs import song_router
from capstone_digital_jukebox.routes.queue import queue_router
from capstone_digital_jukebox.routes.auth import auth_router
from capstone_digital_jukebox.routes.admin import admin_router
from capstone_digital_jukebox.routes.patrons import patron_router
from capstone_digital_jukebox.routes.bans import ban_router
from capstone_digital_jukebox.routes.settings import settings_router
from capstone_digital_jukebox.routes.spotify import spotify_router
from capstone_digital_jukebox.routes.player import player_router
from capstone_digital_jukebox.routes.ambient import ambient_router
from capstone_digital_jukebox.routes.genres import genre_router


@asynccontextmanager
async def lifespan(app):
    init_db()
    yield

# lifespan runs init_db() once when the server starts so the tables exist before the first request
app = FastAPI(lifespan=lifespan)
app.include_router(session_router)
app.include_router(song_router)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.include_router(queue_router)
app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(patron_router)
app.include_router(ban_router)
app.include_router(settings_router)
app.include_router(spotify_router)
app.include_router(player_router)
app.include_router(ambient_router)
app.include_router(genre_router)

@app.get("/health")
async def health_check():
    return {"status": "ok"}

