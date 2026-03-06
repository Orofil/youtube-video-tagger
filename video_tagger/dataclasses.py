from dataclasses import dataclass, field
from datetime import datetime

@dataclass(kw_only=True)
class Playlist:
    playlist_id: str
    title: str           = field(default="")
    description: str     = field(default="")
    channel: str         = field(default="")
    published: str       = field(default="") # TODO make into datetime
    thumbnail_url: str   = field(default="")
    videos: int          = field(default=0)
    updated: datetime    = field(default_factory=datetime.now)

@dataclass(kw_only=True)
class PlaylistVideo:
    video_id: str
    playlist_index: int | None   = field(default=None)
    title: str | None            = field(default=None)
    description: str | None      = field(default=None)
    channel: str | None          = field(default=None)
    published: str | None        = field(default=None) # TODO make into datetime
    thumbnail_url: str | None    = field(default=None)
    thumbnail_file: str | None   = field(default=None)
    duration: str | None         = field(default=None) # TODO make into duration
    views: int | None            = field(default=None)
    likes: int | None            = field(default=None)
    comments: int | None         = field(default=None)
    player: str | None           = field(default=None)
    updated: datetime            = field(default_factory=datetime.now)