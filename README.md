# ✦ MyHub Plasma

A sleek, pure-QML **KDE Plasma 6 all-in-one dashboard widget** (`org.myhub.plasma`) powered by a lightweight, **zero-dependency Python 3** local backend (`127.0.0.1:18742`).

No QtWebEngine bloat, no `pip install`, no Docker required — just Python 3 standard library + native Plasma 6 QML.

## Screenshots

![MyHub Plasma Dashboard](screenshots/myhub-plasma.png)

![MyHub Plasma Settings](screenshots/myhub-settings.png)

## Features

* **Weather (Open-Meteo):** Live current conditions + 5-day forecast with instant city search right inside Settings (no API key needed).
* **Moon Phase:** Real-time astronomical moon phase calculation, custom QML Canvas moon graphic, illumination %, and countdown to the next full/new moon.
* **Daily Fortune Cookie:** Deterministic daily fortune + lucky numbers (with a *Crack another* reroll button).
* **Google Calendar (Optional):** Full **Month view** with colored event dots + **Day view** + quick-add event right from the popup.
* **Google Tasks (Optional):** View all task lists, add new tasks, check items off, and delete directly in Plasma.
* **Shuffled Multi-Source News:** Fetches your RSS feeds in parallel and interleaves articles so no single feed dominates, with source filter pills and inline feed manager in Settings.
* **Compact Panel Indicator:** Shows live weather icon, temperature, and current moon phase emoji right on your KDE panel.

---

## Quick Install

```bash
git clone https://github.com/jpeterson42410/MyHub-Plasma.git
cd MyHub-Plasma
chmod +x install.sh
./install.sh
```

Then right-click your KDE panel or desktop → **Add Widgets** → search **MyHub Plasma**.

Open **⚙ Settings** inside the widget to:
* Search & set your **Weather city**
* Add or remove **RSS news feeds**
* Optionally connect **Google Calendar & Tasks**

## Uninstall

```bash
./uninstall.sh
```

## Configuration & Privacy

All runtime settings and optional Google OAuth tokens are stored locally outside the repo in `~/.config/myhub-plasma/` (`chmod 700`):
* `settings.json` — your weather location & custom RSS feed list
* `credentials.json` — optional Google Cloud Desktop OAuth client JSON (`chmod 600`)
* `token.json` — auto-managed OAuth access/refresh tokens (`chmod 600`)

## License

MIT — see [LICENSE](LICENSE).
