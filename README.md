# ✦ MyHub for Windows (Fork of MyHub-Plasma)

A sleek, all-in-one **Windows 10/11 System Tray dashboard** (Weather, Moon Phase, Daily Fortune Cookie, Google Calendar Month/Day, Google Tasks, and Shuffled Multi-Source News) powered by a lightweight local Python 3 backend (`127.0.0.1:18742`) and Windows' built-in **Edge WebView2**.

* **Tiny footprint (~15–20 MB `.exe`)** — uses native Edge WebView2 (no 150 MB Electron/Chromium bundle).
* **System Tray Popup** — sits quietly in the Windows notification area with live weather/moon hover tooltip; closing the window hides back to tray.
* **Optional Auto-Start** — toggle "Launch at Windows startup" right in **⚙ Settings**.
* **Cross-Platform Web UI** — also runs directly in any browser on Windows, Linux, or macOS via `python backend/server.py` → `http://127.0.0.1:18742`.

---

## Quick Start on Windows

### Option 1: Download Pre-Built `MyHub-Windows.exe` (GitHub Actions)
Every push to the `windows` branch automatically builds **`MyHub-Windows.exe`** on `windows-latest`. Grab it under the **Actions → Build MyHub Windows EXE → Artifacts** tab.

### Option 2: Build Locally on Windows (PowerShell)
```powershell
git clone -b windows https://github.com/jpeterson42410/MyHub-Plasma.git MyHub-Windows
cd MyHub-Windows
powershell -ExecutionPolicy Bypass -File windows\build-windows.ps1
# Output: dist\MyHub-Windows.exe
```

### Option 3: Run Directly from Python (Windows / Linux / macOS)
```bash
# Desktop Tray + WebView2 window (Windows):
pip install -r windows/requirements-windows.txt
python windows/myhub_tray.py

# Or zero-dependency browser mode (any OS):
python backend/server.py
# Open http://127.0.0.1:18742
```

---

## Configuration & Privacy
* **Windows:** `%APPDATA%\MyHub\` (`settings.json`, optional `credentials.json` & `token.json`)
* **Linux / macOS:** `~/.config/myhub-plasma/`

## License
MIT — see [LICENSE](LICENSE).
