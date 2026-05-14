import hashlib


class TranslatorEngine:
    def __init__(self, target: str = 'ko'):
        self.target = target
        self._cache: dict = {}

    def translate(self, text: str) -> str:
        text = text.strip()
        if not text:
            return text
        key = hashlib.md5(text.encode('utf-8')).hexdigest()
        if key in self._cache:
            return self._cache[key]
        if self._is_target_language(text):
            return text
        try:
            from deep_translator import GoogleTranslator
            result = GoogleTranslator(source='auto', target=self.target).translate(text)
            translated = result or text
            self._cache[key] = translated
            # Evict oldest entries if cache grows too large
            if len(self._cache) > 1000:
                oldest = next(iter(self._cache))
                del self._cache[oldest]
            return translated
        except Exception as e:
            print(f"[Translator] 번역 오류: {e}")
            return text

    def _is_target_language(self, text: str) -> bool:
        if self.target == 'ko':
            korean = sum(1 for c in text if '가' <= c <= '힣')
            return korean / max(len(text), 1) > 0.4
        return False
