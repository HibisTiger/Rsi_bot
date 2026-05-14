from PyQt5.QtWidgets import QWidget, QApplication
from PyQt5.QtCore import Qt, QTimer, QPoint, QRect
from PyQt5.QtGui import QPainter, QColor, QFont, QPainterPath, QFontMetrics


class TranslationOverlay(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._translations = []
        self._locked = True
        self._drag_pos: QPoint = None
        self._setup_window()

    def _setup_window(self):
        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_NoSystemBackground)
        screen = QApplication.primaryScreen().geometry()
        self.setGeometry(screen)
        self.show()
        # Apply click-through after the native window handle is created
        QTimer.singleShot(150, lambda: self._apply_click_through(True))

    def _apply_click_through(self, enabled: bool):
        """
        macOS: use NSWindow.setIgnoresMouseEvents_ via PyObjC.
        Fallback: Qt.WindowTransparentForInput flag.
        """
        applied = False
        try:
            import objc
            from ctypes import c_void_p
            win_id = int(self.winId())
            if win_id:
                ns_view = objc.objc_object(c_void_p=win_id)
                ns_window = ns_view.window()
                if ns_window:
                    ns_window.setIgnoresMouseEvents_(enabled)
                    applied = True
        except Exception as e:
            print(f"[Overlay] PyObjC 사용 불가, Qt 플래그로 전환: {e}")

        if not applied:
            flags = self.windowFlags()
            if enabled:
                flags |= Qt.WindowTransparentForInput
            else:
                flags &= ~Qt.WindowTransparentForInput
            self.setWindowFlags(flags)
            self.show()

    def set_locked(self, locked: bool):
        self._locked = locked
        self._apply_click_through(locked)
        self.update()

    def update_translations(self, items: list):
        self._translations = items
        self.update()

    # ── Painting ────────────────────────────────────────────────────────────

    def paintEvent(self, event):
        painter = QPainter(self)

        # Clear to fully transparent
        painter.setCompositionMode(QPainter.CompositionMode_Clear)
        painter.fillRect(self.rect(), Qt.transparent)
        painter.setCompositionMode(QPainter.CompositionMode_SourceOver)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.TextAntialiasing)

        for item in self._translations:
            self._draw_block(painter, item)

        if not self._locked:
            self._draw_unlock_hint(painter)

        painter.end()

    def _draw_block(self, painter: QPainter, item):
        padding = 6
        x, y, w, h = item.x, item.y, item.w, item.h

        # Semi-transparent black background
        path = QPainterPath()
        path.addRoundedRect(float(x), float(y), float(w), float(h), 5.0, 5.0)
        painter.fillPath(path, QColor(10, 10, 10, 185))

        # White Korean text, auto-sized to fit width
        font = self._fit_font(item.text, w - padding * 2)
        painter.setFont(font)
        painter.setPen(QColor(255, 255, 255, 245))
        painter.drawText(
            x + padding, y + padding,
            w - padding * 2, h - padding * 2,
            Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap,
            item.text,
        )

    def _fit_font(self, text: str, max_width: int) -> QFont:
        for size in range(14, 6, -1):
            font = QFont('Apple SD Gothic Neo', size)
            fm = QFontMetrics(font)
            if fm.horizontalAdvance(text) <= max_width:
                return font
        return QFont('Apple SD Gothic Neo', 7)

    def _draw_unlock_hint(self, painter: QPainter):
        """빨간 테두리 + 우상단 안내 텍스트로 이동 모드 표시."""
        painter.setPen(QColor(255, 60, 60, 160))
        painter.drawRect(2, 2, self.width() - 4, self.height() - 4)

        # Top-right hint bar
        bar = QRect(self.width() - 220, 10, 210, 28)
        painter.fillRect(bar, QColor(180, 30, 30, 210))
        painter.setPen(Qt.white)
        painter.setFont(QFont('Apple SD Gothic Neo', 12))
        painter.drawText(bar, Qt.AlignCenter, "이동 모드 — 메뉴바에서 잠금")

    # ── Drag support (unlock mode) ────────────────────────────────────────

    def mousePressEvent(self, event):
        if not self._locked and event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if not self._locked and self._drag_pos is not None:
            if event.buttons() == Qt.LeftButton:
                self.move(event.globalPos() - self._drag_pos)
                event.accept()

    def mouseReleaseEvent(self, event):
        self._drag_pos = None
