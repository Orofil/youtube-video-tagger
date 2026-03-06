from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QWidget, QPushButton, QVBoxLayout


class WelcomeVideoTagger(QWidget):
    def __init__(self):
        super().__init__()
        self.on_open_video_tagger = None

        self.btn_open = QPushButton(self.tr("Open Video Tagger"))
        self.btn_open.clicked.connect(self._open_video_tagger)
        font = self.btn_open.font()
        font.setPointSize(20)
        self.btn_open.setFont(font)
        self.btn_open.setFixedSize(QSize(250, 80))

        layout = QVBoxLayout(self)
        layout.addWidget(self.btn_open, alignment=Qt.AlignmentFlag.AlignCenter)
    
    def _open_video_tagger(self):
        if callable(self.on_open_video_tagger):
            self.on_open_video_tagger()

    def refresh_language(self):
        self.btn_open.setText(self.tr("Open Video Tagger"))