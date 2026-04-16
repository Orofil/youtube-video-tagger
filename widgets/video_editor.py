from datetime import datetime, timedelta
from typing import override

from PySide6.QtCore import Qt, QUrl, QSize, QTimer, QTime, QRegularExpression
from PySide6.QtGui import QDesktopServices, QIcon, QRegularExpressionValidator
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QListWidgetItem, QDialog, QFormLayout, QCheckBox, QLineEdit,
    QDateTimeEdit, QDialogButtonBox, QLabel, QPushButton, QHBoxLayout, QListWidget, QScrollArea,
    QFrame, QTextEdit, QTimeEdit, QSpinBox
)

import res.resources_rc # For QICons
from utils.utils import simplify_number, format_duration
from video_tagger.dataclasses import PlaylistVideo, Video


class EditVideoDialog(QDialog):
    def __init__(self, video):
        super().__init__()
        self.setWindowTitle("Edit Video")
        self.video: Video = video

        self.widgets = {}

        layout = QFormLayout(self)

        for field, value in video.__dict__.items():
            if field == "description":
                w = QTextEdit(str(value))
            
            elif isinstance(value, bool):
                w = QCheckBox()
                w.setChecked(value)
            elif isinstance(value, datetime) or field in ("published", "updated", "added"):
                w = QDateTimeEdit(value)
                w.setCalendarPopup(True)
                w.setDisplayFormat("yyyy/MM/dd HH:mm:ss")
            elif isinstance(value, timedelta) or field == "duration":
                w = QTimeEdit()
                w.setDisplayFormat("HH:mm:ss")
                total_seconds = int(value.total_seconds())
                hours = total_seconds // 3600
                minutes = (total_seconds % 3600) // 60
                seconds = total_seconds % 60
                w.setTime(QTime(hours, minutes, seconds))
            elif isinstance(value, int) or field in ("views", "likes", "comments"):
                w = QLineEdit("" if value is None else str(value))
                w.setValidator(QRegularExpressionValidator(QRegularExpression(R"[0-9]*")))
            else:
                w = QLineEdit("" if value is None else str(value))
            
            if field in ("video_id", "updated"):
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
            val = getattr(self.video, field)

            if isinstance(widget, QCheckBox):
                setattr(self.video, field, widget.isChecked())
            elif isinstance(widget, QTimeEdit):
                time = widget.time()
                total_seconds = time.hour() * 3600 + time.minute() * 60 + time.second()
                setattr(self.video, field, timedelta(seconds=total_seconds))
            elif isinstance(widget, QDateTimeEdit):
                setattr(self.video, field, widget.dateTime().toPython())
            elif isinstance(widget, QTextEdit):
                setattr(self.video, field, widget.toPlainText())
            else:
                text = widget.text().strip()
                if isinstance(val, int):
                    setattr(self.video, field, int(text) if text else None)
                elif isinstance(val, timedelta):
                    setattr(self.video, field, None)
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


class TagInput(QWidget):
    def __init__(self):
        super().__init__()

        self.tags = []

        self.input = QLineEdit()
        self.add_button = QPushButton("Add tag")

        self.tag_list = QListWidget()
        self.tag_list.setMaximumHeight(120)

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
    
    def clear(self):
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
        self.note = QTextEdit()
        self.content_layout.addWidget(QLabel("Note"))
        self.content_layout.addWidget(self.note)

        # Tag input
        self.tag_input = TagInput()
        self.content_layout.addWidget(QLabel("Tags"))
        self.content_layout.addWidget(self.tag_input)

        self.content_layout.addStretch()
        
        self.scroll.setWidget(self.content)

        self.root.addWidget(self.scroll)

    def set_video(self, playlist_video: PlaylistVideo):
        self.playlist_video = playlist_video
        video = playlist_video.video

        # Update header
        self.title_label.setText(video.title or "Untitled")
        self.subtitle_label.setText(f"{video.channel or "Unknown channel"} • {video.published.strftime('%Y-%m-%d') if video.published else "Unknown date"}")
        self.update_label.setText(f"Updated {video.updated.strftime('%Y/%m/%d')}")

        # Connect buttons
        yt_url = f"https://youtube.com/watch?v={video.video_id}&list={playlist_video.playlist_id}&index={playlist_video.playlist_index}"
        self.yt_btn.setToolTip(yt_url)
        self.yt_btn.clicked.disconnect()
        self.yt_btn.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl(yt_url))
        )

        search_url = f"https://duckduckgo.com/?q=youtube+%22{video.video_id}%22"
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
                    src="//www.youtube.com/embed/{video.video_id}"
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
        self.description.set_text(video.description)

        # Note
        self.note.clear()
        
        # Tag input
        self.tag_input.clear()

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
            self.set_video(self.playlist_video)
    
    @override
    def minimumSizeHint(self) -> QSize:
        return QSize(300, 0)