#!/usr/bin/env python3
"""MyHub for macOS — Native WKWebView desktop dashboard (.app / .dmg)."""

from __future__ import annotations

from pathlib import Path
import socket
import sys
import time

# Ensure backend modules are importable both from source and PyInstaller .app bundle
if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
    BACKEND_DIR = Path(sys._MEIPASS) / "backend"  # type: ignore[attr-defined]
else:
    BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import server as myhub_server  # noqa: E402

APP_URL = f"http://{myhub_server.HOST}:{myhub_server.PORT}/"
WINDOW_W = 1040
WINDOW_H = 720


def _is_port_open(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.35)
        return s.connect_ex((host, port)) == 0


def main() -> None:
    import webview

    http_server = None
    if not _is_port_open(myhub_server.HOST, myhub_server.PORT):
        http_server = myhub_server.start_server_in_thread(myhub_server.HOST, myhub_server.PORT)
        for _ in range(30):
            if _is_port_open(myhub_server.HOST, myhub_server.PORT):
                break
            time.sleep(0.05)

    webview.create_window(
        title="MyHub",
        url=APP_URL,
        width=WINDOW_W,
        height=WINDOW_H,
        min_size=(820, 540),
        background_color="#111420",
        resizable=True,
    )

    try:
        # Runs native Apple WKWebView on the main Cocoa thread
        webview.start(debug=False)
    finally:
        if http_server is not None:
            try:
                http_server.shutdown()
            except Exception:
                pass


if __name__ == "__main__":
    main()
