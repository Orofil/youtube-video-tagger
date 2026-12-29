from __future__ import annotations
from datetime import datetime, timedelta
from typing import List

from sqlalchemy import BigInteger, String, ForeignKey, func, UniqueConstraint
from sqlalchemy.orm import declarative_base, Mapped, mapped_column, relationship


Base = declarative_base()


class Video(Base):
    __tablename__ = "video"
    
    id: Mapped[str]                     = mapped_column(String(11), primary_key=True)
    title: Mapped[str | None]           = mapped_column(default=None)
    description: Mapped[str | None]     = mapped_column(default=None)
    channel: Mapped[str | None]         = mapped_column(default=None)
    published: Mapped[datetime | None]  = mapped_column(default=None)
    thumbnail_url: Mapped[str | None]   = mapped_column(default=None)
    thumbnail_file: Mapped[str | None]  = mapped_column(default=None)
    duration: Mapped[timedelta | None]  = mapped_column(default=None)
    views: Mapped[int | None]           = mapped_column(BigInteger, default=None)
    likes: Mapped[int | None]           = mapped_column(BigInteger, default=None)
    comments: Mapped[int | None]        = mapped_column(BigInteger, default=None)
    player: Mapped[str | None]          = mapped_column(default=None)
    deleted: Mapped[bool]               = mapped_column(default=False)
    updated: Mapped[datetime]           = mapped_column(server_default=func.now())


class Playlist(Base):
    __tablename__ = "playlist"
    
    id: Mapped[str]                         = mapped_column(String(34), primary_key=True)
    title: Mapped[str | None]               = mapped_column(default=None)
    description: Mapped[str | None]         = mapped_column(default=None)
    channel: Mapped[str | None]             = mapped_column(default=None)
    published: Mapped[datetime]             = mapped_column()
    thumbnail_url: Mapped[str | None]       = mapped_column(default=None)
    thumbnail_file: Mapped[str | None]      = mapped_column(default=None)
    video_count: Mapped[int | None]         = mapped_column(default=0)
    deleted: Mapped[bool]                   = mapped_column(default=False)
    updated: Mapped[datetime]               = mapped_column(server_default=func.now())
    
    videos: Mapped[List["PlaylistVideo"]]   = relationship(back_populates="playlist", order_by="PlaylistVideo.playlist_index")


class PlaylistVideo(Base):
    __tablename__ = "playlist_video"
    
    id: Mapped[int]                     = mapped_column(primary_key=True)
    
    video_id: Mapped[str]               = mapped_column(ForeignKey("video.id"))
    playlist_id: Mapped[str]            = mapped_column(ForeignKey("playlist.id"))
    
    playlist_index: Mapped[int | None]  = mapped_column(default=None)
    added: Mapped[datetime | None]      = mapped_column(default=None)
    note: Mapped[str | None]            = mapped_column(default=None)
    updated: Mapped[datetime]           = mapped_column(server_default=func.now())
    
    __table_args__ = (
        UniqueConstraint("video_id", "playlist_id"),
    )
    
    video: Mapped["Video"]              = relationship()
    playlist: Mapped["Playlist"]        = relationship(back_populates="videos")
    
    tags: Mapped[List["VideoTag"]]      = relationship(
        "VideoTag",
        back_populates="playlist_video",
        foreign_keys="VideoTag.playlist_video_id"
    )
    

class Tag(Base):
    __tablename__ = "tag"

    id: Mapped[int]     = mapped_column(primary_key=True)
    name: Mapped[str]   = mapped_column(unique=True)


class VideoTag(Base):
    __tablename__ = "video_tag"
    
    id: Mapped[int]                         = mapped_column(primary_key=True)
    playlist_video_id: Mapped[int]          = mapped_column(ForeignKey("playlist_video.id"), nullable=False)
    tag_id: Mapped[int]                     = mapped_column(ForeignKey("tag.id"), nullable=False)

    __table_args__ = (
        UniqueConstraint("playlist_video_id", "tag_id"),
    )

    playlist_video: Mapped["PlaylistVideo"] = relationship(
        back_populates="tags",
        foreign_keys=[playlist_video_id]
    )
    tag: Mapped["Tag"]                      = relationship(lazy="joined")