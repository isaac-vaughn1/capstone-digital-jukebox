"""Bans stored in the SQLite db"""

from datetime import datetime, timezone
from capstone_digital_jukebox.models.Ban import Ban
from capstone_digital_jukebox.queries import moderation, patrons, requests
from capstone_digital_jukebox.queries._transaction import transaction
from capstone_digital_jukebox.repositories.BanRepository import BanRepository

# same format as sqlite's datetime('now'), so the expires_at > datetime('now') check in v_active_bans works
_SQLITE_TIME = "%Y-%m-%d %H:%M:%S"


def _utc(text: str | None) -> datetime | None:
    return datetime.fromisoformat(text).replace(tzinfo=timezone.utc) if text else None


def _to_ban(row) -> Ban:
    """
    Turn a bans row into a Ban object

    Args:
        row: A row from get_ban or list_active_bans (those come from v_active_bans so they're all active)
    """

    return Ban(venue_id=row["venue_id"], patron_id=row["patron_id"], reason=row["reason"],
               expires_at=_utc(row["expires_at"]), ban_id=row["ban_id"], user_id=row["user_id"],
               client_token=row["client_token"], username=row["username"], created_at=_utc(row["created_at"]),
               is_active=bool(row["is_active"]) if "is_active" in row.keys() else True)


class SqliteBanRepository(BanRepository):
    def __init__(self, db):
        self.db = db

    def get(self, ban_id):
        row = moderation.get_ban(self.db, ban_id)

        return _to_ban(row) if row else None

    def is_banned(self, venue_id, user_id, client_token):
        return requests.is_banned(self.db, venue_id, user_id, client_token)

    def list_active(self, venue_id):
        return [_to_ban(row) for row in moderation.list_active_bans(self.db, venue_id)]

    def save(self, ban):
        expires = ban.expires_at.astimezone(timezone.utc).strftime(_SQLITE_TIME) if ban.expires_at else None

        # ban them and kick them off the connected list together
        with transaction(self.db):
            ban.ban_id = moderation.block_patron(self.db, ban.venue_id, ban.patron_id, ban.reason, expires)
            patrons.disconnect_patron(self.db, ban.patron_id)

        # Copy back what the db stored (user_id, client_token, username, created_at)
        vars(ban).update(vars(_to_ban(moderation.get_ban(self.db, ban.ban_id))))

    def lift(self, ban_id):
        moderation.lift_ban(self.db, ban_id)

    def delete(self, ban_id):
        raise NotImplementedError("use lift(), bans are kept as history")
