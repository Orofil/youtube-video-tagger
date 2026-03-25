from dataclasses import dataclass, field
from datetime import datetime, timedelta

@dataclass(kw_only=True)
class Playlist:
    playlist_id: str
    title: str          = ""
    description: str    = ""
    channel: str        = ""
    published: datetime
    thumbnail_url: str  = ""
    videos: int         = 0
    deleted: bool       = False
    updated: datetime    = field(default_factory=datetime.now)

@dataclass(kw_only=True)
class PlaylistVideo:
    video_id: str
    playlist_id: str
    playlist_index: int | None  = None
    added: datetime | None      = None
    title: str | None           = None
    description: str | None     = None
    channel: str | None         = None
    published: datetime | None  = None
    thumbnail_url: str | None   = None
    thumbnail_file: str | None  = None
    duration: timedelta | None  = None
    views: int | None           = None
    likes: int | None           = None
    comments: int | None        = None
    player: str | None          = None
    deleted: bool               = False
    updated: datetime           = field(default_factory=datetime.now)