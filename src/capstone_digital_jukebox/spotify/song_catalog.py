import logging
from spotipy.exceptions import SpotifyException
from .client import get_client


#normalized song data for the frontend/db
def _song_dict(item: dict) -> dict:
    return {
        "song_id": item["id"],
        "uri": item["uri"],
        "title": item["name"],
        "artist": ", ".join(a["name"] for a in item["artists"]),
        "primary_artist": item["artists"][0]["name"] if item["artists"] else None,
        "primary_artist_id": item["artists"][0]["id"] if item["artists"] else None,
        "album": item["album"]["name"],
        "duration_ms": item["duration_ms"],
        "explicit_flag": item["explicit"],
        "album_art_url": item["album"]["images"][0]["url"] if item["album"]["images"] else None,
    }


#searches spotify's catalog and returns normalized song data for the frontend/db
def search(query: str, limit: int = 10) -> list[dict]:
    #avoid unnecessary api calls on empty or whitespace-only searches
    if not query.strip():
        return []

    sp = get_client()
    try:
        results = sp.search(q=query, type="track", limit=limit, market="US")
        return [_song_dict(item) for item in results.get("tracks", {}).get("items", [])]
    except SpotifyException as e:
        logging.error(f"Spotify search failed for '{query}' (HTTP {e.http_status}): {e.msg}")
        raise


#one track by id, None if spotify doesn't know it
def get_track(track_id: str) -> dict | None:
    sp = get_client()
    try:
        return _song_dict(sp.track(track_id, market="US"))
    except SpotifyException as e:
        if e.http_status in (400, 404):
            return None
        logging.error(f"Failed to fetch track {track_id} (HTTP {e.http_status}): {e.msg}")
        raise


#spotify no longer sends genres, so check with a search scoped to this song and genre
def has_genre(title: str, artist: str, genre: str) -> bool:
    sp = get_client()
    clean = lambda text: text.replace('"', "")
    query = f'track:"{clean(title)}" artist:"{clean(artist)}" genre:"{clean(genre)}"'
    try:
        return bool(sp.search(q=query, type="track", limit=1, market="US")["tracks"]["items"])
    except SpotifyException as e:
        logging.error(f"Genre check failed for '{title}' / {genre} (HTTP {e.http_status}): {e.msg}")
        raise


#fetches genre tags for an artist (spotify attaches genres to artists, not songs)
def get_artist_genres(artist_id: str) -> list[str]:
    sp = get_client()
    try:
        return sp.artist(artist_id).get("genres", [])
    except SpotifyException as e:
        logging.error(f"Failed to fetch genres for artist {artist_id} (HTTP {e.http_status}): {e.msg}")
        raise


#returns the venue owner's playlists for the ambient music dropdown
def get_venue_playlists(limit: int = 50) -> list[dict]:
    sp = get_client()
    try:
        playlists = sp.current_user_playlists(limit=limit).get("items", [])
        return [
            {
                "id": p["id"],
                "name": p["name"],
                # handles both spotify's newer "items" key and legacy "tracks" key
                "total_tracks": (p.get("items") or p.get("tracks") or {}).get("total", 0),
            }
            for p in playlists
        ]
    except SpotifyException as e:
        logging.error(f"Failed to fetch venue playlists (HTTP {e.http_status}): {e.msg}")
        raise


#pulls playable songs from user selected ambient playlist for when the queue is empty
def get_playlist_songs(playlist_id: str) -> list[dict]:
    sp = get_client()
    try:
        entries = sp.playlist_items(playlist_id, market="US").get("items", [])
        return [
            {
                "song_id": entry["track"]["id"],
                "title": entry["track"]["name"],
                "artist": ", ".join(a["name"] for a in entry["track"]["artists"]),
                "album": entry["track"]["album"]["name"],
                "duration_s": entry["track"]["duration_ms"] // 1000,
                "uri": entry["track"]["uri"],
            }
            for entry in entries
            #skip unavailable files that don't have a playable spotify uri
            if entry.get("track") and entry["track"].get("uri")
        ]
    except SpotifyException as e:
        logging.error(f"Failed to fetch songs for playlist {playlist_id} (HTTP {e.http_status}): {e.msg}")
        raise