from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timedelta

@dataclass(kw_only=True)
class Playlist:
    playlist_id: str
    title: str                          = ""
    description: str                    = ""
    channel: str                        = ""
    published: datetime
    thumbnail_url: str                  = ""
    thumbnail_file: str | None          = None
    video_count: int                    = 0
    videos: list[PlaylistVideo] | None  = None
    deleted: bool                       = False
    updated: datetime                   = field(default_factory=datetime.now)

@dataclass(kw_only=True)
class Video:
    video_id: str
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

@dataclass(kw_only=True)
class PlaylistVideo:
    video_id: str
    video: Video | None         = None
    playlist_id: str
    playlist: Playlist | None   = None
    playlist_index: int | None  = None
    added: datetime | None      = None
    note: str                   = ""
    tags: list[str]             = field(default_factory=list)
    updated: datetime           = field(default_factory=datetime.now)