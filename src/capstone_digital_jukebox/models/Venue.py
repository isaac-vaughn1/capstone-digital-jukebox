from uuid import uuid4
class Venue:
    def __init__(self, name: str):
        self.venue_id = str(uuid4())
        self.name = name

    def get_info(self):
        return {
            "venue_id": self.venue_id,
            "name": self.name,
        }