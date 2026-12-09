class RequestRejectedError(Exception):
    """A patron's request broke one of the venue's rules. str(error) is the message to show them"""
    pass


class VenueSettings:
    def __init__(self, venue_id: int, paid_mode: bool = False, song_price_cents: int = 0, queue_limit: int = 50,
                 explicit_allowed: bool = True, repeat_cooldown_minutes: int = 60, allow_untagged_songs: bool = True,
                 ambient_playlist_id: int | None = None, allowed_genres: list[str] | None = None):
        self.venue_id = venue_id
        self.paid_mode = paid_mode
        self.song_price_cents = song_price_cents
        self.queue_limit = queue_limit
        self.explicit_allowed = explicit_allowed
        self.repeat_cooldown_minutes = repeat_cooldown_minutes
        self.allow_untagged_songs = allow_untagged_songs  # songs with no genre, when allowed_genres isn't empty
        self.ambient_playlist_id = ambient_playlist_id
        self.allowed_genres = allowed_genres or []        # empty = every genre is allowed
