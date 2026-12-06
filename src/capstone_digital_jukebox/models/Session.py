from uuid import uuid4
class SessionAlreadyExistsError(Exception):
    pass
class SessionNotFoundError(Exception):
    pass
class SessionAlreadyEndedError(Exception):
    pass


class Session:
    def __init__(self, venue_id: str, active: bool = False):
        self.venue_id = venue_id
        self.session_id = str(uuid4())
        self.is_active = active

    def end_session(self):
        # Logic to end the session
        if self.is_active:
            self.is_active = False
            return {"message": f"Session {self.session_id} ended for venue {self.venue_id}"}
        else:
            return {"message": "No active session to end."}