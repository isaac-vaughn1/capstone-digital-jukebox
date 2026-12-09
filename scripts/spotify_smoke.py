"""Try the spotify package against the live API and print what comes back

Run from the project root with the backend stopped (the login uses port 8000):
    uv run python scripts/spotify_smoke.py "locked out"
"""

import sys
import traceback

from capstone_digital_jukebox import spotify
from capstone_digital_jukebox.spotify.client import get_client


def step(name, action):
    print(f"\n== {name}")
    try:
        result = action()
        print("ok")
        return result
    except Exception:
        traceback.print_exc(limit=2)
        return None


def main():
    query = sys.argv[1] if len(sys.argv) > 1 else "locked out"

    me = step("log in", lambda: spotify.create_client().current_user())
    if me is None:
        return
    print(f"account: {me.get('display_name')}  product: {me.get('product', '(field missing)')}")

    songs = step(f"search '{query}'", lambda: spotify.search(query))
    for song in songs or []:
        print(f"  {song['title']} - {song['artist']}  ({song['song_id']})")
    if not songs:
        return

    first = songs[0]
    track = step("get one track", lambda: get_client().track(first["song_id"], market="US"))
    if track:
        print(f"  keys: {sorted(track.keys())}")

    genres = step("artist genres", lambda: spotify.get_artist_genres(first["primary_artist_id"]))
    print(f"  genres: {genres}")

    playlists = step("my playlists", spotify.get_venue_playlists)
    for playlist in (playlists or [])[:5]:
        print(f"  {playlist['name']}  ({playlist['id']}, {playlist['total_tracks']} songs)")

    if playlists:
        items = step(f"songs in '{playlists[0]['name']}'", lambda: spotify.get_playlist_songs(playlists[0]["id"]))
        for song in (items or [])[:5]:
            print(f"  {song['title']} - {song['artist']}")

    step("genre search 'genre:pop'", lambda: [print(f"  {s['title']} - {s['artist']}")
                                             for s in spotify.search("genre:pop")])


if __name__ == "__main__":
    main()
