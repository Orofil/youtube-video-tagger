from typing import List, Optional

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QObject, Signal, QSettings

KEY_DEFAULT_DIR = "defaultDir"
DEFAULT_DEFAULT_DIR = None

KEY_LANGUAGE = "ui/language"
DEFAULT_LANGUAGE = "system"

KEY_THEME = "ui/theme"
DEFAULT_THEME = "System"

KEY_RECENTS = "recentFiles"
KEY_MAX_RECENTS = "maxRecents"
DEFAULT_MAX_RECENTS = 10


class SettingsService(QObject):
    defaultDirChanged = Signal(str)
    languageChanged = Signal(str)
    themeChanged = Signal(str)
    maxRecentsChanged = Signal(int)
    recentFilesChanged = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._settings = QSettings()

    def language(self) -> str:
        return self._settings.value(KEY_LANGUAGE, DEFAULT_LANGUAGE, type=str)

    def set_language(self, t: str):
        cur = self.language()
        if cur != t:
            self._settings.setValue(KEY_LANGUAGE, t)
            
            self.languageChanged.emit(t)

    # TODO implement functionality
    def theme(self) -> str:
        return self._settings.value(KEY_THEME, DEFAULT_THEME, type=str)

    def set_theme(self, t: str):
        cur = self.theme()
        if cur != t:
            self._settings.setValue(KEY_THEME, t)
            self.themeChanged.emit(t)


# Global singleton for settings access

_settings_singleton: Optional[SettingsService] = None

def init_settings_service(parent=None) -> SettingsService:
    global _settings_singleton
    if _settings_singleton is None:
        if parent is None:
            parent = QApplication.instance()
        _settings_singleton = SettingsService(parent=parent)
    return _settings_singleton

def settings() -> SettingsService:
    return init_settings_service()