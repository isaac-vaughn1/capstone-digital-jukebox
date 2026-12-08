# Digital Jukebox API

Base URL when running locally: `http://127.0.0.1:8000`

Run the server from the project root:

```bash
uv run fastapi dev src/capstone_digital_jukebox/main.py
```

Interactive docs are then available at `http://127.0.0.1:8000/docs`.

Only requests that say they take a JSON body do so. Send it with the header `Content-Type: application/json`.

## Logging in

`POST /auth/login` (or `/auth/signup`) gives back a `token`. Send it on later requests as the header
`Authorization: Bearer <token>`. Tokens last 12 hours. Logging out just means the frontend forgets the token.

| Status | Meaning |
|---|---|
| 401 | No token, or it's expired / fake: `{ "detail": "You need to log in" }` |
| 403 | Logged in but not allowed: `{ "detail": "You don't have permission to do that" }` or `"You can only manage your own venue"` |

Who can do what: starting and ending a session needs the venue's owner (or an admin). `/admin/*` needs an admin.
Viewing a session, searching songs and adding to the queue don't need a login (guests).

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
| `POST /auth/signup` | Make a patron or owner account |
| `POST /auth/login` | Log in and get a token |
| `GET /auth/me` | Get the logged in user (and their venue, for owners) |
| `GET /admin/venues/pending` | List venues waiting for approval (admin) |
| `POST /admin/venues/{venue_id}/approve` | Approve a venue (admin) |
| `POST /admin/venues/{venue_id}/reject` | Reject a venue (admin) |
| `DELETE /sessions/{session_id}/queue/{item_id}` | Remove a waiting song (owner) |
| `PATCH /sessions/{session_id}/queue/{item_id}` | Move a waiting song (owner) |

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

The seeded demo venue has `venue_id` 1 and is already approved, so `POST /venues/1/session` works on a fresh database once you're logged in as `demo_owner`.

### Start a session

`POST /venues/{venue_id}/session`

| Status | Meaning | Body |
|---|---|---|
| 201 | Session started | Session object with `is_active: true` |
| 401 | Not logged in | `{ "detail": "You need to log in" }` |
| 403 | Logged in as a patron, or as an owner of a different venue | `{ "detail": "You don't have permission to do that" }` or `{ "detail": "You can only manage your own venue" }` |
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
| 401 | Not logged in | `{ "detail": "You need to log in" }` |
| 403 | Logged in as a patron, or as an owner of a different venue | `{ "detail": "You don't have permission to do that" }` or `{ "detail": "You can only manage your own venue" }` |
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
  "item_id": 1,
  "session_id": 1,
  "song": {
    "song_id": "fake-1",
    "title": "Fake Song 1",
    "artist": "Fake Artist 1",
    "album": "Fake Album 1",
    "album_art_url": null,
    "duration_seconds": 181,
    "is_explicit": false,
    "genres": ["fake genre"]
  },
  "status": "queued",
  "position": 1,
  "added_at": "2026-12-06T22:35:11Z"
}
```

| Field | Type | Notes |
|---|---|---|
| `item_id` | integer | Identifies this entry, not the song. Assigned by the database |
| `session_id` | integer | The session the item belongs to |
| `song` | object | A song object, as described under Songs |
| `status` | string | `queued` while waiting, `removed` after an owner removes it |
| `position` | integer or null | Place in line, 1 = next. `null` once it stops waiting |
| `added_at` | string | UTC timestamp |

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

Returns only items with status `queued`, in line order (`position`).

| Status | Meaning | Body |
|---|---|---|
| 200 | Queue returned | List of queue item objects, empty (`[]`) if nothing is queued |
| 404 | No session has this ID | `{ "detail": "Session not found" }` |
| 422 | `session_id` is not an integer | Validation error, as shown under Errors |

An ended session's queue can still be viewed, but it's empty. Ending a session removes the waiting songs. Songs cannot be added to it.

### Remove a song from the queue

`DELETE /sessions/{session_id}/queue/{item_id}`. Needs the venue's owner (or an admin) logged in.

| Status | Meaning | Body |
|---|---|---|
| 200 | Song removed | Queue item object with `status: "removed"` |
| 401 / 403 | Not logged in / not this venue's owner | See Logging in |
| 404 | No session has this ID | `{ "detail": "Session not found" }` |
| 404 | No item with this ID in this session | `{ "detail": "Queue item not found" }` |
| 409 | The session has ended | `{ "detail": "Session has already ended" }` |
| 409 | The song is playing, played or already removed | `{ "detail": "That song isn't waiting in the queue" }` |

If the request was paid for, the payment is refunded.

### Move a song in the queue

`PATCH /sessions/{session_id}/queue/{item_id}`. Needs the venue's owner (or an admin) logged in.

Request body:

```json
{ "position": 1 }
```

1 moves it to the front. A number past the end moves it to the back.

| Status | Meaning | Body |
|---|---|---|
| 200 | Song moved | The whole queue in its new order (list of queue item objects) |
| 422 | `position` is missing or less than 1 | Validation error, as shown under Errors |

The other statuses are the same as for removing a song.

## Health check

`GET /health` returns 200 with `{ "status": "ok" }`.

## Current limitations

- Sessions and queues are stored in the SQLite database and survive a server restart.
- Songs come from a fake provider until Spotify is connected.
