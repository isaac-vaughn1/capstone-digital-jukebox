class SongNotFoundError(Exception):
    pass

class Song:
    def __init__(self, id:str, title:str, artist:str, genre:str, duration:float, is_explicit:bool=False):
        self.song_id = id
        self.title = title
        self.artist = artist
        self.genre = genre
        self.duration = duration
        self.is_explicit = is_explicit


    
