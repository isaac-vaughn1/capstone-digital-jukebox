# Digital Jukebox API

Base URL when running locally: `http://127.0.0.1:8000`

Run the server from the project root:

```bash
uv run fastapi dev src/capstone_digital_jukebox/main.py
```

Interactive docs are then available at `http://127.0.0.1:8000/docs`.

Only requests that say they take a JSON body do so. Send it with the header `Content-Type: application/json`.

## Endpoints

| Method and path | Purpose |
|---|---|
| `POST /venues/{venue_id}/session` | Start a session |
| `GET /venues/{venue_id}/session` | Get a venue's active session |
| `POST /sessions/{session_id}/end` | End a session |
| `GET /songs?q={text}` | Search for songs |
| `GET /songs/{song_id}` | Get one song |
| `POST /sessions/{session_id}/queue` | Add a song to a session's queue |
| `GET /sessions/{session_id}/queue` | View a session's queue |
| `GET /health` | Health check |

## Errors

404 and 409 errors look like this:

```json
{ "detail": "Session not found" }
```

A 422 (a required parameter or body field is missing, or a value has the wrong type) has a list in `detail`. `loc` says which one, for example `["query", "q"]` for the search text or `["body", "song_id"]` for a queue request:

```json
{
  "detail": [
    { "type": "missing", "loc": ["query", "q"], "msg": "Field required", "input": null }
  ]
}
```

`venue_id` and `session_id` in a URL must be integers. Anything else, such as `/sessions/abc/queue`, returns a 422 with `loc` set to `["path", "session_id"]` and `"type": "int_parsing"`. `song_id` is a string.

## Sessions

### Session object

Every successful session request returns this shape:

```json
{
  "session_id": 1,
  "venue_id": 1,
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
  "album": "Fake Album 1",
  "album_art_url": null,
  "duration_seconds": 181,
  "is_explicit": false,
  "genres": ["fake genre"]
}
```

| Field | Type | Notes |
|---|---|---|
| `song_id` | string | Spotify track ID (fake IDs for now) |
| `title` | string | |
| `artist` | string | |
| `album` | string or null | |
| `album_art_url` | string or null | Cover image link |
| `duration_seconds` | integer | Length in seconds |
| `is_explicit` | boolean | |
| `genres` | list of strings | Lowercase; can be empty |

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

## Queue

Each session has its own queue. The same song can be in a queue more than once, and every request creates a separate queue item with its own `item_id`.

### Queue item object

```json
{
  "item_id": "4f46fe43-67c0-427d-bb7f-f833eb5b5f6b",
  "session_id": 1,
  "song": {
    "song_id": "fake-1",
    "title": "Fake Song 1",
    "artist": "Fake Artist 1",
    "genre": "Fake Genre",
    "duration": 181.0,
    "is_explicit": false
  },
  "status": "queued",
  "added_at": "2026-12-06T22:35:11.370960Z"
}
```

| Field | Type | Notes |
|---|---|---|
| `item_id` | string | Identifies this entry, not the song. Currently a UUID string, which may become an integer when queues move to the database |
| `session_id` | integer | The session the item belongs to |
| `song` | object | A song object, as described under Songs |
| `status` | string | `queued` for everything the API returns today |
| `added_at` | string | UTC timestamp. Items are listed oldest first |

### Add a song to the queue

`POST /sessions/{session_id}/queue`

Request body:

```json
{ "song_id": "fake-1" }
```

Use a `song_id` from `GET /songs?q=...`.

| Status | Meaning | Body |
|---|---|---|
| 201 | Song added to the end of the queue | Queue item object |
| 404 | No session has this ID | `{ "detail": "Session not found" }` |
| 404 | No song has this ID | `{ "detail": "Song not found" }` |
| 409 | The session has ended | `{ "detail": "Session has already ended" }` |
| 422 | The body is missing or has no `song_id`, or `session_id` is not an integer | Validation error, as shown under Errors |

### View a session's queue

`GET /sessions/{session_id}/queue`

Returns only items with status `queued`, oldest first.

| Status | Meaning | Body |
|---|---|---|
| 200 | Queue returned | List of queue item objects, empty (`[]`) if nothing is queued |
| 404 | No session has this ID | `{ "detail": "Session not found" }` |
| 422 | `session_id` is not an integer | Validation error, as shown under Errors |

The queue of an ended session can still be viewed. Songs cannot be added to it.

## Health check

`GET /health` returns 200 with `{ "status": "ok" }`.

## Current limitations

- Sessions are stored in the SQLite database and survive a server restart. **Queues are held in memory** and are lost when the server restarts or reloads, so a restored session starts with an empty queue.
- Songs come from a fake provider until Spotify is connected.
- There is no login or permission check yet. Anyone can start or end any venue's session
- CORS is not configured, so a browser app served from a different origin (including a different port) cannot call the API directly yet.
