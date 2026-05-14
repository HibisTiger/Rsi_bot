#!/usr/bin/env python3
"""
투명 번역 오버레이 — 화면의 텍스트를 자동으로 한국어로 번역합니다.

실행 방법:
    pip install -r requirements_translator.txt
    python run_translator.py

macOS 권한 (첫 실행 전 허용 필요):
    시스템 설정 → 개인 정보 보호 → 화면 녹화   (mss 캡처)
    시스템 설정 → 개인 정보 보호 → 손쉬운 사용 (pynput 단축키, 선택)

메뉴바 아이콘:
    T (파란색) — 번역 실행 중 (클릭투과 ON)
    T (노란색) — OCR 처리 중
    T (회색)   — 일시정지

단축키:
    Ctrl+Shift+T — 번역 켜기/끄기 토글
    Ctrl+Shift+L — 클릭투과 잠금 / 이동 모드 토글
"""

import sys
import argparse


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="투명 번역 오버레이 (macOS)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--target", default="ko", metavar="LANG",
        help="번역 대상 언어 코드 (기본: ko)",
    )
    parser.add_argument(
        "--interval", type=float, default=3.0, metavar="SECONDS",
        help="OCR 스캔 간격 (초, 기본: 3.0)",
    )
    parser.add_argument(
        "--langs", nargs="+", default=["en", "ja", "ch_sim"], metavar="LANG",
        help="인식할 언어 목록 (기본: en ja ch_sim)",
    )
    parser.add_argument(
        "--monitor", type=int, default=1, metavar="N",
        help="모니터 번호 (기본: 1 = 주 모니터)",
    )
    return parser.parse_args()


def _setup_hotkeys(worker, overlay, tray):
    """pynput 전역 단축키 등록 (접근성 권한 필요)."""
    try:
        from pynput import keyboard

        def on_toggle_translation():
            tray._on_toggle_translation()

        def on_toggle_lock():
            tray._on_toggle_lock()

        hotkeys = keyboard.GlobalHotKeys({
            '<ctrl>+<shift>+t': on_toggle_translation,
            '<ctrl>+<shift>+l': on_toggle_lock,
        })
        hotkeys.start()
        print("[단축키] Ctrl+Shift+T: 번역 토글 / Ctrl+Shift+L: 잠금 토글")
        return hotkeys
    except Exception as e:
        print(f"[단축키] 전역 단축키 등록 실패 (접근성 권한 확인): {e}")
        return None


def main():
    args = parse_args()

    from PyQt5.QtWidgets import QApplication
    from PyQt5.QtCore import Qt

    app = QApplication(sys.argv)
    app.setAttribute(Qt.AA_EnableHighDpiScaling)
    app.setQuitOnLastWindowClosed(False)  # 트레이 아이콘만 있어도 유지

    from translator.ocr_engine import OCREngine
    from translator.translator_engine import TranslatorEngine
    from translator.worker_thread import WorkerThread
    from translator.overlay import TranslationOverlay
    from translator.tray_icon import TrayIcon

    print(f"[시작] 번역 대상: {args.target} / 스캔 간격: {args.interval}초")
    print(f"[시작] 인식 언어: {args.langs}")

    ocr = OCREngine(langs=args.langs)
    translator = TranslatorEngine(target=args.target)

    overlay = TranslationOverlay()
    tray = TrayIcon()

    worker = WorkerThread(
        ocr=ocr,
        translator=translator,
        interval_ms=int(args.interval * 1000),
    )

    # ── 시그널 연결 ─────────────────────────────────────────────────────────

    worker.results_ready.connect(overlay.update_translations)
    worker.status_changed.connect(tray.update_processing)

    def on_toggle_translation(running: bool):
        worker.set_active(running)

    def on_toggle_lock(locked: bool):
        overlay.set_locked(locked)

    tray.toggle_translation_requested.connect(on_toggle_translation)
    tray.toggle_lock_requested.connect(on_toggle_lock)

    # ── 단축키 등록 ─────────────────────────────────────────────────────────
    hotkeys = _setup_hotkeys(worker, overlay, tray)

    # ── 종료 시 정리 ────────────────────────────────────────────────────────
    def on_quit():
        worker.stop()
        worker.wait(2000)
        if hotkeys:
            try:
                hotkeys.stop()
            except Exception:
                pass

    app.aboutToQuit.connect(on_quit)

    # ── 실행 ────────────────────────────────────────────────────────────────
    worker.start()
    print("[준비] 메뉴바 아이콘을 클릭하여 제어하세요.")
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
