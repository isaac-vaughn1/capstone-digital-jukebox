from capstone_digital_jukebox.models.User import User
from capstone_digital_jukebox.models.Venue import (
    Venue, VenueNotFoundError, NotVenueOwnerError, VenueNotPendingError,
)
from capstone_digital_jukebox.repositories.SqliteVenueRepository import SqliteVenueRepository


class VenueService:
    def __init__(self, venues: SqliteVenueRepository):
        self.venues = venues

    def get_my_venue(self, user: User) -> Venue | None:
        if user.role != "owner":
            return None
        return self.venues.find_by_owner(user.user_id)

    def list_pending(self) -> list[dict]:
        return self.venues.list_pending()

    def approve(self, venue_id: int) -> Venue:
        return self._decide(venue_id, "idle")

    def reject(self, venue_id: int) -> Venue:
        return self._decide(venue_id, "rejected")

    def _decide(self, venue_id: int, new_status: str) -> Venue:
        venue = self.venues.get(venue_id)
        if venue is None:
            raise VenueNotFoundError()
        if venue.status != "pending_verification":
            raise VenueNotPendingError()
        venue.status = new_status
        self.venues.save(venue)
        return venue

    def check_can_manage(self, user: User, venue_id: int) -> None:
        """Raise NotVenueOwnerError unless the user owns this venue (admins can manage any)"""
        if user.role == "admin":
            return
        venue = self.venues.get(venue_id)
        if venue is None:
            return
        if venue.owner_id != user.user_id:
            raise NotVenueOwnerError()

    def check_can_manage_session(self, user: User, session_id: int) -> None:
        venue_id = self.venues.venue_id_for_session(session_id)
        if venue_id is None:
            return
        self.check_can_manage(user, venue_id)
