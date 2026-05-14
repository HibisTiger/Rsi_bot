import numpy as np


class OCREngine:
    def __init__(self, langs: list = None):
        self._langs = langs or ['en', 'ja', 'ch_sim']
        # 'ko' must pair with 'en' in easyocr
        if 'ko' not in self._langs:
            self._langs = ['ko'] + self._langs
        if 'en' not in self._langs:
            self._langs = self._langs + ['en']
        self._reader = None

    def _ensure_loaded(self):
        if self._reader is None:
            import easyocr
            print(f"[OCR] 모델 로딩 중... (첫 실행 시 최대 수 분 소요, 약 500MB 다운로드)")
            self._reader = easyocr.Reader(self._langs, gpu=False)
            print("[OCR] 모델 로딩 완료")

    def extract_text(self, image) -> list:
        """Returns list of (x, y, w, h, text, confidence)."""
        self._ensure_loaded()
        arr = np.array(image)
        results = self._reader.readtext(arr)
        out = []
        for (bbox, text, conf) in results:
            pts = np.array(bbox, dtype=int)
            x = int(pts[:, 0].min())
            y = int(pts[:, 1].min())
            w = int(pts[:, 0].max() - x)
            h = int(pts[:, 1].max() - y)
            out.append((x, y, w, h, text, conf))
        return out
