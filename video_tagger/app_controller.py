from typing import Optional

from PySide6.QtCore import QTimer

from .settings_service import settings
from .translation_manager import TranslationManager
from windows.video_tagger import VideoTagger
from windows.welcome import WelcomeWindow


class AppController:
    def __init__(self, i18n: TranslationManager):
        self.i18n = i18n
        self.welcome: Optional[WelcomeWindow] = None
        self.video_tagger: Optional[VideoTagger] = None

        # Refresh the UI language when the language is changed in the settings
        settings().languageChanged.connect(self.refresh_language)

        self.show_welcome()

    def show_welcome(self):
        """Show the welcome window and connect the functions for opening other windows and closing the welcome window."""
        self.welcome = WelcomeWindow()
        self.welcome.welcome_video_tagger.on_open_video_tagger = self._open_video_tagger_from_welcome
        self.welcome.show()
    
    def close_welcome(self):
        """Close and delete the welcome window."""
        if self.welcome is not None:
            w = self.welcome
            self.welcome = None
            QTimer.singleShot(0, w.close)

    def _open_video_tagger_from_welcome(self):
        if self.video_tagger is None:
            self.video_tagger = VideoTagger()
        self.video_tagger.show()
        self.video_tagger.raise_()
        self.video_tagger.activateWindow()

        self.close_welcome()
    
    def refresh_language(self):
        self.i18n.install(settings().language())
        # Re-apply all text for currently visible windows
        if self.welcome:
            self.welcome.refresh_language()
        if self.video_tagger:
            self.video_tagger.refresh_language()