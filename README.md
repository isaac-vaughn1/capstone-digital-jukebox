# Digital Jukebox

A jukebox web app for bars and cafes. Patrons scan a QR code, search songs, and request them into a live queue

## Setup

You need [uv](https://docs.astral.sh/uv/). It installs the right Python version and extras

```powershell
uv sync
```

Copy `.env.example` to `.env` and fill it in. `JUKEBOX_SECRET_KEY` signs login tokens; make one with `uv run python -c "import secrets; print(secrets.token_hex(32))"`

## Run the tests

```powershell
uv run pytest
```

## Run the app

```powershell
uv run fastapi dev src/capstone_digital_jukebox/main.py
```

Open http://127.0.0.1:8000/docs to try all the endpoints

## Run the frontend

Keep the backend running (above), then in a second terminal:

```powershell
uv run python -m http.server 5500 --directory frontend
```

Open http://127.0.0.1:5500

### Try it on a phone

1. Run the backend so other devices can reach it: `uv run fastapi dev src/capstone_digital_jukebox/main.py --host 0.0.0.0`. The `http.server` command above already listens on every address
2. Allow the Windows firewall prompt for private networks
3. Find this computer's IP with `ipconfig` (IPv4 Address) and open `http://<your-ip>:5500`, not 127.0.0.1, so the QR code points at your computer
4. Scan the QR code with a phone on the same Wi-Fi or hotspot

## Database

The app uses SQLite. `jukebox.db` is created in the project root the first time the server starts, using `database/schema.sql` plus the demo logins in `database/seed.sql`.

Demo data (every password is `password`):

| Username | Role | Notes |
|---|---|---|
| demo_admin | admin | approves venues |
| demo_owner | owner | owns **Demo Bar** (venue_id `1`), already approved |
| demo_fan | patron | |

Log in at `login.html` with any of these, or in `/docs` call `POST /auth/login`, click **Authorize** and paste the `token`.

To try a session log in as `demo_owner`, then call `POST /venues/1/session` in `/docs`, or use `venue.html` (see Run the frontend).

**Reset the database:** stop the server, delete `jukebox.db`, and start the server again. Do this after any change to `schema.sql`.

To browse the data, open `jukebox.db` with the SQLite Viewer extension in VS Code or with DB Browser for SQLite.
