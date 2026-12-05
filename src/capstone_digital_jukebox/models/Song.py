

class Song:
    def __init__(self, id:str, title:str, artist:str, genre:str, duration:float, isExplicit:bool=False):
        self.songId = id
        self.title = title
        self.artist = artist
        self.genre = genre
        self.duration = duration
        self.isExplicit = isExplicit


    
