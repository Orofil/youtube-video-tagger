from PySide6.QtCore import QTimer, QEasingCurve, QPoint, QPropertyAnimation, Qt, QPointF, QSize
from PySide6.QtGui import QCursor, QColor, QPixmap, QPainter, QPen
from PySide6.QtWidgets import QWidget, QVBoxLayout, QToolButton, QStackedWidget

from windows.welcome_video_tagger import WelcomeVideoTagger


class AnimatedStackedWidget(QStackedWidget):
    """
    Slide animation when switching between child elements.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self._animating = False
        self._duration_ms = 280
        self._easing = QEasingCurve.OutCubic

    def slide_left(self):
        """ Reveals the item to the right. """
        if self.count() <= 1:
            return
        next_index = (self.currentIndex() + 1) % self.count()
        self._slide_to(next_index, direction="left")

    def slide_right(self):
        """ Reveals the item to the left. """
        if self.count() <= 1:
            return
        prev_index = (self.currentIndex() - 1) % self.count()
        self._slide_to(prev_index, direction="right")

    def slide_to(self, index: int):
        if index == self.currentIndex() or index < 0 or index >= self.count():
            return
        direction = "left" if index > self.currentIndex() else "right"
        self._slide_to(index, direction=direction)

    def _slide_to(self, target_index: int, direction: str = "left"):
        if self._animating or target_index == self.currentIndex():
            return

        self._animating = True
        curr = self.currentWidget()
        nxt = self.widget(target_index)

        # Ensure both widgets have same geometry within the stack
        rect = self.rect()
        curr.setGeometry(rect)
        nxt.setGeometry(rect)

        # Place next widget just outside the viewport
        offset = QPoint(rect.width(), 0) if direction == "left" else QPoint(-rect.width(), 0)
        nxt.move(nxt.pos() + offset)
        nxt.show()
        nxt.raise_()

        # Animations
        anim_curr = QPropertyAnimation(curr, b"pos", self)
        anim_curr.setDuration(self._duration_ms)
        anim_curr.setEasingCurve(self._easing)
        anim_curr.setStartValue(curr.pos())
        anim_curr.setEndValue(curr.pos() - offset)

        anim_next = QPropertyAnimation(nxt, b"pos", self)
        anim_next.setDuration(self._duration_ms)
        anim_next.setEasingCurve(self._easing)
        anim_next.setStartValue(nxt.pos())
        anim_next.setEndValue(nxt.pos() - offset)

        def _finish():
            self.setCurrentIndex(target_index)
            # Reset positions to the origin inside the stack
            curr.move(0, 0)
            nxt.move(0, 0)
            self._animating = False

        # Start both animations and hook finished
        anim_next.finished.connect(_finish)
        anim_curr.start()
        anim_next.start()


class CarouselWidget(QWidget):
    """
    Wraps AnimatedStackedWidget with big left/right arrow buttons.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.stack = AnimatedStackedWidget()
        self.stack.setMouseTracking(True)
        self.stack.installEventFilter(self)
        layout.addWidget(self.stack)

        def make_chevron_pixmap(size: QSize, direction: str, color=QColor("black"),
                                pen_width: int = 8, inset_h: int = 12, inset_v: int = 24) -> QPixmap:
            """
            direction: 'left' or 'right'
            """
            w, h = size.width(), size.height()
            pm = QPixmap(w, h)
            pm.fill(Qt.transparent)

            p = QPainter(pm)
            p.setRenderHint(QPainter.Antialiasing, True)
            pen = QPen(color, pen_width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            p.setPen(pen)

            # Corners
            x0, x1 = inset_h, w - inset_h
            y0, y1 = inset_v, h - inset_v
            yc = h / 2.0

            # Draw the chevron
            if direction == "right":
                p.drawLine(QPointF(x1, yc), QPointF(x0, y0))
                p.drawLine(QPointF(x1, yc), QPointF(x0, y1))
            elif direction == "left":
                p.drawLine(QPointF(x0, yc), QPointF(x1, y0))
                p.drawLine(QPointF(x0, yc), QPointF(x1, y1))
            else:
                raise ValueError("direction must be 'left' or 'right'")

            p.end()
            return pm

        # Navigation arrows
        self.prev_btn = QToolButton(self)
        self.next_btn = QToolButton(self)
        self.button_margin = 5
        for btn, direction in [(self.prev_btn, "left"), (self.next_btn, "right")]:
            btn.setFixedSize(60, 160)
            btn.raise_()
            btn.setVisible(False)
            chevron = make_chevron_pixmap(btn, direction, QColor("#333"))
            btn.setIcon(chevron)
            btn.setIconSize(QSize(60, 160))
            btn.setStyleSheet("""
                QToolButton {
                    border-radius: 8px;
                }
                QToolButton:hover {
                    background: rgba(45, 45, 45, 100);
                }
            """)

        self.prev_btn.clicked.connect(self.stack.slide_right)
        self.next_btn.clicked.connect(self.stack.slide_left)

        # Update button visibility based on mouse position
        self.proximity_timer = QTimer(self)
        self.proximity_timer.setInterval(50)
        self.proximity_timer.timeout.connect(self._update_button_visibility)
        self.proximity_timer.start()

        # Cache mouse position
        self._last_mouse_pos = QPoint(-1000, -1000)

    def add_page(self, widget: QWidget):
        self.stack.addWidget(widget)
        if self.stack.count() == 1:
            self.stack.setCurrentWidget(widget)

    def current_page(self) -> QWidget:
        return self.stack.currentWidget()

    def slide_to(self, index: int):
        self.stack.slide_to(index)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        w = self.width()

        self.prev_btn.move(self.button_margin, self.button_margin)
        self.next_btn.move(w - self.next_btn.width() - self.button_margin, self.button_margin)

    # Track mouse for button visibility
    def _update_button_visibility(self, force=False):
        global_pos = QCursor.pos()
        self._last_mouse_pos = self.mapFromGlobal(global_pos)

        # Show button if close enough to it
        proximity = 50
        prev_rect = self.prev_btn.geometry().adjusted(-proximity, -proximity,
                                                      proximity, proximity)
        next_rect = self.next_btn.geometry().adjusted(-proximity, -proximity,
                                                      proximity, proximity)

        show_prev = prev_rect.contains(self._last_mouse_pos)
        show_next = next_rect.contains(self._last_mouse_pos)

        if force or self.prev_btn.isVisible() != show_prev:
            self.prev_btn.setVisible(show_prev)
        if force or self.next_btn.isVisible() != show_next:
            self.next_btn.setVisible(show_next)


class WelcomeWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(self.tr("Welcome"))
        self.resize(640, 480)

        root = QVBoxLayout(self)

        self.carousel = CarouselWidget()
        root.addWidget(self.carousel)

        # Video tagger
        self.welcome_video_tagger = WelcomeVideoTagger()
        self.carousel.add_page(self.welcome_video_tagger)

    def refresh_language(self):
        self.setWindowTitle(self.tr("Welcome"))
        self.welcome_media_viewer.refresh_language()
        self.welcome_tree_animation.refresh_language()