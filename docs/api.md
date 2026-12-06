# Digital Jukebox API

Base URL when running locally: `http://127.0.0.1:8000`

Run the server from the project root:

```bash
uv run fastapi dev src/capstone_digital_jukebox/main.py
```

Interactive docs are then available at `http://127.0.0.1:8000/docs`.

None of these requests takes a request body.

## Endpoints

| Method and path | Purpose |
|---|---|
| `POST /venues/{venue_id}/session` | Start a session |
| `GET /venues/{venue_id}/session` | Get a venue's active session |
| `POST /sessions/{session_id}/end` | End a session |
| `GET /songs?q={text}` | Search for songs |
| `GET /songs/{song_id}` | Get one song |
| `GET /health` | Health check |

## Errors

404 and 409 errors look like this:

```json
{ "detail": "Session not found" }
```

A 422 (a required parameter is missing) has a list in `detail`:

```json
{
  "detail": [
    { "type": "missing", "loc": ["query", "q"], "msg": "Field required", "input": null }
  ]
}
```

## Sessions

### Session object

Every successful session request returns this shape:

```json
{
  "session_id": "1",
  "venue_id": "1",
  "qr_code": "k3J9xQ2mWv8bT1aZ",
  "is_active": true
}
```

| Field | Type | Notes |
|---|---|---|
| `session_id` | integer | Assigned by the database |
| `venue_id` | integer | The value from the URL used to start the session |
| `qr_code` | string | Random join token for the QR link |
| `is_active` | boolean | `false` once the session has ended |

The seeded demo venue has `venue_id` 1 and is already approved, so `POST /venues/1/session` works on a fresh database.

### Start a session

`POST /venues/{venue_id}/session`

| Status | Meaning | Body |
|---|---|---|
| 201 | Session started | Session object with `is_active: true` |
| 409 | The venue already has an active session | `{ "detail": "Session already exists for this venue" }` |
| 409 | The venue isn't approved or doesn't exist | `{ "detail": "Venue must be approved before starting a session" }` |

### Get a venue's active session

`GET /venues/{venue_id}/session`

| Status | Meaning | Body |
|---|---|---|
| 200 | The venue has an active session | Session object with `is_active: true` |
| 404 | The venue has no active session | `{ "detail": "Session not found" }` |

### End a session

`POST /sessions/{session_id}/end`

| Status | Meaning | Body |
|---|---|---|
| 200 | Session ended | Session object with `is_active: false` |
| 404 | No session has this ID | `{ "detail": "Session not found" }` |
| 409 | The session has already ended | `{ "detail": "Session has already ended" }` |

An ended session cannot be restarted. Start a new one for the venue, which gets a new `session_id`.

## Songs

### Song object

```json
{
  "song_id": "fake-1",
  "title": "Fake Song 1",
  "artist": "Fake Artist 1",
  "genre": "Fake Genre",
  "duration": 181.0,
  "is_explicit": false
}
```

| Field | Type | Notes |
|---|---|---|
| `song_id` | string | Identifies the song |
| `title` | string | |
| `artist` | string | |
| `genre` | string | |
| `duration` | number | Length in seconds |
| `is_explicit` | boolean | |

### Search for songs

`GET /songs?q={text}`

Matches part of a title or artist name, ignoring case. Leading and trailing spaces are ignored. URL-encode the search text.

| Status | Meaning | Body |
|---|---|---|
| 200 | Search ran | List of song objects. Empty (`[]`) if nothing matches or `q` is blank |
| 422 | `q` is missing | Validation error, as shown under Errors |

### Get one song

`GET /songs/{song_id}`

| Status | Meaning | Body |
|---|---|---|
| 200 | Song found | Song object |
| 404 | No song has this ID | `{ "detail": "Song not found" }` |

### Test data

Songs are currently fake, until Spotify is connected. There are five, with IDs `fake-0` to `fake-4`:

- Titles are `Fake Song 0` to `Fake Song 4`.
- Artists alternate between `Fake Artist 0` and `Fake Artist 1`.
- The even-numbered songs are explicit.

Don't rely on this ID format, since real IDs will look different.

## Health check

`GET /health` returns 200 with `{ "status": "ok" }`.

## Current limitations

- There is no login or permission check yet. Anyone can start or end any venue's session
- CORS is not configured, so a browser app served from a different origin (including a different port) cannot call the API directly yet.
