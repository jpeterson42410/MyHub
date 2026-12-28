from datetime import datetime
import importlib
import json
from pathlib import Path
import sys
from urllib.request import urlopen


def _load_server(tmp_path, monkeypatch):
    monkeypatch.setenv("MYHUB_CONFIG_DIR", str(tmp_path / "cfg"))
    backend_dir = str(Path(__file__).resolve().parent.parent)
    if backend_dir not in sys.path:
        sys.path.insert(0, backend_dir)
    if "server" in sys.modules:
        return importlib.reload(sys.modules["server"])
    import server
    return server


def test_windows_safe_time_format(tmp_path, monkeypatch):
    srv = _load_server(tmp_path, monkeypatch)
    assert srv._fmt_12h(datetime(2026, 12, 28, 9, 5)) == "9:05 AM"
    assert srv._fmt_12h(datetime(2026, 12, 28, 13, 45)) == "1:45 PM"
    # Ensure no Linux-only strftime("%-I...") calls remain in server.py
    src = Path(srv.__file__).read_text(encoding="utf-8")
    assert 'strftime("%-I' not in src


def test_http_server_serves_web_ui_and_core_apis(tmp_path, monkeypatch):
    srv = _load_server(tmp_path, monkeypatch)
    httpd = srv.start_server_in_thread("127.0.0.1", 0)
    port = httpd.server_address[1]
    base = f"http://127.0.0.1:{port}"
    try:
        with urlopen(f"{base}/") as r:
            assert r.status == 200
            html = r.read().decode("utf-8")
            assert "MyHub" in html
            assert "/static/app.js" in html

        with urlopen(f"{base}/static/app.js") as r:
            assert r.status == 200
            js = r.read().decode("utf-8")
            assert "drawMoonCanvas" in js

        with urlopen(f"{base}/api/health") as r:
            data = json.loads(r.read().decode("utf-8"))
            assert data["ok"] is True
            assert data["version"] == "1.1.0-desktop"

        with urlopen(f"{base}/api/moon") as r:
            moon = json.loads(r.read().decode("utf-8"))
            assert "illumination" in moon and "name" in moon

        with urlopen(f"{base}/api/fortune") as r:
            fort = json.loads(r.read().decode("utf-8"))
            assert len(fort["luckyNumbers"]) == 6

        with urlopen(f"{base}/api/system/startup") as r:
            st = json.loads(r.read().decode("utf-8"))
            assert "supported" in st and "enabled" in st
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_no_noncommercial_open_meteo_urls():
    srv_path = Path(__file__).resolve().parent.parent / "server.py"
    src = srv_path.read_text(encoding="utf-8")
    assert "open-meteo.com" not in src
    assert "api.weather.gov" in src
    assert "api.met.no" in src
    assert "nominatim.openstreetmap.org" in src


def test_desktop_scripts_compile():
    import py_compile
    root = Path(__file__).resolve().parent.parent.parent
    for rel in ("windows/myhub_tray.py", "macos/myhub_mac.py", "macos/make_icns.py"):
        py_compile.compile(str(root / rel), doraise=True)
