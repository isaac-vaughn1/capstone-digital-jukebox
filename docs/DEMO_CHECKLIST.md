# Demo Checklist

End-to-end run of the jukebox: the venue laptop plays music, and phones on the same Wi-Fi join and request songs.

**Status:** run end to end with a real phone on Wi-Fi on 2026-12-09, and it worked.

## Before the demo (once)

- [ ] **Spotify Premium** on the venue's Spotify account (the player won't play otherwise).
- [ ] **Spotify dashboard** → your app → Settings → Redirect URIs has `http://127.0.0.1:8000/spotify/callback`.
- [ ] **Spotify dashboard** → User Management lists the venue's Spotify account if it isn't the app owner's account. Development mode allows 5 accounts. Patrons never log in to Spotify, so they don't count.
- [ ] **`.env`** has `MUSIC_PROVIDER=spotify`, plus the three `SPOTIPY_*` values and `JUKEBOX_SECRET_KEY` (see `.env.example`).
- [ ] `uv sync`, then `uv run pytest` passes.

## Start the servers (venue laptop)

```bash
uv run fastapi dev src/capstone_digital_jukebox/main.py --host 0.0.0.0     # backend, port 8000
uv run python -m http.server 5500 --directory frontend                     # frontend, port 5500
```

Find the laptop's LAN IP (`ipconfig getifaddr en0` on macOS, `ipconfig` on Windows). Below it's `<LAN-IP>`. Allow the firewall prompt for private networks.

## Two addresses, on purpose

| Open | At | Why |
|---|---|---|
| **Player tab** | `http://127.0.0.1:5500/player.html` | Spotify's player needs the browser's DRM (EME), which browsers only allow on HTTPS or `127.0.0.1`/`localhost`. At `<LAN-IP>` it fails with "This browser can't play Spotify". |
| **Dashboard** | `http://<LAN-IP>:5500/venue.html` | The QR code links to the address the dashboard was opened at, so it has to be one phones can reach. |

The two addresses don't share a login (the browser stores them separately), so **log in as the owner on both**.

## Run of show

1. [ ] **Dashboard** (`<LAN-IP>`): log in as the owner. *Music Player → Spotify* says **Connected**. If not, click **Connect Spotify** and log in. This tab must be on the laptop, since the callback goes to `127.0.0.1`.
2. [ ] **Player** (`127.0.0.1`): log in, open `player.html`, click **Start Player**. It shows *Online, ready to play*, and the dashboard shows *Player: Online* within 2 seconds.
3. [ ] **Settings**: pick an ambient playlist (or allowed genres) and save.
4. [ ] **Dashboard**: **Start Session**. The QR code and join code appear. Ambient music starts within about 2 seconds, shuffled, and *Now Playing* shows it as *(ambient music)*.
5. [ ] **Phone**: scan the QR code, join, open *Request a Song*, type `locked out`, and request **Locked Out of Heaven**.
6. [ ] The request plays **when the current ambient song ends** (or press **Skip** to jump to it). The dashboard and the phone's *Queue* page both show it as requested.
7. [ ] Request 2 or 3 more from the phone. In Manage Queue, move one up and remove one.
8. [ ] Let a request **finish on its own**. The next one starts.
9. [ ] **Skip**, then **Pause** (it stays paused for more than 5 seconds) and **Resume**.
10. [ ] Skip past the last request. Ambient music comes back, continuing with songs not heard yet.
11. [ ] Rules: turn off explicit songs in Settings and request an explicit song from the phone. It's refused with a reason.
12. [ ] **Block** the phone from *Connected Patrons*. Its next request is refused. **Unblock** it.
13. [ ] **End Session**. The music stops, and the phone shows the session ended.

## If something goes wrong

| Symptom | Fix |
|---|---|
| Player: "This browser can't play Spotify" | The player was opened at `<LAN-IP>`. Open it at `127.0.0.1`. Also try without ad or privacy blocker extensions. |
| Player: "This Spotify account needs Premium" | Use a Premium account, then **Switch Spotify Account** on the dashboard. |
| "Connect Spotify on the venue dashboard first" | Click **Connect Spotify** on the dashboard, on the laptop. |
| "The venue's player isn't open…" | The player tab was closed or isn't started. Open it and click **Start Player**. |
| Song search: "Music search isn't available right now" | Spotify is down, rate limited, or the login expired. Check *Music Player → Spotify* on the dashboard. |
| Phone can't load the page | It isn't on the same Wi-Fi, the firewall blocked it, or the backend wasn't started with `--host 0.0.0.0`. |
| A request shows as playing but nothing plays | Press **Skip**. Reopening the player also replays it within about 10 seconds. |
| Spotify login page: "Invalid redirect URI" | The redirect URI in the Spotify dashboard doesn't match `.env` exactly. |
