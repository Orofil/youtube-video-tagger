from dataclasses import dataclass, field
from datetime import datetime

@dataclass(kw_only=True)
class Playlist:
    playlist_id: str
    title: str          = ""
    description: str    = ""
    channel: str        = ""
    published: str      = "" # TODO make into datetime
    thumbnail_url: str  = ""
    videos: int         = 0
    deleted: bool       = False
    updated: datetime    = field(default_factory=datetime.now)

@dataclass(kw_only=True)
class PlaylistVideo:
    video_id: str
    playlist_index: int | None  = None
    title: str | None           = None
    description: str | None     = None
    channel: str | None         = None
    published: str | None       = None # TODO make into datetime
    thumbnail_url: str | None   = None
    thumbnail_file: str | None  = None
    duration: str | None        = None # TODO make into duration
    views: int | None           = None
    likes: int | None           = None
    comments: int | None        = None
    player: str | None          = None
    updated: datetime           = field(default_factory=datetime.now)