pragma foreign_keys = on;


create table users (
    user_id integer primary key autoincrement,
    username text not null unique collate nocase,
    email text not null unique collate nocase,
    password_hash text not null,
    role text not null default 'patron',
    created_at datetime not null default (datetime('now')),

    check (role in ('owner', 'patron', 'admin'))
);


create table venues (
    venue_id integer primary key autoincrement,
    owner_id integer not null references users (user_id) on delete restrict,
    name text not null,
    status text not null default 'pending_verification',
    created_at datetime not null default (datetime('now')),

    check (status in ('pending_verification', 'rejected', 'idle', 'hosting'))
);


create table venue_spotify_accounts (
    venue_id integer primary key references venues (venue_id) on delete cascade,
    spotify_user_id text not null,
    access_token_encrypted text not null,
    refresh_token_encrypted text not null,
    token_expires_at datetime not null,
    scopes text not null, -- space-separated OAuth scopes granted
    connected_at datetime not null default (datetime('now'))
);


create table playlists (
    playlist_id integer primary key autoincrement,
    name text not null,
    spotify_playlist_id text unique
);


create table venue_settings (
    venue_id integer primary key references venues (venue_id) on delete cascade,
    paid_mode integer not null default 0,
    song_price_cents integer not null default 0,
    queue_limit integer not null default 50,
    explicit_allowed integer not null default 1,
    repeat_cooldown_minutes integer not null default 60,
    allow_untagged_songs integer not null default 1,
    ambient_playlist_id integer references playlists (playlist_id) on delete set null
);


create table venue_allowed_genres (
    venue_id integer not null references venues (venue_id) on delete cascade,
    genre text not null collate nocase,

    primary key (venue_id, genre)
);


create table songs (
    song_id text primary key,  -- Spotify track ID from the API
    title text not null,
    artist text not null, 
    primary_artist_id text, -- Spotify artist ID since genres come from artist
    album text,
    duration_seconds integer not null, -- Spotify duration_ms / 1000
    is_explicit integer not null default 0,
    album_art_url text,
    cached_at datetime not null default (datetime('now'))
);


create table song_genres (
    song_id text not null references songs (song_id) on delete cascade,
    genre text not null collate nocase,

    primary key (song_id, genre)
);


create table playlist_songs (
    playlist_id integer not null references playlists (playlist_id) on delete cascade,
    song_id text not null references songs (song_id) on delete cascade,
    position integer not null,

    primary key (playlist_id, song_id)
);


create table sessions (
    session_id integer primary key autoincrement,
    venue_id integer not null references venues (venue_id) on delete cascade,
    qr_code text not null unique, -- random join token in the QR link (unguessable)
    status text not null default 'ambient',
    started_at datetime not null default (datetime('now')),
    ended_at datetime,

    check (status in ('ambient', 'playing_request', 'ended'))
);


-- this stops a single venue from having mutliple concurrent sessions (we could change this)
create unique index one_open_session_per_venue on sessions (venue_id) where status <> 'ended';


create table queues (
    queue_id integer primary key autoincrement,
    session_id integer not null unique references sessions (session_id) on delete cascade
);


create table patrons (
    patron_id integer primary key autoincrement,
    session_id integer not null references sessions (session_id) on delete cascade,
    user_id integer references users (user_id) on delete cascade, -- null whenever the user is a non-logged in user
    client_token text not null, -- random browser cookie ID
    status text not null default 'guest',
    connected_at datetime not null default (datetime('now')),

    unique (session_id, client_token),
    check (status in ('guest', 'logged_in', 'disconnected'))
);


create table queue_items (
    queue_item_id integer primary key autoincrement,
    queue_id integer not null references queues (queue_id) on delete cascade,
    song_id text not null references songs (song_id) on delete restrict,
    patron_id integer references patrons (patron_id) on delete set null,
    position integer, -- set only while queued
    status text not null default 'requested',
    added_at datetime not null default (datetime('now')),
    played_at datetime,

    check (status in ('requested', 'awaiting_payment', 'queued', 'playing', 'played', 'skipped', 'removed', 'rejected'))
);


create table payments (
    payment_id integer primary key autoincrement,
    queue_item_id integer not null unique references queue_items (queue_item_id) on delete cascade,
    amount_cents integer not null,
    venue_share_cents integer not null default 0,
    status text not null default 'pending',
    created_at datetime not null default (datetime('now')),

    check (status in ('pending', 'completed', 'declined', 'failed', 'under_review', 'refunded', 'settled'))
);


create table bans (
    ban_id integer primary key autoincrement,
    venue_id integer not null references venues (venue_id) on delete cascade,
    patron_id integer references patrons (patron_id) on delete set null,
    user_id integer references users (user_id) on delete cascade, -- copied so bans outlive the session
    client_token text, -- copied for guests
    reason text not null default 'Blocked by staff',
    expires_at datetime,
    created_at datetime not null default (datetime('now'))
);


create table devices (
    device_id integer primary key autoincrement,
    venue_id integer not null references venues (venue_id) on delete cascade,
    device_type text not null default 'browser',
    spotify_device_id text, -- Spotify connect ID from the playback sdk
    status text not null default 'unpaired',
    pairing_code text,
    code_expires_at datetime,

    check (status in ('unpaired', 'awaiting_code', 'paired', 'disconnected'))
);


create table favorites (
    user_id integer not null references users (user_id) on delete cascade,
    song_id text not null references songs (song_id) on delete cascade,
    saved_at datetime not null default (datetime('now')),

    primary key (user_id, song_id)
);


create table saved_venues (
    user_id integer not null references users (user_id) on delete cascade,
    venue_id integer not null references venues (venue_id) on delete cascade,
    saved_at datetime not null default (datetime('now')),

    primary key (user_id, venue_id)
);


-- every venue gets a settings row
create trigger venue_settings_row
after insert on venues
begin
    insert into venue_settings (venue_id) values (new.venue_id);
end;


-- every session gets a queue
create trigger session_queue_row
after insert on sessions
begin
    insert into queues (session_id) values (new.session_id);
end;


create view v_live_queue as
select q.session_id,
    qi.queue_item_id,
    qi.status,
    qi.position,
    s.song_id, s.title, s.artist, s.duration_seconds, s.album_art_url,
    (select group_concat(g.genre, ', ') from song_genres g where g.song_id = s.song_id) as genres,
    qi.patron_id,
    qi.added_at,
    qi.played_at
from queue_items qi
join queues q on q.queue_id = qi.queue_id
join songs s on s.song_id = qi.song_id
where qi.status in ('playing', 'queued')
order by q.session_id, case qi.status when 'playing' then 0 else 1 end, qi.position;


create view v_active_bans as
select *
from bans
where expires_at is null or expires_at > datetime('now');


-- we can use this for some earning dashboard
-- it was something I remember us talking about but don't know if this is something we still want
create view v_venue_earnings_daily as
select ses.venue_id,
    date(p.created_at) as day,
    count(*) as paid_songs,
    sum(p.amount_cents) as gross_cents,
    sum(p.venue_share_cents) as venue_share_cents
from payments p
join queue_items qi on qi.queue_item_id = p.queue_item_id
join queues q on q.queue_id = qi.queue_id
join sessions ses on ses.session_id = q.session_id
where p.status in ('completed', 'settled')
group by ses.venue_id, date(p.created_at);


create view v_song_plays as
select ses.venue_id,
    qi.song_id,
    count(*) as plays,
    max(qi.played_at) as last_played_at
from queue_items qi
join queues q on q.queue_id = qi.queue_id
join sessions ses on ses.session_id = q.session_id
where qi.status = 'played'
group by ses.venue_id, qi.song_id;


create view v_stale_songs as
select song_id, title, artist, cached_at
from songs
where cached_at < datetime('now', '-7 days');


create view v_song_genre_allowed as
select vs.venue_id,
    s.song_id,
    case
        when not exists (select 1 from venue_allowed_genres a where a.venue_id = vs.venue_id) then 1
        when not exists (select 1 from song_genres g where g.song_id = s.song_id) then vs.allow_untagged_songs
        when exists (select 1 from song_genres g
            join venue_allowed_genres a on a.genre = g.genre and a.venue_id = vs.venue_id
            where g.song_id = s.song_id) then 1
        else 0
    end as genre_allowed
from venue_settings vs
cross join songs s;
