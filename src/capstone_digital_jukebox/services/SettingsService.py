from capstone_digital_jukebox.models.Venue import VenueNotFoundError
from capstone_digital_jukebox.models.VenueSettings import VenueSettings
from capstone_digital_jukebox.repositories.SettingsRepository import SettingsRepository


class SettingsService:
    def __init__(self, settings_repo: SettingsRepository):
        self.settings_repo = settings_repo

    def get(self, venue_id: int) -> VenueSettings:
        settings = self.settings_repo.get(venue_id)
        if settings is None:
            raise VenueNotFoundError(f"No venue {venue_id}.")
        return settings

    def update(self, venue_id: int, fields: dict) -> VenueSettings:
        """Change only the fields given and give back the saved settings"""
        self.get(venue_id)  # 404 before changing anything
        allowed_genres = fields.pop("allowed_genres", None)
        self.settings_repo.update(venue_id, fields, allowed_genres)
        return self.get(venue_id)
