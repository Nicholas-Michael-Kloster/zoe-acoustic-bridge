#!/usr/bin/env python3
"""24/7 Loopback Watchdog for Zoe's 0-Token Offline Voice & Mind Stack.

Keeps all 5 local loopback services alive 24/7 ($0.00 cloud tokens):
  - 127.0.0.1:8080  Local Qwen LLM (zoe_local_llm_server.py)
  - 127.0.0.1:8765  Zoe-ELIZA x GEM Gear 2 (zoe eliza serve)
  - 127.0.0.1:8766  Zoe-Voice Kokoro Studio (zoe-voice studio)
  - 127.0.0.1:8767  Talk with Zoe Whisper Bridge (zoe_talk_bridge.py)
  - 127.0.0.1:8774  Zoe GEM Desktop / Rome (zoe_gem_desktop.py)
"""

from __future__ import annotations

import signal
import sys
import time
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

import zoe_wake_word as zww  # noqa: E402


def main() -> int:
    running = True

    def _stop(_sig: int, _frm: object) -> None:
        nonlocal running
        running = False

    signal.signal(signal.SIGINT, _stop)
    signal.signal(signal.SIGTERM, _stop)

    print("Zoe 24/7 0-Token Stack Watchdog started.", flush=True)
    while running:
        try:
            # Ensure backend services stay live 24/7 without forcing GUI window open while in standby
            for port, url, launcher in (
                (8080, "http://127.0.0.1:8080/v1/models", "llm"),
                (8765, "http://127.0.0.1:8765/api/status", "eliza"),
                (8766, "http://127.0.0.1:8766/api/status", "voice"),
                (8767, "http://127.0.0.1:8767/api/status", "bridge"),
                (8774, "http://127.0.0.1:8774/api/health", "rome"),
            ):
                if not zww._http_ok(url, timeout=1.5):
                    print(f"[24/7] Port :{port} ({launcher}) down -> waking stack...", flush=True)
                    zww.activate_zoe_computer_stack()
                    break
        except Exception as exc:
            print(f"[24/7] watchdog error: {exc}", flush=True)
        for _ in range(15):
            if not running:
                break
            time.sleep(1.0)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
