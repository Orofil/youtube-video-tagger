import logging
from datetime import datetime, timedelta

from PySide6.QtCore import QStandardPaths, QDir
from PySide6.QtSql import QSqlDatabase, QSqlQuery

from .dataclasses import Playlist, PlaylistVideo, Video


DB_FILE_NAME = "video_tagger"


# Database setup

# keep a single connection reference so that we don't accidentally add
# multiple connections with the same name.  Qt stores connections by name
# internally, and opening/closing them repeatedly is unnecessary.
_db = None


def connect(connection_name: str = "video-tagger") -> QSqlDatabase:
    global _db

    # Reuse global database if available
    if _db is not None:
        if _db.isOpen():
            return _db
        # Try reopening
        if not _db.open():
            logging.error("Reopening database failed")
            return _db
        return _db

    # Get existing connection or create
    if QSqlDatabase.contains(connection_name):
        db = QSqlDatabase.database(connection_name)
    else:
        db = QSqlDatabase.addDatabase("QSQLITE", connection_name) # TODO try getting QMYSQL to work
        if not db.isValid():
            logging.error("Failed to add database")

    app_data = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)
    write_dir = QDir(app_data)
    if not write_dir.mkpath("."):
        logging.error(f"Failed to create writable directory {app_data}")

    abs_path = write_dir.absolutePath()
    filename = f"{abs_path}/{DB_FILE_NAME}.sqlite"

    db.setDatabaseName(filename)
    if not db.open():
        logging.error("Failed to open database")

    _db = db
    return db


def init_db() -> QSqlDatabase:
    db = connect()

    q = QSqlQuery(db)
    
    if not q.exec(
        # # For MySQL
        # """
        # CREATE TABLE IF NOT EXISTS video (
        #     video_id CHAR(11),
        #     title TEXT,
        #     description TEXT,
        #     channel TEXT,
        #     published DATETIME,
        #     thumbnail_url TEXT,
        #     thumbnail_file TEXT,
        #     duration INTEGER,
        #     views INTEGER,
        #     likes INTEGER,
        #     comments INTEGER,
        #     player TEXT,
        #     deleted TINYINT(1),
        #     updated DATETIME DEFAULT NOW(),
        #     PRIMARY KEY (video_id)
        # )
        # """
        """
        CREATE TABLE IF NOT EXISTS video (
            video_id TEXT,
            title TEXT,
            description TEXT,
            channel TEXT,
            published INTEGER,
            thumbnail_url TEXT,
            thumbnail_file TEXT,
            duration INTEGER,
            views INTEGER,
            likes INTEGER,
            comments INTEGER,
            player TEXT,
            deleted INTEGER,
            updated TEXT DEFAULT current_timestamp,
            PRIMARY KEY (video_id)
        )
        """
    ):
        logging.error(f"Failed to create table video: {q.lastError().text()}")

    if not q.exec(
        # # For MySQL
        # """
        # CREATE TABLE IF NOT EXISTS playlist (
        #     playlist_id CHAR(34),
        #     title TEXT,
        #     description TEXT,
        #     channel TEXT,
        #     published DATETIME,
        #     thumbnail_url TEXT,
        #     thumbnail_file TEXT,
        #     video_count INT,
        #     deleted TINYINT(1),
        #     updated DATETIME DEFAULT NOW(),
        #     PRIMARY KEY (playlist_id)
        # )
        # """
        """
        CREATE TABLE IF NOT EXISTS playlist (
            playlist_id TEXT,
            title TEXT,
            description TEXT,
            channel TEXT,
            published INTEGER,
            thumbnail_url TEXT,
            thumbnail_file TEXT,
            video_count INTEGER,
            deleted INTEGER,
            updated TEXT DEFAULT current_timestamp,
            PRIMARY KEY (playlist_id)
        )
        """
    ):
        logging.error(f"Failed to create table playlist: {q.lastError().text()}")
    
    if not q.exec(
        # # For MySQL
        # """
        # CREATE TABLE IF NOT EXISTS playlist_video (
        #     video_id CHAR(11),
        #     playlist_id CHAR(34),
        #     playlist_index INTEGER,
        #     added INTEGER,
        #     note TEXT,
        #     updated DATETIME DEFAULT NOW(),
        #     PRIMARY KEY (video_id, playlist_id)
        # )
        # """
        """
        CREATE TABLE IF NOT EXISTS playlist_video (
            video_id TEXT,
            playlist_id TEXT,
            playlist_index INTEGER,
            added INTEGER,
            note TEXT,
            updated TEXT DEFAULT current_timestamp,
            PRIMARY KEY (video_id, playlist_id)
        )
        """
    ):
        logging.error(f"Failed to create table playlist_video: {q.lastError().text()}")
    
    if not q.exec(
        # # For MySQL
        # """
        # CREATE TABLE IF NOT EXISTS video_tag (
        #     video_id TEXT,
        #     playlist_id TEXT,
        #     tag TEXT,
        #     PRIMARY KEY (video_id, playlist_id, tag)
        # )
        # """
        """
        CREATE TABLE IF NOT EXISTS video_tag (
            video_id TEXT,
            playlist_id TEXT,
            tag TEXT,
            PRIMARY KEY (video_id, playlist_id, tag)
        )
        """
    ):
        logging.error(f"Failed to create table video_tag: {q.lastError().text()}")
    
    return db


def save_playlist(playlist_id: str, playlist: Playlist) -> None:
    q = QSqlQuery(connect())
    q.prepare(
        """
        INSERT OR REPLACE INTO playlist
        (playlist_id, title, description, channel, published, thumbnail_url, video_count, deleted)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """
    )
    q.addBindValue(playlist_id)
    q.addBindValue(playlist.title)
    q.addBindValue(playlist.description)
    q.addBindValue(playlist.channel)
    q.addBindValue(int(playlist.published.timestamp()))
    q.addBindValue(playlist.thumbnail_url)
    q.addBindValue(playlist.video_count)
    q.addBindValue(playlist.deleted)
    if not q.exec():
        logging.error(f"Saving playlist failed: {q.lastError().text()}")
    else:
        logging.debug(f"Saved playlist {playlist_id} to database")


def save_videos(playlist_id: str, playlist_videos: list[PlaylistVideo]) -> None:
    q = QSqlQuery(connect())
    for pv in playlist_videos:
        v = pv.video
        q.prepare(
            """
            INSERT OR REPLACE INTO video
            (video_id, title, description, channel, published, thumbnail_url, thumbnail_file, duration, views, likes, comments, player, deleted)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
        )
        q.addBindValue(v.video_id)
        q.addBindValue(v.title)
        q.addBindValue(v.description)
        q.addBindValue(v.channel)
        q.addBindValue(None if not v.published else int(v.published.timestamp()))
        q.addBindValue(v.thumbnail_url)
        q.addBindValue(v.thumbnail_file)
        q.addBindValue(None if not v.duration else int(v.duration.total_seconds()))
        q.addBindValue(v.views)
        q.addBindValue(v.likes)
        q.addBindValue(v.comments)
        q.addBindValue(v.player)
        q.addBindValue(v.deleted)
        if not q.exec():
            logging.error(f"Saving video failed: {q.lastError().text()}")
        
        q.prepare(
            """
            INSERT OR REPLACE INTO playlist_video
            (video_id, playlist_id, playlist_index, added)
            VALUES (?, ?, ?, ?)
            """
        )
        q.addBindValue(v.video_id)
        q.addBindValue(playlist_id)
        q.addBindValue(pv.playlist_index)
        q.addBindValue(None if not pv.added else int(pv.added.timestamp()))
        if not q.exec():
            logging.error(f"Saving playlist video failed: {q.lastError().text()}")
            
    logging.debug(f"Saved {len(playlist_videos)} videos in playlist {playlist_id} to database")


def get_playlist_info(playlist_id: str) -> Playlist | None:
    q = QSqlQuery(connect())
    q.prepare(
        """
        SELECT title, description, channel, published, thumbnail_url, video_count, deleted, updated
        FROM playlist
        WHERE playlist_id = ?
        """
    )
    q.addBindValue(playlist_id)
    if not q.exec():
        logging.error(f"Getting playlist info failed: {q.lastError().text()}")
        return None

    if q.next():
        return Playlist(
            playlist_id=playlist_id,
            title=q.value(0),
            description=q.value(1),
            channel=q.value(2),
            published=datetime.fromtimestamp(q.value(3)),
            thumbnail_url=q.value(4),
            video_count=q.value(5),
            deleted=q.value(6),
            updated=None if not q.value(7) else datetime.strptime(q.value(7), "%Y-%m-%d %H:%M:%S")
        )


def get_playlist_page(playlist_id: str, page: int, page_size: int) -> list[PlaylistVideo]:
    offset = (page - 1) * page_size
    q = QSqlQuery(connect())
    q.prepare(
        """
        SELECT pv.video_id, pv.playlist_index, pv.added, v.title, v.channel, v.published, v.thumbnail_url, v.thumbnail_file, v.duration, v.views, v.deleted
        FROM playlist_video pv
        JOIN video v
        ON v.video_id = pv.video_id
        WHERE pv.playlist_id = ?
        ORDER BY pv.playlist_index
        LIMIT ? OFFSET ?
        """
    )
    q.addBindValue(playlist_id)
    q.addBindValue(page_size)
    q.addBindValue(offset)
    if not q.exec():
        logging.error(f"Getting playlist page failed: {q.lastError().text()}")
        return []

    results = []
    while q.next():
        video = Video(
            video_id=q.value(0),
            title=q.value(3),
            channel=q.value(4),
            published=None if not q.value(5) else datetime.fromtimestamp(q.value(5)),
            thumbnail_url=q.value(6),
            thumbnail_file=q.value(7),
            duration=None if not q.value(8) else timedelta(seconds=q.value(8)),
            views=q.value(9),
            deleted=q.value(10)
        )
        playlist_video = PlaylistVideo(
            video_id=q.value(0),
            video=video,
            playlist_id=playlist_id,
            playlist_index=q.value(1),
            added=None if not q.value(2) else datetime.fromtimestamp(q.value(2))
        )
        results.append(playlist_video)
    return results


def get_playlist_video(playlist_id: str, video_id: str) -> PlaylistVideo:
    q = QSqlQuery(connect())
    q.prepare( # TODO join tags
        """
        SELECT pv.playlist_index, pv.added, pv.note, pv.updated, v.title, v.description, v.channel, v.published, v.thumbnail_url, v.thumbnail_file, v.duration, v.views, v.likes, v.comments, v.player, v.deleted, v.updated
        FROM playlist_video pv
        JOIN video v
        ON v.video_id = pv.video_id
        WHERE pv.playlist_id = ? AND pv.video_id = ?
        """
    )
    q.addBindValue(playlist_id)
    q.addBindValue(video_id)
    if not q.exec():
        logging.error(f"Getting playlist video failed: {q.lastError().text() or "query not valid"}")
        return None

    q.next()
    video = Video(
        video_id=video_id,
        title=q.value(4),
        description=q.value(5),
        channel=q.value(6),
        published=None if not q.value(7) else datetime.fromtimestamp(q.value(7)),
        thumbnail_url=q.value(8),
        thumbnail_file=q.value(9),
        duration=None if not q.value(10) else timedelta(seconds=q.value(10)),
        views=q.value(11),
        likes=q.value(12),
        comments=q.value(13),
        player=q.value(14),
        deleted=bool(q.value(15)),
        updated=None if not q.value(16) else datetime.strptime(q.value(16), "%Y-%m-%d %H:%M:%S")
    )
    playlist_video = PlaylistVideo(
        video_id=video_id,
        video=video,
        playlist_id=playlist_id,
        playlist_index=q.value(0),
        added=q.value(1),
        note=q.value(2),
        updated=q.value(3)
    )
    return playlist_video


def count_saved_in_playlist(playlist_id: str) -> int:
    q = QSqlQuery(connect())
    q.prepare("SELECT COUNT(*) FROM playlist_video WHERE playlist_id = ?")
    q.addBindValue(playlist_id)
    if not q.exec():
        logging.error(f"Counting videos in playlist failed: {q.lastError().text()}")
        return 0
    if q.next():
        return q.value(0)
    return 0