# ✦ MyHub

A sleek, all-in-one dark-mode desktop dashboard for **KDE Plasma 6**, **any Linux Desktop (GNOME / XFCE / Cinnamon / COSMIC / Hyprland)**, **Windows 10/11**, and **macOS** — powered by a single lightweight, zero-dependency Python 3 local backend (`127.0.0.1:18742`).

No Electron bloat, no Docker required, no API keys needed for weather or news.

## Screenshots

![MyHub Dashboard](screenshots/myhub-plasma.png)

![MyHub Settings](screenshots/myhub-settings.png)

## Features

* **Weather (Commercial-Safe, Zero API Keys):** Live current conditions, feels-like, humidity, wind, barometric pressure + trend, and 5-day forecast powered by **NOAA / National Weather Service** (US), **MET Norway** (global), and **OpenStreetMap Nominatim** (city or ZIP lookup right in Settings).
* **Moon Phase:** Real-time astronomical moon phase calculation, custom Canvas moon graphic, illumination %, and countdown to the next full/new moon.
* **Daily Fortune Cookie:** Deterministic daily fortune + lucky numbers (with a *Crack another* reroll button).
* **Google Calendar (Optional):** Full **Month view** with colored event dots + **Day view** + quick-add event right from the dashboard.
* **Google Tasks (Optional):** View all task lists, add new tasks, check items off, and delete directly in MyHub.
* **Shuffled Multi-Source News:** Fetches your RSS/Atom feeds in parallel and interleaves articles so no single source dominates, with color-coded filter pills and an inline feed manager in Settings.

---

## Repository Structure

```text
MyHub/
├── backend/    # Shared Python 3 local backend + matching dark-mode Web UI
├── plasmoid/   # Native KDE Plasma 6 pure-QML panel widget (.plasmoid)
├── linux/      # Universal Linux launcher (GNOME, XFCE, Cinnamon, COSMIC, Hyprland, Sway)
├── windows/    # Windows 10/11 System Tray + Edge WebView2 (.exe)
└── macos/      # macOS native Apple WKWebView app (.app / .dmg)
```

---

## Install by Platform

### 1. Fedora Linux (COPR — Recommended)
Installs the KDE Plasma 6 widget, universal Linux app launcher (`myhub-desktop`), and local `myhub-plasma.service` backend:
```bash
sudo dnf copr enable valhallatechrecovery/vtr-plasma-tools
sudo dnf install myhub-plasma
systemctl --user enable --now myhub-plasma.service
```
Then right-click your KDE panel or desktop → **Add Widgets** → search **MyHub Plasma** (or launch **MyHub** from your app menu on GNOME/XFCE/etc.).

### 2. KDE Plasma 6 (From Source — Pure QML)
Shows live weather icon, temperature, and moon phase right on your KDE panel:
```bash
git clone https://github.com/jpeterson42410/MyHub.git MyHub
cd MyHub
chmod +x install.sh
./install.sh
```
Then right-click your KDE panel or desktop → **Add Widgets** → search **MyHub Plasma**.  
*(Uninstall anytime with `./uninstall.sh`.)*

### 3. Any Other Linux Desktop (GNOME, XFCE, Cinnamon, COSMIC, Hyprland, Sway)
Installs the local systemd user backend + a **MyHub** App Menu/dock launcher that opens the dark-mode dashboard in a clean standalone window:
```bash
git clone https://github.com/jpeterson42410/MyHub.git MyHub
cd MyHub
chmod +x linux/install-linux.sh
./linux/install-linux.sh
```
*(Uninstall anytime with `./linux/uninstall-linux.sh`.)*

### 4. Windows 10 / 11 (`.exe` System Tray + Edge WebView2)
* **Pre-built download:** Grab **`MyHub-Windows.exe`** from [GitHub Releases](https://github.com/jpeterson42410/MyHub/releases/latest).
* **Build locally (PowerShell):**
  ```powershell
  git clone https://github.com/jpeterson42410/MyHub.git MyHub
  cd MyHub
  powershell -ExecutionPolicy Bypass -File windows\build-windows.ps1
  # Output: dist\MyHub-Windows.exe
  ```

### 5. macOS (`.dmg` Native Apple WKWebView)
* **Pre-built download:** Grab **`MyHub-macOS.dmg`** from [GitHub Releases](https://github.com/jpeterson42410/MyHub/releases/latest). *(For unsigned builds, Right-Click → Open on first launch after dragging into Applications.)*
* **Build locally (Terminal):**
  ```bash
  git clone https://github.com/jpeterson42410/MyHub.git MyHub
  cd MyHub
  chmod +x macos/build-macos.sh
  ./macos/build-macos.sh
  # Output: dist/MyHub-macOS.dmg
  ```

### 6. Zero-Dependency Browser Mode (Any OS)
```bash
python3 backend/server.py
# Open http://127.0.0.1:18742
```

---

## Configuration & Privacy

All settings and optional Google OAuth tokens are stored locally outside the repository:
* **Linux:** `~/.config/myhub-plasma/`
* **Windows:** `%APPDATA%\MyHub\`
* **macOS:** `~/Library/Application Support/MyHub/`

## License

MIT — see [LICENSE](LICENSE).
