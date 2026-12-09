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

Who can do what: starting and ending a session, and banning and unbanning patrons, need the venue's owner (or an admin). `/admin/*` needs an admin.
Viewing a session and searching songs don't need a login (guests). Adding to the queue needs a `client_token` from joining the session, but no login.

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
| `GET /sessions/{session_id}/my-requests` | View the songs a patron requested in a session |
| `GET /health` | Health check |
| `POST /auth/signup` | Make a patron or owner account |
| `POST /auth/login` | Log in and get a token |
| `GET /auth/me` | Get the logged in user (and their venue, for owners) |
| `GET /admin/venues/pending` | List venues waiting for approval (admin) |
| `POST /admin/venues/{venue_id}/approve` | Approve a venue (admin) |
| `POST /admin/venues/{venue_id}/reject` | Reject a venue (admin) |
| `DELETE /sessions/{session_id}/queue/{item_id}` | Remove a waiting song (owner) |
| `PATCH /sessions/{session_id}/queue/{item_id}` | Move a waiting song (owner) |
| `POST /join/{code}` | Join a session with its join code |
| `POST /sessions/{session_id}/leave` | Leave a session (patron) |
| `GET /sessions/{session_id}/patrons` | List the patrons connected to a session (owner) |
| `POST /sessions/{session_id}/patrons/{patron_id}/ban` | Ban a patron (owner) |
| `GET /venues/{venue_id}/bans` | List a venue's current bans (owner) |
| `DELETE /venues/{venue_id}/bans/{ban_id}` | Lift a ban (owner) |
| `GET /venues/{venue_id}/settings` | Get a venue's settings (owner) |
| `PATCH /venues/{venue_id}/settings` | Change a venue's settings (owner) |
| `GET /spotify/status` | Whether the Spotify account is connected (owner) |
| `GET /spotify/login-url` | Link to Spotify's login page (owner) |
| `GET /spotify/callback` | Where Spotify sends the browser after logging in |
| `GET /venues/{venue_id}/player` | Whether the venue's player tab is online (owner) |
| `GET /venues/{venue_id}/player/token` | Spotify token for the player tab (owner) |
| `PUT /venues/{venue_id}/player/device` | Register the player tab's Spotify device (owner) |
| `DELETE /venues/{venue_id}/player/device` | Mark the player tab offline (owner) |
| `POST /venues/{venue_id}/player/sync` | The player tab checks in, and the back end starts or advances songs (owner) |
| `POST /sessions/{session_id}/player/skip` | Skip the playing song (owner) |
| `POST /sessions/{session_id}/player/pause` | Pause the player (owner) |
| `POST /sessions/{session_id}/player/resume` | Resume the player (owner) |
| `GET /sessions/{session_id}/now-playing` | The request playing right now |
| `GET /venues/{venue_id}/spotify/playlists` | The Spotify account's playlists, for the ambient dropdown (owner) |
| `GET /venues/{venue_id}/ambient` | The venue's ambient playlist (owner) |
| `PUT /venues/{venue_id}/ambient` | Pick or clear the ambient playlist (owner) |
| `GET /genres?q={text}` | Genre names containing the text, for the settings page (owner) |
| `GET /genres/check?name={name}` | Whether Spotify has songs in a genre (owner) |

## Errors

404, 409 and 503 errors look like this:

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
  "qr_code": "K7M2QX",
  "is_active": true
}
```

| Field | Type | Notes |
|---|---|---|
| `session_id` | integer | Assigned by the database |
| `venue_id` | integer | The value from the URL used to start the session |
| `qr_code` | string or null | The 6-character join code (used in the QR link). `null` from `GET /venues/{venue_id}/session` unless you're the venue's owner or an admin |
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

Anyone can call this, but only the venue's owner (or an admin) gets the `qr_code`. Everyone else gets `"qr_code": null`, so people can't join a session from home by guessing the venue ID.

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

## Patrons

A patron is one browser (or phone) connected to a session. Guests don't need an account.

### Join a session

`POST /join/{code}`

`code` is the session's join code from the QR link or the sign. Case doesn't matter.

Request body (optional):

```json
{ "client_token": "q9Vd2kX7pLm3RzT0aB4yWg" }
```

Leave `client_token` out the first time. The response gives you one: save it and send it back on later joins and song requests so you stay the same patron. If the request has a login token (see Logging in), the account is attached to the patron.

```json
{
  "session_id": 1,
  "venue_id": 1,
  "venue_name": "Demo Bar",
  "patron_id": 4,
  "client_token": "q9Vd2kX7pLm3RzT0aB4yWg",
  "display_name": "Guest #4"
}
```

`display_name` is the username for logged in patrons, otherwise `Guest #<patron_id>`.

| Status | Meaning | Body |
|---|---|---|
| 200 | Joined (or joined again) | The object above |
| 403 | This browser or account is banned at the venue | `{ "detail": "You've been blocked at this venue" }` |
| 404 | No session has this code | `{ "detail": "That join code doesn't match a session" }` |
| 409 | The session has ended | `{ "detail": "That session has ended" }` |
| 422 | `client_token` is shorter than 8 or longer than 64 characters | Validation error, as shown under Errors |

### Leave a session

`POST /sessions/{session_id}/leave`

Request body:

```json
{ "client_token": "q9Vd2kX7pLm3RzT0aB4yWg" }
```

Takes the patron off the connected patrons list and returns `{ "left": true }`. Songs they requested stay in the queue. Joining again with the same `client_token` gives back the same patron.

| Status | Meaning | Body |
|---|---|---|
| 200 | Left the session | `{ "left": true }` |
| 404 | No session has this ID | `{ "detail": "Session not found" }` |
| 404 | No patron with this `client_token` in this session | `{ "detail": "Patron not found" }` |
| 422 | `client_token` is missing, or shorter than 8 or longer than 64 characters | Validation error, as shown under Errors |

### List connected patrons

`GET /sessions/{session_id}/patrons`. Needs the venue's owner (or an admin) logged in.

```json
[
  { "patron_id": 4, "display_name": "Guest #4", "status": "guest", "connected_at": "2026-12-07T21:04:10Z" }
]
```

| Field | Type | Notes |
|---|---|---|
| `patron_id` | integer | |
| `display_name` | string | Username, or `Guest #<patron_id>` |
| `status` | string | `guest` or `logged_in` |
| `connected_at` | string | UTC timestamp of when they first joined |

| Status | Meaning | Body |
|---|---|---|
| 200 | Patrons returned | List of patron objects, empty (`[]`) if nobody has joined |
| 401 / 403 | Not logged in / not this venue's owner | See Logging in |
| 404 | No session has this ID | `{ "detail": "Session not found" }` |

## Bans

The venue's owner can ban a patron. A ban covers the patron's browser (`client_token`) and, if they were logged in, their account, at every session of that venue. A banned patron can't join or request songs. Banning also removes them from the connected patrons list. Their songs already in the queue stay until the owner removes them.

### Ban object

```json
{
  "ban_id": 1,
  "patron_id": 4,
  "display_name": "Guest #4",
  "reason": "Blocked by staff",
  "expires_at": "2026-12-08T23:04:10Z",
  "created_at": "2026-12-08T22:04:10Z",
  "is_active": true
}
```

| Field | Type | Notes |
|---|---|---|
| `ban_id` | integer | Assigned by the database |
| `patron_id` | integer or null | The patron who was banned |
| `display_name` | string | Username, or `Guest #<patron_id>` |
| `reason` | string | Defaults to `Blocked by staff` |
| `expires_at` | string or null | UTC timestamp when the ban ends. `null` = banned for good |
| `created_at` | string | UTC timestamp |
| `is_active` | boolean | `false` once it's lifted or has expired |

### Ban a patron

`POST /sessions/{session_id}/patrons/{patron_id}/ban`. Needs the venue's owner (or an admin) logged in.

Request body (optional, and so is each field):

```json
{ "reason": "Spamming requests", "minutes": 60 }
```

Leave `minutes` out to ban them for good.

| Status | Meaning | Body |
|---|---|---|
| 201 | Patron banned | Ban object |
| 401 / 403 | Not logged in / not this venue's owner | See Logging in |
| 404 | No session has this ID | `{ "detail": "Session not found" }` |
| 404 | No patron with this ID in this session | `{ "detail": "Patron not found" }` |
| 422 | `minutes` is less than 1, or `reason` is over 200 characters | Validation error, as shown under Errors |

### List bans

`GET /venues/{venue_id}/bans`. Needs the venue's owner (or an admin) logged in.

| Status | Meaning | Body |
|---|---|---|
| 200 | Bans returned | List of ban objects, only the active ones, newest first. Empty (`[]`) if nobody is banned |
| 401 / 403 | Not logged in / not this venue's owner | See Logging in |

### Lift a ban

`DELETE /venues/{venue_id}/bans/{ban_id}`. Needs the venue's owner (or an admin) logged in.

| Status | Meaning | Body |
|---|---|---|
| 200 | Ban lifted | Ban object with `is_active: false` |
| 401 / 403 | Not logged in / not this venue's owner | See Logging in |
| 404 | No active ban with this ID at this venue (including one that was already lifted or expired) | `{ "detail": "Ban not found" }` |

## Venue settings

Each venue has one set of settings, created with the venue. They decide which patron requests get accepted (see Add a song to the queue).

### Settings object

```json
{
  "paid_mode": false,
  "song_price_cents": 0,
  "queue_limit": 50,
  "explicit_allowed": true,
  "repeat_cooldown_minutes": 60,
  "allow_untagged_songs": true,
  "ambient_playlist_id": null,
  "allowed_genres": []
}
```

| Field | Type | Notes |
|---|---|---|
| `paid_mode` | boolean | Patrons pay to request songs. Saved, but not enforced until payments are added |
| `song_price_cents` | integer | Price per request in cents (150 = $1.50). Saved, but not used yet |
| `queue_limit` | integer | Most songs that can be waiting or playing at once |
| `explicit_allowed` | boolean | `false` rejects explicit songs |
| `repeat_cooldown_minutes` | integer | How long after a song plays before it can be requested again. 0 = no cooldown |
| `allow_untagged_songs` | boolean | Whether songs with no genre are allowed when `allowed_genres` isn't empty |
| `ambient_playlist_id` | integer or null | Read-only internal ID. Pick the playlist with `PUT /venues/{venue_id}/ambient` (see Ambient music) |
| `allowed_genres` | list of strings | Lowercase genre names. `[]` = every genre is allowed |

### Get settings

`GET /venues/{venue_id}/settings`. Needs the venue's owner (or an admin) logged in.

| Status | Meaning | Body |
|---|---|---|
| 200 | Settings returned | Settings object |
| 401 / 403 | Not logged in / not this venue's owner | See Logging in |
| 404 | No venue has this ID | `{ "detail": "Venue not found" }` |

### Change settings

`PATCH /venues/{venue_id}/settings`. Needs the venue's owner (or an admin) logged in.

Send only the fields you're changing:

```json
{ "explicit_allowed": false, "queue_limit": 20, "allowed_genres": ["rock", "pop"] }
```

`allowed_genres` replaces the whole list, and genres are saved lowercase. Send `[]` to allow every genre. `ambient_playlist_id` can't be changed here, use `PUT /venues/{venue_id}/ambient`.

| Status | Meaning | Body |
|---|---|---|
| 200 | Settings saved | The full settings object after the change |
| 401 / 403 | Not logged in / not this venue's owner | See Logging in |
| 404 | No venue has this ID | `{ "detail": "Venue not found" }` |
| 422 | `queue_limit` is less than 1, or `song_price_cents` or `repeat_cooldown_minutes` is negative | Validation error, as shown under Errors |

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
| `song_id` | string | Spotify track ID (`fake-0` … `fake-4` with the fake provider) |
| `title` | string | |
| `artist` | string | |
| `album` | string or null | |
| `album_art_url` | string or null | Cover image link |
| `duration_seconds` | integer | Length in seconds |
| `is_explicit` | boolean | |
| `genres` | list of strings | Lowercase; can be empty. Spotify doesn't send genres, so search results always have `[]` |

### Search for songs

`GET /songs?q={text}`

With Spotify, this is Spotify's own track search: it matches titles, artists and albums, and returns at most 10 songs. Other versions of the same song (same title and artist) are left out. With the fake provider, it matches part of a title or artist name, ignoring case. Leading and trailing spaces are ignored. URL-encode the search text.

| Status | Meaning | Body |
|---|---|---|
| 200 | Search ran | List of song objects. Empty (`[]`) if nothing matches or `q` is blank |
| 422 | `q` is missing | Validation error, as shown under Errors |
| 503 | Spotify can't be reached, is rate limiting, or isn't connected | `{ "detail": "Music search isn't available right now, try again in a minute" }` (or `"The venue hasn't connected Spotify yet"`) |

### Get one song

`GET /songs/{song_id}`

| Status | Meaning | Body |
|---|---|---|
| 200 | Song found | Song object |
| 404 | No song has this ID | `{ "detail": "Song not found" }` |
| 503 | Spotify can't be reached, is rate limiting, or isn't connected | `{ "detail": "Music search isn't available right now, try again in a minute" }` (or `"The venue hasn't connected Spotify yet"`) |

### Song provider

`MUSIC_PROVIDER` in `.env` picks where songs come from: `spotify` for the real catalog (log in once with `scripts/spotify_smoke.py`), or `fake` (the default, always used by the tests).

When a venue has `allowed_genres`, a patron's request is tagged by asking Spotify, once per allowed genre, whether the song belongs to it. Songs it can't place count as untagged (see `allow_untagged_songs`).

### Test data

The fake provider has five songs, with IDs `fake-0` to `fake-4`:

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
  "added_at": "2026-12-06T22:35:11Z",
  "patron_id": 4,
  "requested_by": "Guest #4"
}
```

| Field | Type | Notes |
|---|---|---|
| `item_id` | integer | Identifies this entry, not the song. Assigned by the database |
| `session_id` | integer | The session the item belongs to |
| `song` | object | A song object, as described under Songs |
| `status` | string | `queued` while waiting, then `playing`, `played`, `skipped` or `removed`. `GET .../queue` only shows `queued` items |
| `position` | integer or null | Place in line, 1 = next. `null` once it stops waiting |
| `added_at` | string | UTC timestamp |
| `patron_id` | integer or null | The patron who requested it. `null` when the venue added it |
| `requested_by` | string or null | Their username or `Guest #<patron_id>`. `null` when the venue added it |

### Add a song to the queue

`POST /sessions/{session_id}/queue`

Request body:

```json
{ "song_id": "fake-1", "client_token": "q9Vd2kX7pLm3RzT0aB4yWg" }
```

Use a `song_id` from `GET /songs?q=...`. `client_token` is the one from `POST /join/{code}`, and it tags the request with that patron. It's required unless you're logged in as the venue's owner (or an admin), who can leave it out to add a song themselves.

| Status | Meaning | Body |
|---|---|---|
| 201 | Song added to the end of the queue | Queue item object |
| 403 | `client_token` is missing, or doesn't match a patron in this session | `{ "detail": "Join the session before requesting songs" }` |
| 403 | The patron is banned at this venue | `{ "detail": "You've been blocked at this venue" }` |
| 404 | No session has this ID | `{ "detail": "Session not found" }` |
| 404 | No song has this ID | `{ "detail": "Song not found" }` |
| 409 | The session has ended | `{ "detail": "Session has already ended" }` |
| 409 | The request breaks one of the venue's rules (see below) | `{ "detail": "<which rule>" }` |
| 422 | The body is missing or has no `song_id`, or `session_id` is not an integer | Validation error, as shown under Errors |
| 503 | Spotify can't be reached, is rate limiting, or isn't connected | `{ "detail": "Music search isn't available right now, try again in a minute" }` (or `"The venue hasn't connected Spotify yet"`) |

Patron requests are checked against the venue's settings (see Venue settings). If one fails, the `detail` says which:

| Rule | `detail` |
|---|---|
| Explicit songs are off and the song is explicit | `This venue doesn't allow explicit songs` |
| The song's genre isn't in `allowed_genres` (or it has no genre and `allow_untagged_songs` is off) | `This venue doesn't allow that genre` |
| The song is already waiting or playing | `That song is already in the queue` |
| The queue has `queue_limit` songs in it | `The queue is full, try again after a few songs play` |
| The song played within `repeat_cooldown_minutes` | `That song played recently, it can be requested again after 60 minutes` (uses the venue's number) |

The venue's owner (or an admin) adding a song without a `client_token` skips these rules.

### View a session's queue

`GET /sessions/{session_id}/queue`

Returns only items with status `queued`, in line order (`position`).

| Status | Meaning | Body |
|---|---|---|
| 200 | Queue returned | List of queue item objects, empty (`[]`) if nothing is queued |
| 404 | No session has this ID | `{ "detail": "Session not found" }` |
| 422 | `session_id` is not an integer | Validation error, as shown under Errors |

An ended session's queue can still be viewed, but it's empty. Ending a session removes the waiting songs. Songs cannot be added to it.

### View my requests

`GET /sessions/{session_id}/my-requests?client_token=q9Vd2kX7pLm3RzT0aB4yWg`

`client_token` is the one from `POST /join/{code}`. Returns every song that patron requested in this session, newest first, with any status, so a patron can see whether their song is waiting, playing, played, skipped or removed. `position` is only filled in while the song is `queued`.

| Status | Meaning | Body |
|---|---|---|
| 200 | Requests returned | List of queue item objects, empty (`[]`) if they haven't requested anything |
| 403 | `client_token` doesn't match a patron in this session | `{ "detail": "Join the session to see your requests" }` |
| 404 | No session has this ID | `{ "detail": "Session not found" }` |
| 422 | `client_token` is missing or the wrong length, or `session_id` is not an integer | Validation error, as shown under Errors |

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

## Spotify

The whole app uses one Spotify Premium account. Its login is saved in `.spotify_cache` and refreshed automatically. Every route here needs an owner or admin, except the callback.

### Spotify status

`GET /spotify/status`

```json
{ "connected": true, "account": "Marco Flores" }
```

`account` is `null` when `connected` is `false`.

### Connect Spotify

`GET /spotify/login-url` returns `{ "url": "https://accounts.spotify.com/authorize?..." }`. Open it in a browser tab. After the owner logs in, Spotify sends that tab to `GET /spotify/callback`, which saves the login and shows a "Spotify is connected" page. A login link works once and only for 10 minutes. An expired, reused or cancelled link shows an error page with status 400.

The redirect URI in the Spotify dashboard and in `.env` (`SPOTIPY_REDIRECT_URI`) must be `http://127.0.0.1:8000/spotify/callback`.

## Player

The player is `frontend/player.html`, a browser tab on the computer hooked up to the speakers. It uses Spotify's Web Playback SDK to become a Spotify device. Every route here needs the venue's owner (or an admin).

| Route | Body | Response | Errors |
|---|---|---|---|
| `GET /venues/{venue_id}/player` | | `{ "online": true }` | |
| `GET /venues/{venue_id}/player/token` | | `{ "access_token": "..." }` for the SDK | 409 `Connect Spotify on the venue dashboard first` |
| `PUT /venues/{venue_id}/player/device` | `{ "device_id": "..." }` from the SDK's `ready` event | `{ "online": true }` | 404 `Venue not found`, 422 if `device_id` is empty |
| `DELETE /venues/{venue_id}/player/device` | | `{ "online": false }` | |

The device ID can change every time the player loads, so the page registers it again on every `ready` event.

### Playback

The queue in the database decides what plays. Songs are sent to the player one at a time, and Spotify's own queue is never used. Spotify gets the command first, then the queue is updated, so if Spotify fails the queue doesn't change.

**`POST /venues/{venue_id}/player/sync`** is what the player tab calls every 2 seconds, and right away when it sees a song end.

```json
{
  "playing": true,
  "ended_song_id": "3w3y8KPTfNeOKPiqUTakBh",
  "track": { "song_id": "5ByAIlEEnxYdvpnezg7HTX", "title": "Dreams", "artist": "Fleetwood Mac",
             "album": "Rumours", "album_art_url": "https://i.scdn.co/...", "duration_seconds": 257 }
}
```

`track` is the song the player is on, or `null`. It's how `now-playing` knows the ambient song.

- `ended_song_id` is the song that just finished, or `null`. If it's the request that's `playing`, that request becomes `played` and the next waiting request starts. If nothing is waiting, ambient music starts (see Ambient music), and if there's none, the player is paused so Spotify doesn't pick its own songs. Reporting the same end twice is safe.
- If no request is playing and an ambient song just ended, or the player says `"playing": false`, the first waiting request starts. So a request made during ambient music waits for the ambient song to finish.
- If no request is playing, nothing is waiting, and the player is quiet, ambient music starts.
- While the owner has paused the music, sync changes nothing.

It returns the playing queue item, or `null`. 409 with a reason if the player can't take commands, for example `"The venue's player isn't open. Open it and click Start Player"`.

**Skip, pause, resume.** All three need the venue's owner and return 409 when the player can't take commands.
- `POST /sessions/{session_id}/player/skip` skips the playing request (status `skipped`) and starts the next one, or ambient music if none is waiting. With no request playing, it starts the first waiting request, or skips to the next ambient song. It returns the playing request, or `null`.
- `POST /sessions/{session_id}/player/pause` returns `{ "paused": true }`. The music stays paused until resume or skip.
- `POST /sessions/{session_id}/player/resume` returns `{ "paused": false }`.

**`GET /sessions/{session_id}/now-playing`** needs no login. 404 if the session doesn't exist.

```json
{ "source": "request", "song": { ...song object }, "paused": false, "item_id": 7, "patron_id": 4, "requested_by": "Guest #4" }
```

`source` is `request` for a patron's (or the owner's) request, or `ambient` for the venue's music, using the song the player tab last reported. For ambient songs, `item_id`, `patron_id` and `requested_by` are `null`, and the song object only has what Spotify's player knows (no `genres`, `is_explicit` is `false`). It returns `null` when nothing is playing.

Ending a session also pauses the player.

### Ambient music

What plays when nobody has requested anything. If the venue picked one of its Spotify playlists, the jukebox reads the playlist's songs (up to 500), shuffles them, and plays up to 50, **leaving out songs the venue already heard as ambient music** until every song has played. Then it starts over. If the playlist's songs can't be read, Spotify plays the playlist shuffled. If no playlist is picked, the jukebox makes a list of up to 50 songs, also skipping ones already heard: Spotify's `genre:` search for each of the venue's `allowed_genres`, plus songs that played at the venue before and are outside its `repeat_cooldown_minutes`. Explicit songs are left out if the venue doesn't allow them. With nothing to pick from, the player stays quiet and tries again every 30 seconds.

| Route | Body | Response | Errors |
|---|---|---|---|
| `GET /venues/{venue_id}/spotify/playlists` | | `[{ "id": "...", "name": "Chill", "total_tracks": 20 }]` | 409 if Spotify isn't connected |
| `GET /venues/{venue_id}/ambient` | | `{ "spotify_playlist_id": "...", "name": "Chill" }`, both `null` when none is picked | 404 `Venue not found` |
| `PUT /venues/{venue_id}/ambient` | `{ "spotify_playlist_id": "..." }`, or `null` to go back to picked songs | Same as GET | 404 if the playlist isn't on the account or the venue doesn't exist, 409 if Spotify isn't connected |

A new playlist starts the next time ambient music starts, not in the middle of what's playing.

## Genres

Spotify has no way to list or search genres, so the app keeps its own list in `src/capstone_digital_jukebox/data/genres.txt`, one lowercase name per line. Every name on it returned songs from Spotify's `genre:"…"` search when it was added. Both routes need an owner or admin.

**`GET /genres?q=indie`** returns up to 20 listed genres containing the text, with ones starting with it first, for example `["indie folk", "indie mexicano", "indie pop", "indie rock", "indie soul", "indietronica"]`. A blank `q` returns `[]`. Case and extra spaces don't matter.

**`GET /genres/check?name=math rock`** returns `{ "name": "math rock", "exists": true }`. `name` is cleaned up the way it would be saved (lowercase, single spaces). Listed genres are always `true`. Others are checked with one Spotify search, and the answer is remembered until the server restarts. 422 if `name` is missing, 503 if Spotify can't be reached.

Allowed genres are saved with `PATCH /venues/{venue_id}/settings` (`allowed_genres`), the same as before. The settings page uses these two routes to build that list.

## Health check

`GET /health` returns 200 with `{ "status": "ok" }`.

## Current limitations

- Sessions and queues are stored in the SQLite database and survive a server restart.
- Songs come from Spotify when `MUSIC_PROVIDER=spotify`, otherwise from the fake provider, which also uses a fake player that plays nothing.
- `ambient_playlist_id` in the settings object is the internal ID. Use `GET /venues/{venue_id}/ambient` for the Spotify playlist.
