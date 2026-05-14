from PyQt5.QtWidgets import QSystemTrayIcon, QMenu, QApplication
from PyQt5.QtGui import QIcon, QPixmap, QPainter, QColor, QFont
from PyQt5.QtCore import Qt, pyqtSignal


class TrayIcon(QSystemTrayIcon):
    toggle_translation_requested = pyqtSignal(bool)  # True=시작, False=정지
    toggle_lock_requested = pyqtSignal(bool)          # True=잠금, False=이동

    def __init__(self, parent=None):
        super().__init__(parent)
        self._translating = True
        self._locked = True
        self._processing = False

        self.setIcon(self._make_icon('blue'))
        self.setToolTip("투명 번역기")
        self._setup_menu()
        self.show()

    def _make_icon(self, color: str) -> QIcon:
        SIZE = 22
        pixmap = QPixmap(SIZE, SIZE)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        color_map = {
            'blue':   '#4A9EFF',
            'gray':   '#888888',
            'yellow': '#FFD700',
        }
        painter.setPen(QColor(color_map.get(color, '#4A9EFF')))
        painter.setFont(QFont('Arial', 14, QFont.Bold))
        painter.drawText(0, 0, SIZE, SIZE, Qt.AlignCenter, 'T')
        painter.end()
        return QIcon(pixmap)

    def _setup_menu(self):
        menu = QMenu()

        self._status_action = menu.addAction("● 번역 중 (클릭투과: ON)")
        self._status_action.setEnabled(False)
        menu.addSeparator()

        self._toggle_action = menu.addAction("번역 일시정지")
        self._toggle_action.triggered.connect(self._on_toggle_translation)

        self._lock_action = menu.addAction("오버레이 이동 허용")
        self._lock_action.triggered.connect(self._on_toggle_lock)

        menu.addSeparator()
        menu.addAction("종료").triggered.connect(QApplication.quit)

        self.setContextMenu(menu)

    def _on_toggle_translation(self):
        self._translating = not self._translating
        self.toggle_translation_requested.emit(self._translating)
        self._refresh_ui()

    def _on_toggle_lock(self):
        self._locked = not self._locked
        self.toggle_lock_requested.emit(self._locked)
        self._refresh_ui()

    def update_processing(self, processing: bool):
        self._processing = processing
        self._refresh_ui()

    def _refresh_ui(self):
        if self._processing and self._translating:
            color = 'yellow'
        elif self._translating:
            color = 'blue'
        else:
            color = 'gray'
        self.setIcon(self._make_icon(color))

        if not self._translating:
            status_text = "● 일시정지됨"
        elif self._locked:
            status_text = "● 번역 중 (클릭투과: ON)"
        else:
            status_text = "● 번역 중 (이동 모드)"
        self._status_action.setText(status_text)

        self._toggle_action.setText(
            "번역 시작" if not self._translating else "번역 일시정지"
        )
        self._lock_action.setText(
            "클릭투과 잠금" if not self._locked else "오버레이 이동 허용"
        )
