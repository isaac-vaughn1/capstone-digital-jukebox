class Venue:
    def __init__(self, owner_id: int, name: str, status: str = "pending_verification",
                 venue_id: int | None = None):
        self.venue_id = venue_id
        self.owner_id = owner_id
        self.name = name
        self.status = status


class VenueNotFoundError(Exception):
    pass


class NotVenueOwnerError(Exception):
    pass


class VenueNotPendingError(Exception):
    pass
