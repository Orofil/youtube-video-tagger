import os

from PySide6.QtCore import QLocale, QTranslator
from PySide6.QtWidgets import QApplication

from .settings_service import settings


class TranslationManager:
    def __init__(self, app: QApplication, base_dir: str):
        self._app = app
        self._base_dir = base_dir
        self._translator = None

    def _qm_path_for(self, lang_code: str) -> str:
        # app_fi.qm, app_sv.qm, app_en.qm
        return os.path.join(self._base_dir, f"video_tagger_{lang_code}.qm")

    def install(self, lang: str | None = None) -> str:
        """Install translator for lang. If lang is 'system' or None, use system default."""
        # Remove old translator
        if self._translator is not None:
            self._app.removeTranslator(self._translator)
            self._translator = None

        if lang is None:
            lang = settings().language()

        if lang == "system":
            lang = QLocale.system().name().split("_")[0]

        qm = self._qm_path_for(lang)
        t = QTranslator()
        if os.path.exists(qm) and t.load(qm):
            self._app.installTranslator(t)
            self._translator = t
            return lang

        return "en"