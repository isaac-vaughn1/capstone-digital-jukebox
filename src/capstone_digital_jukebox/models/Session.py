class SessionAlreadyExistsError(Exception):
    pass
class SessionNotFoundError(Exception):
    pass
class SessionAlreadyEndedError(Exception):
    pass



class Session:
    def __init__(self, venue_id: int, active: bool = False, session_id: int | None = None, qr_code: str | None = None):
        self.venue_id = venue_id
        self.session_id = session_id
        self.qr_code = qr_code
        self.is_active = active

    def end_session(self):
        # Logic to end the session
        if self.is_active:
            self.is_active = False
            return {"message": f"Session {self.session_id} ended for venue {self.venue_id}"}
        else:
            return {"message": "No active session to end."}
