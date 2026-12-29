import logging
import re

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QLabel, QHeaderView, QProgressBar, QGraphicsBlurEffect, QStackedLayout, QMainWindow, QDockWidget
)
from PySide6.QtGui import QPixmap
from PySide6.QtCore import Qt, QSize, Signal, QRunnable, QThreadPool

import requests

from utils.utils import format_duration
import video_tagger.database as db
from video_tagger.models import PlaylistVideo
import video_tagger.youtube_api as api
from widgets.page_navigator import PageNavigator
from widgets.video_editor import VideoEditor


logger = logging.getLogger(__name__)


class LoadingOverlay(QWidget):
    """Overlay widget showing loading progress during API calls."""
    
    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet("background-color: rgba(0, 0, 0, 60);")
        
        root = QVBoxLayout(self)
        root.setAlignment(Qt.AlignCenter)

        card = QWidget()
        card.setStyleSheet("""
            QWidget {
                background-color: rgb(40,40,40);
                border-radius: 10px;
            }
        """)
        card.setFixedWidth(420)

        card_layout = QVBoxLayout(card)
        card_layout.setSpacing(12)
        card_layout.setContentsMargins(20,20,20,20)

        # Status label
        self.status_label = QLabel("Loading...")
        self.status_label.setStyleSheet(
            "color: white; font-size: 14px;"
        )
        self.status_label.setWordWrap(True)

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                background-color: rgb(70,70,70);
                border-radius: 5px;
                height: 16px;
            }
            QProgressBar::chunk {
                background-color: rgb(245,86,107);
                border-radius: 5px;
            }
        """)

        card_layout.addWidget(self.status_label)
        card_layout.addWidget(self.progress_bar)

        root.addWidget(card)
    
    def update_progress(self, page, reached_index, target_index):
        """Update the loading indicator with current progress."""
        self.status_label.setText(
            f"Fetching playlist data...\n"
            f"Page {page}  •  Video {reached_index} / {target_index}"
        )
        self.progress_bar.setMaximum(max(1, target_index))
        self.progress_bar.setValue(reached_index)


class ThumbnailLoader(QRunnable):
    """Load and process a thumbnail image in a background thread."""
    
    def __init__(self, thumb_url, row, parent):
        super().__init__()
        self.thumb_url = thumb_url
        self.row = row
        self.parent = parent
    
    def run(self):
        try:
            if self.thumb_url:
                thumb_data = requests.get(self.thumb_url, timeout=5).content
                pixmap = QPixmap()
                pixmap.loadFromData(thumb_data)
                scaled_pixmap = pixmap.scaled(120, 90, Qt.KeepAspectRatio)
                self.parent.on_thumbnail_loaded(self.row, scaled_pixmap)
        except Exception as e:
            print(f"Error loading thumbnail: {e}")


PAGE_SIZE = 50


def extract_playlist_id(url):
    match = re.search(r"list=([A-Za-z0-9_-]+)", url)
    return match.group(1) if match else None


class VideoTagger(QMainWindow):
    playlistChanged = Signal(int)
    """Number of pages."""
    loadingChanged = Signal(bool)
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("YouTube Playlist Viewer")
        self.resize(QSize(900, 700))

        self.youtube = None
        self.current_playlist_id = None
        self.total_videos = 0
        self.video_ids = {}
        self._total_pages = 1
        self._current_page = 1
        self._loaded_page = None

        # API page tokens, maps pageNumber -> pageToken, token for page 1 is always None
        self._page_tokens = {1: None}
        # Highest page already fetched from the API
        self._last_fetched_page = 0
        
        # Thread pool for thumbnail loading
        self.thread_pool = QThreadPool()

        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        layout = QVBoxLayout(self.central_widget)

        # Top input area
        top_bar = QHBoxLayout()
        self.input = QLineEdit()
        self.input.setPlaceholderText("Paste YouTube playlist link...")
        self.fetch_btn = QPushButton("Fetch")
        self.fetch_btn.clicked.connect(self.fetch_playlist)
        top_bar.addWidget(self.input)
        top_bar.addWidget(self.fetch_btn)
        layout.addLayout(top_bar)

        # Top paginator
        self.nav = PageNavigator()
        self.nav.setMaximumWidth(400)
        layout.addWidget(self.nav, alignment=Qt.AlignmentFlag.AlignHCenter)
        self.nav.pageChanged.connect(lambda page: self.set_current_page(page))
        self.playlistChanged.connect(lambda pages: self.nav.set_pages(pages))

        # Table container
        self.table_container = QWidget()
        self.table_stack = QStackedLayout(self.table_container)
        self.table_stack.setStackingMode(QStackedLayout.StackAll)

        # Table
        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels([
            "#", "Thumbnail", "Title", "Creator", "Uploaded", "Added", "Length", "Views"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table.setColumnWidth(0, 40) # Index
        self.table.setColumnWidth(1, 120) # Thumbnail
        self.table.setColumnWidth(2, 260) # Title
        self.table.cellClicked.connect(lambda row, column: self.select_row(row))
        
        self.table_stack.addWidget(self.table)
        layout.addWidget(self.table_container)
        
        # Loading overlay
        self.loading_overlay = LoadingOverlay(self)
        self.table_stack.addWidget(self.loading_overlay)
        self.loading_overlay.hide()
        
        # TODO reuse this blur effect (currently getting deleted)
        self.blur_effect = QGraphicsBlurEffect()
        self.blur_effect.setBlurRadius(8)
        self.loadingChanged.connect(self.on_loading_changed)
        
        # Video editing section, docked
        self.video_editor = VideoEditor()
        
        self.editor_dock = QDockWidget(self.tr("Edit Video"), self)
        self.editor_dock.setWidget(self.video_editor)
        self.editor_dock.hide()
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.editor_dock)
        
        db.init_db()

    def select_row(self, row) -> None:
        video = db.get_playlist_video(self.current_playlist_id, self.video_ids[row])
        if video is None:
            logger.warning(f"Video {self.video_ids[row]} not found in database")
            return
        self.video_editor.set_video(video)
        self.editor_dock.show()

    def current_page(self) -> int:
        return self._current_page
    
    def set_current_page(self, page: int) -> None:
        if page == self._current_page:
            return
        self._current_page = page
        self.load_current_page()

    def fetch_playlist(self) -> None:
        url = self.input.text().strip()
        playlist_id = extract_playlist_id(url)
        if not playlist_id:
            return

        cached_count = db.count_saved_in_playlist(playlist_id)
        logger.info(f"Videos cached for playlist {playlist_id}: {cached_count}")
        if cached_count == 0:
            if not self.youtube:
                self.youtube = api.get_youtube_service()

            playlist_info, _, _ = api.fetch_playlist_info(self.youtube, playlist_id)
            if playlist_info is None:
                return
            page_videos, next_token, _ = api.fetch_playlist_page(self.youtube, playlist_id, PAGE_SIZE)

            # The playlist must be saved before its videos
            db.save_playlist(playlist_info)
            db.save_playlist_videos(playlist_id, page_videos)

            self.total_videos = playlist_info.video_count or 0
            self._page_tokens = {1: None, 2: next_token}
            self._last_fetched_page = 1
        else:
            playlist_info = db.get_playlist_info(playlist_id)
            self.total_videos = max(cached_count, playlist_info.video_count or 0)

            # Page tokens are unknown, so fetching missing pages starts from the first page
            self._page_tokens = {1: None}
            self._last_fetched_page = 0

        self.current_playlist_id = playlist_id
        self._total_pages = max(1, (self.total_videos + PAGE_SIZE - 1) // PAGE_SIZE)

        self._current_page = 1
        self._loaded_page = None
        self.nav.set_current_page(1)
        self.playlistChanged.emit(self._total_pages)
        self.load_current_page()

    def load_current_page(self) -> None:
        # Return if page is already loaded
        if not self.current_playlist_id or self._loaded_page == self._current_page:
            return

        page = self._current_page
        videos = db.get_playlist_page(self.current_playlist_id, page, PAGE_SIZE)
        expected_count = min(PAGE_SIZE, self.total_videos - (page - 1) * PAGE_SIZE)
        if len(videos) < expected_count:
            # Page is not fully cached, so fetch from API up to this page
            self._ensure_pages_fetched(page * PAGE_SIZE - 1)
            videos = db.get_playlist_page(self.current_playlist_id, page, PAGE_SIZE)

        self.populate_table(videos)

    def _ensure_pages_fetched(self, target_index: int) -> None:
        """
        Make sure the database contains videos up to `target_index`.
        
        Calls the API to get from the last fetched page to the page containing
        target index, storing the page tokens on the way.
        """
        target_page = target_index // PAGE_SIZE + 1
        if self._last_fetched_page >= target_page:
            return

        page = 1
        token = None
        
        # Try continuing from the last fetched page
        if self._last_fetched_page:
            page = self._last_fetched_page + 1
            token = self._page_tokens.get(page)
            if token is None: # The last page has already been fetched
                return

        if not self.youtube:
            self.youtube = api.get_youtube_service()

        # Show loading overlay
        self.loadingChanged.emit(True)
        
        try:
            reached_index = (page - 1) * PAGE_SIZE - 1
            # API requests for each page until the target page is reached
            while page <= target_page:
                logger.info(f"Fetching page {page} of playlist, so far reached index {reached_index}")
                
                # Update loading indicator
                self.loading_overlay.update_progress(page, max(0, reached_index), target_index)
                
                videos, token, _ = api.fetch_playlist_page(
                    self.youtube, self.current_playlist_id, PAGE_SIZE, page_token=token
                )
                db.save_playlist_videos(self.current_playlist_id, videos)
                
                self._page_tokens[page + 1] = token
                self._last_fetched_page = page
                if videos:
                    # Max index on current page
                    reached_index = max(v.playlist_index for v in videos)
                if token is None: # Stop if on the last page
                    break
                page += 1
        finally:
            self.loadingChanged.emit(False)

    def populate_table(self, videos: list[PlaylistVideo]):
        self.table.setRowCount(len(videos))

        for row, pv in enumerate(videos):
            v = pv.video
            self.video_ids[row] = v.id
            
            # Index
            self.table.setItem(row, 0, QTableWidgetItem(str(pv.playlist_index + 1)))

            # Thumbnail - load asynchronously
            thumbnail_label = QLabel()
            self.table.setCellWidget(row, 1, thumbnail_label)
            
            loader = ThumbnailLoader(v.thumbnail_url, row, self)
            self.thread_pool.start(loader)

            # Title
            title_label = QLabel()
            title_text = v.title
            title_url = None
            if not v.deleted:
                title_url = f"https://youtube.com/watch?v={v.id}&list={pv.playlist_id}&index={pv.playlist_index + 1}"
                title_label.setToolTip(title_text)
            else:
                # If the video is missing, search for it on Duckduckgo
                title_text = v.id
                title_url = f"https://duckduckgo.com/?q=youtube+%22{v.id}%22"
                title_label.setStyleSheet("color: #da4167;") # TODO not working
                title_label.setToolTip(title_url.replace("%22", "\""))
            title_label.setText(f"<a href=\"{title_url}\">{title_text}</a>")
            title_label.setTextFormat(Qt.TextFormat.RichText)
            title_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
            title_label.setOpenExternalLinks(True)
            title_label.setContentsMargins(4, 0, 0, 0)
            
            self.table.setCellWidget(row, 2, title_label)

            # Creator
            self.table.setItem(row, 3, QTableWidgetItem(v.channel))
            
            # Video published
            published_item = QTableWidgetItem("" if v.published is None else v.published.strftime("%Y-%m-%d"))
            if v.published:
                published_item.setToolTip(v.published.strftime("%Y-%m-%d %H:%M:%S"))
            self.table.setItem(row, 4, published_item)

            # Added to playlist
            added_item = QTableWidgetItem("" if pv.added is None else pv.added.strftime("%Y-%m-%d"))
            if pv.added:
                added_item.setToolTip(pv.added.strftime("%Y-%m-%d %H:%M:%S"))
            self.table.setItem(row, 5, added_item)

            # Duration
            self.table.setItem(row, 6, QTableWidgetItem(format_duration(v.duration)))

            # Views
            self.table.setItem(row, 7, QTableWidgetItem("" if v.views is None else str(v.views)))
        
        self._loaded_page = self._current_page
    
    def on_thumbnail_loaded(self, row, pixmap):
        """Called when a thumbnail has been loaded from the background thread."""
        # Check if the row is still valid (in case page changed)
        if row < self.table.rowCount():
            thumbnail_label = self.table.cellWidget(row, 1)
            if thumbnail_label:
                thumbnail_label.setPixmap(pixmap)
    
    def on_loading_changed(self, loading):
        if loading:
            self.table.setGraphicsEffect(self.blur_effect)
            self.table.setDisabled(True)
            self.loading_overlay.show()
            self.loading_overlay.raise_()
        else:
            self.table.setGraphicsEffect(None)
            self.table.setDisabled(False)
            self.loading_overlay.hide()
    
    def refresh_language(self):
        ... # TODO
