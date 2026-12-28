#!/usr/bin/env python3
"""MyHub for Windows — System Tray + Edge WebView2 desktop popup."""

from __future__ import annotations

import os
from pathlib import Path
import socket
import sys
import threading
import time
import webbrowser

# Ensure backend modules are importable both from source and PyInstaller frozen bundle
if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
    BACKEND_DIR = Path(sys._MEIPASS) / "backend"  # type: ignore[attr-defined]
else:
    BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import server as myhub_server  # noqa: E402

APP_URL = f"http://{myhub_server.HOST}:{myhub_server.PORT}/"
WINDOW_W = 1020
WINDOW_H = 700


def _is_port_open(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.35)
        return s.connect_ex((host, port)) == 0


def _create_tray_icon_image():
    from PIL import Image, ImageDraw

    size = 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    # Dark navy rounded badge with cyan border & sparkle star
    draw.rounded_rectangle((4, 4, 60, 60), radius=16, fill=(17, 20, 32, 255), outline=(0, 212, 255, 255), width=4)
    cx, cy = 32, 32
    r, ri = 16, 5
    star = [
        (cx, cy - r), (cx + ri, cy - ri),
        (cx + r, cy), (cx + ri, cy + ri),
        (cx, cy + r), (cx - ri, cy + ri),
        (cx - r, cy), (cx - ri, cy - ri),
    ]
    draw.polygon(star, fill=(0, 245, 160, 255))
    return img


def _position_near_taskbar(win_w: int, win_h: int) -> tuple[int | None, int | None]:
    if sys.platform != "win32":
        return None, None
    try:
        import ctypes
        from ctypes import wintypes

        rect = wintypes.RECT()
        SPI_GETWORKAREA = 0x0030
        if ctypes.windll.user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(rect), 0):
            x = max(rect.left + 12, rect.right - win_w - 14)
            y = max(rect.top + 12, rect.bottom - win_h - 14)
            return int(x), int(y)
    except Exception:
        pass
    return None, None


def main() -> None:
    import pystray
    import webview

    # Start embedded local HTTP backend (or reuse existing instance)
    http_server = None
    if not _is_port_open(myhub_server.HOST, myhub_server.PORT):
        http_server = myhub_server.start_server_in_thread(myhub_server.HOST, myhub_server.PORT)
        for _ in range(30):
            if _is_port_open(myhub_server.HOST, myhub_server.PORT):
                break
            time.sleep(0.05)

    state = {"visible": True, "quitting": False}
    pos_x, pos_y = _position_near_taskbar(WINDOW_W, WINDOW_H)

    window = webview.create_window(
        title="MyHub",
        url=APP_URL,
        width=WINDOW_W,
        height=WINDOW_H,
        min_size=(820, 540),
        x=pos_x,
        y=pos_y,
        background_color="#111420",
        resizable=True,
    )

    def on_closing():
        # Minimize to System Tray instead of quitting on window close
        if state["quitting"]:
            return True
        state["visible"] = False
        window.hide()
        return False

    window.events.closing += on_closing

    def toggle_window(_icon=None, _item=None):
        if state["visible"]:
            state["visible"] = False
            window.hide()
        else:
            state["visible"] = True
            window.show()
            try:
                window.restore()
            except Exception:
                pass

    def open_in_browser(_icon=None, _item=None):
        webbrowser.open(APP_URL)

    def quit_app(icon, _item=None):
        state["quitting"] = True
        try:
            icon.stop()
        except Exception:
            pass
        try:
            window.destroy()
        except Exception:
            pass
        if http_server is not None:
            try:
                http_server.shutdown()
            except Exception:
                pass
        os._exit(0)

    menu = pystray.Menu(
        pystray.MenuItem("Show / Hide MyHub", toggle_window, default=True),
        pystray.MenuItem("Open in Web Browser", open_in_browser),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Quit MyHub", quit_app),
    )

    tray_icon = pystray.Icon(
        "MyHub",
        _create_tray_icon_image(),
        "MyHub — Click to toggle dashboard",
        menu,
    )

    def tooltip_updater():
        while not state["quitting"]:
            try:
                w = myhub_server.fetch_weather(force=False)
                m = myhub_server.get_moon_phase()
                tray_icon.title = f"MyHub — {w['temp']}°F {w['condition']} • {m['name']}"
            except Exception:
                pass
            for _ in range(900):
                if state["quitting"]:
                    return
                time.sleep(1)

    def start_tray():
        threading.Thread(target=tooltip_updater, daemon=True).start()
        tray_icon.run()

    threading.Thread(target=start_tray, daemon=True).start()

    gui_backend = "edgechromium" if sys.platform == "win32" else None
    webview.start(gui=gui_backend, debug=False)


if __name__ == "__main__":
    main()
