import logging

from PySide6.QtCore import QStandardPaths, QDir
from PySide6.QtSql import QSqlDatabase, QSqlQuery

from video_tagger.dataclasses import Playlist, PlaylistVideo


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
        #     playlist_id CHAR(34),
        #     video_id CHAR(11),
        #     playlist_index INTEGER,
        #     title TEXT,
        #     channel TEXT,
        #     published TEXT,
        #     views INTEGER,
        #     thumbnail_url TEXT,
        #     updated DATETIME DEFAULT NOW(),
        #     PRIMARY KEY (playlist_id, video_id)
        # )
        # """
        """
        CREATE TABLE IF NOT EXISTS video (
            playlist_id TEXT,
            video_id TEXT,
            playlist_index INTEGER,
            title TEXT,
            description TEXT,
            channel TEXT,
            published TEXT,
            thumbnail_url TEXT,
            thumbnail_file TEXT,
            duration TEXT,
            views INTEGER,
            likes INTEGER,
            comments INTEGER,
            player TEXT,
            updated DATETIME DEFAULT (CURRENT_TIMESTAMP),
            PRIMARY KEY (playlist_id, video_id)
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
        #     published TEXT,
        #     thumbnail_url TEXT,
        #     videos INT,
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
            published TEXT,
            thumbnail_url TEXT,
            videos INT,
            updated DATETIME DEFAULT (CURRENT_TIMESTAMP),
            PRIMARY KEY (playlist_id)
        )
        """
    ):
        logging.error(f"Failed to create table playlist: {q.lastError().text()}")
    
    return db


def save_playlist(playlist_id: str, playlist: Playlist) -> None:
    q = QSqlQuery(connect())
    q.prepare(
        """
        INSERT OR REPLACE INTO playlist
        (playlist_id, title, description, channel, published, thumbnail_url, videos)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """
    )
    q.addBindValue(playlist_id)
    q.addBindValue(playlist.title)
    q.addBindValue(playlist.description)
    q.addBindValue(playlist.channel)
    q.addBindValue(playlist.published)
    q.addBindValue(playlist.thumbnail_url)
    q.addBindValue(playlist.videos)
    if not q.exec():
        logging.error(f"Saving playlist failed: {q.lastError().text()}")
    else:
        logging.debug(f"Saved playlist {playlist_id} to database")


def save_videos(playlist_id: str, videos: list[PlaylistVideo]) -> None:
    q = QSqlQuery(connect())
    for v in videos:
        q.prepare(
            """
            INSERT OR REPLACE INTO video
            (playlist_id, video_id, playlist_index, title, description, channel, published, thumbnail_url, thumbnail_file, duration, views, likes, comments, player)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
        )
        q.addBindValue(playlist_id)
        q.addBindValue(v.video_id)
        q.addBindValue(v.playlist_index)
        q.addBindValue(v.title)
        q.addBindValue(v.description)
        q.addBindValue(v.channel)
        q.addBindValue(v.published)
        q.addBindValue(v.thumbnail_url)
        q.addBindValue(v.thumbnail_file)
        q.addBindValue(v.duration)
        q.addBindValue(v.views)
        q.addBindValue(v.likes)
        q.addBindValue(v.comments)
        q.addBindValue(v.player)
        if not q.exec():
            logging.error(f"Saving video failed: {q.lastError().text()}")
    logging.debug(f"Saved {len(videos)} videos in playlist {playlist_id} to database")


def get_playlist_info(playlist_id: str) -> Playlist | None:
    q = QSqlQuery(connect())
    q.prepare(
        """
        SELECT title, description, channel, published, thumbnail_url, videos, updated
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
            published=q.value(3),
            thumbnail_url=q.value(4),
            videos=q.value(5),
            updated=q.value(6),
        )


def get_playlist_page(playlist_id: str, page: int, page_size: int) -> list[PlaylistVideo]:
    offset = (page - 1) * page_size
    q = QSqlQuery(connect())
    q.prepare(
        """
        SELECT video_id, playlist_index, title, channel, published, thumbnail_url, thumbnail_file, duration, views
        FROM video
        WHERE playlist_id = ?
        ORDER BY playlist_index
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
        video = PlaylistVideo(
            video_id=q.value(0),
            playlist_index=q.value(1),
            title=q.value(2),
            channel=q.value(3),
            published=q.value(4),
            thumbnail_url=q.value(5),
            thumbnail_file=q.value(6),
            duration=q.value(7),
            views=q.value(8)
        )
        results.append(video)
    return results


def count_saved_in_playlist(playlist_id: str) -> int:
    q = QSqlQuery(connect())
    q.prepare("SELECT COUNT(*) FROM video WHERE playlist_id = ?")
    q.addBindValue(playlist_id)
    if not q.exec():
        logging.error(f"Counting videos in playlist failed: {q.lastError().text()}")
        return 0
    if q.next():
        return q.value(0)
    return 0