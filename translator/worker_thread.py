from dataclasses import dataclass

from PyQt5.QtCore import QThread, pyqtSignal

from .screen_capture import capture_screen
from .ocr_engine import OCREngine
from .translator_engine import TranslatorEngine


@dataclass
class TranslationItem:
    x: int
    y: int
    w: int
    h: int
    text: str


class WorkerThread(QThread):
    results_ready = pyqtSignal(list)   # list[TranslationItem]
    status_changed = pyqtSignal(bool)  # True=처리 중, False=대기

    def __init__(
        self,
        ocr: OCREngine,
        translator: TranslatorEngine,
        interval_ms: int = 3000,
        parent=None,
    ):
        super().__init__(parent)
        self._ocr = ocr
        self._translator = translator
        self._interval_ms = interval_ms
        self._active = True
        self._thread_running = True

    def set_active(self, active: bool):
        self._active = active
        if not active:
            self.results_ready.emit([])

    def stop(self):
        self._thread_running = False
        self._active = False

    def run(self):
        while self._thread_running:
            if self._active:
                self.status_changed.emit(True)
                try:
                    img = capture_screen()
                    regions = self._ocr.extract_text(img)
                    items = []
                    for (x, y, w, h, text, conf) in regions:
                        if conf < 0.4 or not text.strip():
                            continue
                        translated = self._translator.translate(text)
                        if translated and translated != text:
                            items.append(
                                TranslationItem(x, y, w, max(h, 28), translated)
                            )
                    self.results_ready.emit(items)
                except Exception as e:
                    print(f"[Worker] 오류: {e}")
                finally:
                    self.status_changed.emit(False)
            self.msleep(self._interval_ms)
