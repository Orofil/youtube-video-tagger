from datetime import datetime, timedelta
from typing import override

from sqlalchemy.exc import SQLAlchemyError
from PySide6.QtCore import (
    Signal, Qt, QUrl, QSize, QTimer, QTime, QDate, QDateTime, QRegularExpression, QStringListModel
)
from PySide6.QtGui import QDesktopServices, QIcon, QRegularExpressionValidator, QShortcut, QKeySequence
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QListWidgetItem, QDialog, QFormLayout, QCheckBox, QLineEdit,
    QDateTimeEdit, QDialogButtonBox, QLabel, QPushButton, QHBoxLayout, QListWidget, QScrollArea,
    QFrame, QTextEdit, QTimeEdit, QSpinBox, QMessageBox, QCompleter, QMenu, QInputDialog
)

import res.resources_rc # For QICons
import video_tagger.database as db
from utils.utils import simplify_number, format_duration
from video_tagger.models import PlaylistVideo, Tag, Video, VideoTag


class EditVideoDialog(QDialog):
    # Shown in date fields that have no value
    EMPTY_DATETIME = QDateTime(QDate(1900, 1, 1), QTime(0, 0))

    def __init__(self, video):
        super().__init__()
        self.setWindowTitle("Edit Video")
        self.video: Video = video

        self.widgets = {}
        # Python types of the fields, decided by the database columns since values can be None
        self.types = {}

        layout = QFormLayout(self)

        for column in Video.__table__.columns:
            field = column.key
            value = getattr(video, field)
            field_type = column.type.python_type
            self.types[field] = field_type

            if field == "description":
                w = QTextEdit(value or "")
            elif field_type is bool:
                w = QCheckBox()
                w.setChecked(bool(value))
            elif field_type is datetime:
                w = QDateTimeEdit()
                w.setMinimumDateTime(self.EMPTY_DATETIME)
                w.setSpecialValueText(" ")
                w.setDateTime(self.EMPTY_DATETIME if value is None else value)
                w.setCalendarPopup(True)
                w.setDisplayFormat("yyyy/MM/dd HH:mm:ss")
            elif field_type is timedelta:
                w = QTimeEdit()
                w.setDisplayFormat("HH:mm:ss")
                total_seconds = 0 if value is None else int(value.total_seconds())
                hours = total_seconds // 3600
                minutes = (total_seconds % 3600) // 60
                seconds = total_seconds % 60
                w.setTime(QTime(hours, minutes, seconds))
            elif field_type is int:
                w = QLineEdit("" if value is None else str(value))
                w.setValidator(QRegularExpressionValidator(QRegularExpression(R"[0-9]*")))
            else:
                w = QLineEdit("" if value is None else str(value))
            
            if field in ("id", "updated"):
                w.setDisabled(True)

            self.widgets[field] = w
            layout.addRow(field, w)

        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )

        # Don't activate with Return by default
        ok_button = buttons.button(QDialogButtonBox.Ok)
        ok_button.setAutoDefault(False)
        ok_button.setDefault(False)

        cancel_button = buttons.button(QDialogButtonBox.Cancel)
        cancel_button.setAutoDefault(False)
        cancel_button.setDefault(False)

        layout.addRow(buttons)

        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

    def apply_changes(self):
        for field, widget in self.widgets.items():
            if not widget.isEnabled():
                continue

            if isinstance(widget, QCheckBox):
                setattr(self.video, field, widget.isChecked())
            elif isinstance(widget, QTimeEdit):
                time = widget.time()
                total_seconds = time.hour() * 3600 + time.minute() * 60 + time.second()
                setattr(self.video, field, timedelta(seconds=total_seconds) if total_seconds else None)
            elif isinstance(widget, QDateTimeEdit):
                dt = widget.dateTime()
                setattr(self.video, field, None if dt == self.EMPTY_DATETIME else dt.toPython())
            elif isinstance(widget, QTextEdit):
                setattr(self.video, field, widget.toPlainText() or None)
            else:
                text = widget.text().strip()
                if self.types[field] is int:
                    setattr(self.video, field, int(text) if text else None)
                else:
                    setattr(self.video, field, text or None)


class CollapsibleText(QWidget):
    def __init__(self, text="", collapsed_lines=3):
        super().__init__()

        self.collapsed_lines = collapsed_lines
        self.expanded = False

        self.label = QLabel(text)
        self.label.setWordWrap(True)
        self.label.setTextInteractionFlags(Qt.TextSelectableByMouse)

        self.button = QPushButton("Show more")
        self.button.setFlat(True)
        self.button.setCursor(Qt.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.label)
        layout.addWidget(self.button, alignment=Qt.AlignLeft)

        self.button.clicked.connect(self.toggle)

        self.update_height()

    def set_text(self, text):
        self.label.setText(text)

    def collapsed_height(self):
        fm = self.label.fontMetrics()
        return fm.lineSpacing() * self.collapsed_lines + 6

    def expanded_height(self):
        doc = self.label.fontMetrics().boundingRect(
            0,
            0,
            self.label.width() if self.label.width() > 0 else 600,
            10000,
            Qt.TextWordWrap,
            self.label.text(),
        )
        return doc.height() + 6

    def toggle(self):
        self.expanded = not self.expanded
        self.update_height()

    def update_height(self):
        if self.expanded:
            self.label.setMaximumHeight(self.expanded_height())
            self.button.setText("Show less")
        else:
            self.label.setMaximumHeight(self.collapsed_height())
            self.button.setText("Show more")

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.expanded:
            self.label.setMaximumHeight(self.expanded_height())


class MetadataRow(QWidget):
    def __init__(self):
        super().__init__()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        self.views = QLabel()
        self.likes = QLabel()
        self.comments = QLabel()
        self.duration = QLabel()
        self.updated = QLabel()

        for w in (self.views, self.likes, self.comments, self.duration, self.updated):
            w.setStyleSheet("color:gray;")
            w.setAlignment(Qt.AlignRight)
            layout.addWidget(w)

        layout.addStretch()
        
    def set_video(self, video: Video):
        self.views.setText(f"{simplify_number(video.views)} views")
        self.likes.setText(f"👍 {simplify_number(video.likes)}")
        self.comments.setText(f"💬 {simplify_number(video.comments)}")
        self.duration.setText(f"⏱ {format_duration(video.duration)}")


class NoteEdit(QTextEdit):
    focus_lost = Signal()

    @override
    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        self.focus_lost.emit()


class TagInput(QWidget):
    """A text field with autocomplete for creating and adding tags,
    and a list widget for listing the added tags.
    
    Tags can be renamed and deleted.
    """
    tags_changed = Signal(list)
    tag_rename_requested = Signal(str, str)  # old name, new name
    tag_delete_requested = Signal(str)

    def __init__(self):
        super().__init__()

        self.tags = []

        self.input = QLineEdit()
        self.add_button = QPushButton("Add tag")

        # Autocomplete
        self.completer_model = QStringListModel(self)
        self.completer = QCompleter(self.completer_model, self)
        self.completer.setCaseSensitivity(Qt.CaseInsensitive)
        self.completer.setFilterMode(Qt.MatchContains)
        self.input.setCompleter(self.completer)

        self.tag_list = QListWidget()
        self.tag_list.setMaximumHeight(120)
        # Custom context menu
        self.tag_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tag_list.customContextMenuRequested.connect(self.show_tag_menu)
        # Remove tags with Delete
        self.remove_shortcut = QShortcut(QKeySequence(Qt.Key_Delete), self.tag_list)
        self.remove_shortcut.setContext(Qt.WidgetShortcut)
        self.remove_shortcut.activated.connect(self.remove_selected_tag)

        top = QHBoxLayout()
        top.addWidget(self.input)
        top.addWidget(self.add_button)

        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(self.tag_list)

        self.add_button.clicked.connect(self.add_tag)
        self.input.returnPressed.connect(self.add_tag)

    def add_tag(self):
        tag = self.input.text().strip()

        if not tag or tag in self.tags:
            return

        self.tags.append(tag)
        item = QListWidgetItem(tag)
        self.tag_list.addItem(item)

        self.input.clear()
        self.tags_changed.emit(list(self.tags))

    def set_completions(self, names: list[str]):
        self.completer_model.setStringList(names)

    def remove_tag(self, tag: str):
        """Remove a tag from the video."""
        if tag not in self.tags:
            return
        self.tags.remove(tag)
        for item in self.tag_list.findItems(tag, Qt.MatchExactly):
            self.tag_list.takeItem(self.tag_list.row(item))
        self.tags_changed.emit(list(self.tags))

    def remove_selected_tag(self):
        item = self.tag_list.currentItem()
        if item is not None:
            self.remove_tag(item.text())

    def show_tag_menu(self, pos):
        """Show a context menu for editing a tag."""
        item = self.tag_list.itemAt(pos)
        if item is None:
            return
        
        tag = item.text()
        menu = QMenu(self)
        remove_action = menu.addAction(self.tr("Remove from video"))
        rename_action = menu.addAction(self.tr("Rename tag"))
        delete_action = menu.addAction(self.tr("Delete tag"))
        chosen = menu.exec(self.tag_list.mapToGlobal(pos))

        if chosen is remove_action:
            self.remove_tag(tag)
        elif chosen is rename_action:
            new_name, ok = QInputDialog.getText(self, self.tr("Rename tag"), self.tr("New name:"), text=tag)
            new_name = new_name.strip()
            if ok and new_name and new_name != tag:
                self.tag_rename_requested.emit(tag, new_name)
        elif chosen is delete_action:
            answer = QMessageBox.question(
                self,
                self.tr("Delete tag"),
                self.tr("Delete the tag \"%1\" from all videos?").replace("%1", tag),
            )
            if answer == QMessageBox.Yes:
                self.tag_delete_requested.emit(tag)

    def set_tags(self, tags: list[str]):
        """Replace the shown tags without emitting `tags_changed`."""
        self.clear()
        self.tags = list(tags)
        self.tag_list.addItems(self.tags)

    def clear(self):
        self.tags = []
        self.input.clear()
        self.tag_list.clear()


class VideoEditor(QWidget):
    def __init__(self):
        super().__init__()
        self.root = QVBoxLayout(self)

        # Header
        self.header_main = QHBoxLayout()
        self.header_sub = QHBoxLayout()
        self.left_side = QVBoxLayout()

        self.title_label = QLabel()
        self.title_label.setStyleSheet("font-size:18px;font-weight:bold;")
        self.title_label.setWordWrap(True)

        self.subtitle_label = QLabel()
        self.subtitle_label.setStyleSheet("color:gray;")
        
        self.update_label = QLabel()
        self.update_label.setStyleSheet("color:gray;")

        self.yt_btn = QPushButton()
        self.yt_btn.setIcon(QIcon(":/icons/youtube"))
        self.yt_btn.setFixedSize(28, 28)
        self.yt_btn.setStyleSheet("""
            QPushButton {
                background-color: #cc0000;
                color: white;
            }
            QPushButton:hover {
                background-color: #d41818;
            }
            QPushButton:pressed {
                background-color: #990000;
            }
        """)
        self.yt_btn.clicked.connect(lambda: ...) # To avoid warning when disconnecting for the first time

        self.search_btn = QPushButton()
        self.search_btn.setIcon(QIcon(":/icons/globe"))
        self.search_btn.setFixedSize(28, 28)
        self.search_btn.clicked.connect(lambda: ...)

        self.edit_btn = QPushButton("Edit")
        self.edit_btn.setFixedSize(40, 40)
        self.edit_btn.clicked.connect(lambda: ...)

        self.header_main.addWidget(self.title_label)
        self.header_main.addStretch()
        self.header_main.addWidget(self.yt_btn)
        self.header_main.addWidget(self.search_btn)
        self.header_main.addWidget(self.edit_btn)
        
        self.header_sub.addWidget(self.subtitle_label)
        self.header_sub.addStretch()
        self.header_sub.addWidget(self.update_label)

        self.root.addLayout(self.header_main)
        self.root.addLayout(self.header_sub)

        # Scroll area
        self.scroll: QScrollArea = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                margin: 0px;
                padding: 0px;
                border-top: 2px solid palette(midlight);
            }
            QScrollBar {
                margin: 0px;
                padding: 0px;
            }
        """)

        self.content = QWidget()
        self.content_layout = QVBoxLayout(self.content)
        self.content_layout.setContentsMargins(0, 0, 0, 0)

        # Embedded YouTube player
        self.player = QWebEngineView()
        self.player.setMinimumHeight(168)
        self.player.setStyleSheet("""
            QWebEngineView {
                margin: 0px;
                padding: 0px;
                border: none;
            }
        """)
        self.content_layout.addWidget(self.player)

        # Metadata and description layout
        metadata_desc_layout = QHBoxLayout()
        metadata_desc_layout.setContentsMargins(0, 0, 0, 0)
        metadata_desc_layout.setSpacing(20)
        
        self.description = CollapsibleText()
        metadata_desc_layout.addWidget(self.description, 1)
        
        self.metadata_row = MetadataRow()
        self.metadata_row.setMaximumWidth(200)
        metadata_desc_layout.addWidget(self.metadata_row, 0, Qt.AlignTop | Qt.AlignRight)
        
        self.content_layout.addLayout(metadata_desc_layout)
        
        # Separator
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        self.content_layout.addWidget(line)
        
        # Note
        self.playlist_video: PlaylistVideo | None = None
        self.note = NoteEdit()
        self.note.focus_lost.connect(self.save_note)
        self.content_layout.addWidget(QLabel("Note"))
        self.content_layout.addWidget(self.note)

        # Tag input
        self.tag_input = TagInput()
        self.tag_input.tags_changed.connect(self.save_tags)
        self.tag_input.tag_rename_requested.connect(self.rename_tag)
        self.tag_input.tag_delete_requested.connect(self.delete_tag)
        self.content_layout.addWidget(QLabel("Tags"))
        self.content_layout.addWidget(self.tag_input)

        self.content_layout.addStretch()
        
        self.scroll.setWidget(self.content)

        self.root.addWidget(self.scroll)

    def set_video(self, playlist_video: PlaylistVideo):
        # Selecting another row may not move focus out of the note first
        self.save_note()
        self.playlist_video = playlist_video
        video = playlist_video.video

        # Update header
        self.title_label.setText(video.title or "Untitled")
        self.subtitle_label.setText(f"{video.channel or "Unknown channel"} • {video.published.strftime('%Y-%m-%d') if video.published else "Unknown date"}")
        self.update_label.setText(f"Updated {video.updated.strftime('%Y/%m/%d')}" if video.updated else "")

        # Connect buttons
        yt_url = f"https://youtube.com/watch?v={video.id}&list={playlist_video.playlist_id}&index={playlist_video.playlist_index + 1}"
        self.yt_btn.setToolTip(yt_url)
        self.yt_btn.clicked.disconnect()
        self.yt_btn.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl(yt_url))
        )

        search_url = f"https://duckduckgo.com/?q=youtube+%22{video.id}%22"
        self.search_btn.setToolTip(search_url.replace("%22", "\""))
        self.search_btn.clicked.disconnect()
        self.search_btn.clicked.connect(
            lambda: QDesktopServices.openUrl(
                QUrl(search_url)
            )
        )

        self.edit_btn.setEnabled(video.deleted)
        self.edit_btn.clicked.disconnect()
        self.edit_btn.clicked.connect(self.edit_video)

        # Embedded YouTube player
        if not video.player:
            self.player.hide()
        else:
            self.player.show()
        self.player.setHtml(f'''
            <!DOCTYPE html>
            <html>
            <head>
                <style>
                    body, html {{
                        margin: 0;
                        padding: 0;
                        width: 100%;
                        height: 100%;
                    }}
                    iframe {{
                        display: block;
                        width: 100%;
                        height: 100%;
                        border: none;
                        margin: 0;
                        padding: 0;
                    }}
                </style>
            </head>
            <body>
                <iframe
                    src="//www.youtube.com/embed/{video.id}"
                    allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                    referrerpolicy="strict-origin-when-cross-origin"
                    allowfullscreen>
                </iframe>
            </body>
            </html>
        ''', baseUrl=yt_url)

        QTimer.singleShot(0, self.update_video_player_size)

        # Metadata
        self.metadata_row.set_video(video)

        # Description
        self.description.set_text(video.description or "")

        # Note
        self.note.setPlainText(playlist_video.note or "")

        # Tag input
        self.tag_input.set_tags(sorted(t.tag.name for t in playlist_video.tags))
        self.refresh_tag_completions()

    def refresh_tag_completions(self):
        try:
            self.tag_input.set_completions(db.get_tag_names())
        except SQLAlchemyError:
            pass

    def update_video_player_size(self):
        width = self.player.width()
        if width < 608:
            height = round(width * 9 / 16)
        else:
            height = 342
        self.player.setFixedHeight(height)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_video_player_size()

    def edit_video(self):
        dlg = EditVideoDialog(self.playlist_video.video)
        if dlg.exec():
            dlg.apply_changes()
            try:
                db.save_video_details(self.playlist_video.video)
            except SQLAlchemyError:
                QMessageBox.warning(self, self.tr("Error"), self.tr("Saving the video failed."))
            self.set_video(self.playlist_video)

    def save_note(self):
        """Save the note if it was changed. Called when the note loses focus or the video changes."""
        pv = self.playlist_video
        if pv is None:
            return
        note = self.note.toPlainText() or None
        if note == pv.note:
            return
        try:
            db.save_note(pv.id, note)
        except SQLAlchemyError:
            QMessageBox.warning(self, self.tr("Error"), self.tr("Saving the note failed."))
            return
        pv.note = note

    def save_tags(self, tags: list[str]):
        pv = self.playlist_video
        if pv is None:
            return
        try:
            saved = db.save_tags(pv.id, tags)
        except SQLAlchemyError:
            QMessageBox.warning(self, self.tr("Error"), self.tr("Saving the tags failed."))
            self.tag_input.set_tags(sorted(t.tag.name for t in pv.tags))
            return
        pv.tags = [VideoTag(playlist_video_id=pv.id, tag_id=t.id, tag=t) for t in saved]
        self.refresh_tag_completions()

    def reload_tags(self):
        """Re-read the current video's tags after a tag was renamed or deleted."""
        pv = self.playlist_video
        if pv is not None:
            self.tag_input.set_tags(db.get_video_tag_names(pv.id))
            pv.tags = [
                VideoTag(playlist_video_id=pv.id, tag=Tag(name=name))
                for name in self.tag_input.tags
            ]
        self.refresh_tag_completions()

    def rename_tag(self, old_name: str, new_name: str):
        try:
            db.rename_tag(old_name, new_name)
            self.reload_tags()
        except SQLAlchemyError:
            QMessageBox.warning(self, self.tr("Error"), self.tr("Renaming the tag failed."))

    def delete_tag(self, name: str):
        try:
            db.delete_tag(name)
            self.reload_tags()
        except SQLAlchemyError:
            QMessageBox.warning(self, self.tr("Error"), self.tr("Deleting the tag failed."))
    
    @override
    def minimumSizeHint(self) -> QSize:
        return QSize(300, 0)