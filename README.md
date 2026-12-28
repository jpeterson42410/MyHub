# ✦ MyHub Desktop — Windows (.exe) & macOS (.dmg)

A sleek, all-in-one desktop dashboard (Weather, Moon Phase, Daily Fortune Cookie, Google Calendar Month/Day, Google Tasks, and Shuffled Multi-Source News) powered by a lightweight local Python 3 backend (`127.0.0.1:18742`) and native OS WebViews (**Edge WebView2** on Windows, **Apple WKWebView** on macOS).

* **Windows (`MyHub-Windows.exe`):** System Tray popup positioned above the taskbar, live weather hover tooltip, optional Windows login auto-start.
* **macOS (`MyHub-macOS.dmg`):** Native drag-to-Applications `MyHub.app` bundle using Apple WKWebView, custom `.icns` icon, optional macOS LaunchAgent login auto-start.
* **Cross-Platform Browser Mode:** Also runs directly in any browser on Windows, macOS, or Linux via `python backend/server.py` → `http://127.0.0.1:18742`.

---

## Pre-Built Downloads (GitHub Actions)
Every push to the `windows` branch automatically compiles both installers in **Actions → Artifacts**:
* **Windows:** `MyHub-Windows-exe` → `MyHub-Windows.exe`
* **macOS (Apple Silicon):** `MyHub-macOS-dmg` → `MyHub-macOS.dmg` *(Note: unsigned builds on macOS require Right-Click → Open on first launch until notarized with an Apple Developer ID).*

## Build Locally

### Windows (PowerShell)
```powershell
git clone -b windows https://github.com/jpeterson42410/MyHub-Plasma.git MyHub-Desktop
cd MyHub-Desktop
powershell -ExecutionPolicy Bypass -File windows\build-windows.ps1
# Output: dist\MyHub-Windows.exe
```

### macOS (Terminal)
```bash
git clone -b windows https://github.com/jpeterson42410/MyHub-Plasma.git MyHub-Desktop
cd MyHub-Desktop
chmod +x macos/build-macos.sh
./macos/build-macos.sh
# Output: dist/MyHub-macOS.dmg
```

---

## Configuration & Privacy
* **Windows:** `%APPDATA%\MyHub\`
* **macOS:** `~/Library/Application Support/MyHub/`
* **Linux:** `~/.config/myhub-plasma/`

## License
MIT — see [LICENSE](LICENSE).
