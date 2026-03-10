import logging
import os
import sys

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

from video_tagger.app_controller import AppController
from video_tagger.settings_service import init_settings_service
from video_tagger.translation_manager import TranslationManager


logger = logging.getLogger(__name__)


if __name__ == "__main__":
    log_file_handler = logging.FileHandler(filename="logs/video-tagger.log")
    log_stdout_handler = logging.StreamHandler(stream=sys.stdout)
    logging.basicConfig(level=logging.INFO, handlers=[log_file_handler, log_stdout_handler],
                        format="%(asctime)s %(levelname)s : %(name)s : %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
    
    app = QApplication(sys.argv)
    app.setOrganizationName("Orofil")
    app.setApplicationName("Video Tagger")

    QSettings.setDefaultFormat(QSettings.Format.IniFormat) # Save settings as .ini
    init_settings_service()

    i18n = TranslationManager(app, base_dir=os.path.join(os.path.dirname(__file__), "i18n"))
    i18n.install()

    controller = AppController(i18n=i18n)
    sys.exit(app.exec())