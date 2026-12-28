#!/usr/bin/env python3
"""MyHub Plasma local backend service (Weather, Moon, Fortune, Shuffled News, Google Calendar & Tasks)."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
import html
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
from pathlib import Path
import random
import re
import secrets
import sys
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urlparse
from urllib.request import Request, urlopen
import webbrowser
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo

from fortunes import get_fortune
from moon import get_moon_phase

HOST = "127.0.0.1"
PORT = int(os.environ.get("MYHUB_PORT", "18742"))
APP_VERSION = "1.0.0-windows"


def _resolve_config_dir() -> Path:
    override = os.environ.get("MYHUB_CONFIG_DIR", "").strip()
    if override:
        return Path(override)
    if sys.platform == "win32":
        appdata = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        return Path(appdata) / "MyHub"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "MyHub"
    return Path.home() / ".config" / "myhub-plasma"


def _resolve_web_dir() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / "web"  # type: ignore[attr-defined]
    return Path(__file__).resolve().parent / "web"


CONFIG_DIR = _resolve_config_dir()
WEB_DIR = _resolve_web_dir()
CREDENTIALS_FILE = CONFIG_DIR / "credentials.json"
TOKEN_FILE = CONFIG_DIR / "token.json"
SETTINGS_FILE = CONFIG_DIR / "settings.json"
LOCAL_TZ_NAME = "America/New_York"


def _fmt_12h(dt: datetime) -> str:
    """Cross-platform 12-hour clock formatting (Windows does not support %-I)."""
    return dt.strftime("%I:%M %p").lstrip("0")


def _get_tz(tz_name: str):
    try:
        return ZoneInfo(tz_name or LOCAL_TZ_NAME)
    except Exception:
        return datetime.now().astimezone().tzinfo or timezone.utc


def _get_startup_command() -> str:
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    tray_script = Path(__file__).resolve().parent.parent / "windows" / "myhub_tray.py"
    if tray_script.exists():
        return f'"{sys.executable}" "{tray_script}"'
    return f'"{sys.executable}" "{Path(__file__).resolve()}"'


MAC_LAUNCH_AGENT = Path.home() / "Library" / "LaunchAgents" / "com.valhallatechrecovery.myhub.plist"


def get_windows_startup() -> dict:
    if sys.platform == "darwin":
        return {"supported": True, "platform": "macos", "enabled": MAC_LAUNCH_AGENT.exists()}
    if sys.platform != "win32":
        return {"supported": False, "platform": sys.platform, "enabled": False}
    try:
        import winreg  # type: ignore
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_READ) as key:
            val, _ = winreg.QueryValueEx(key, "MyHubWindows")
            return {"supported": True, "platform": "windows", "enabled": bool(val)}
    except FileNotFoundError:
        return {"supported": True, "platform": "windows", "enabled": False}
    except Exception as exc:
        return {"supported": True, "platform": "windows", "enabled": False, "error": str(exc)}


def set_windows_startup(enabled: bool) -> dict:
    if sys.platform == "darwin":
        try:
            if enabled:
                MAC_LAUNCH_AGENT.parent.mkdir(parents=True, exist_ok=True)
                if getattr(sys, "frozen", False):
                    args_xml = f"    <string>{html.escape(sys.executable)}</string>\n"
                else:
                    mac_script = Path(__file__).resolve().parent.parent / "macos" / "myhub_mac.py"
                    args_xml = (
                        f"    <string>{html.escape(sys.executable)}</string>\n"
                        f"    <string>{html.escape(str(mac_script))}</string>\n"
                    )
                plist = (
                    '<?xml version="1.0" encoding="UTF-8"?>\n'
                    '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
                    '<plist version="1.0">\n<dict>\n'
                    '  <key>Label</key>\n  <string>com.valhallatechrecovery.myhub</string>\n'
                    '  <key>ProgramArguments</key>\n  <array>\n'
                    f'{args_xml}'
                    '  </array>\n'
                    '  <key>RunAtLoad</key>\n  <true/>\n'
                    '</dict>\n</plist>\n'
                )
                MAC_LAUNCH_AGENT.write_text(plist, encoding="utf-8")
            else:
                if MAC_LAUNCH_AGENT.exists():
                    MAC_LAUNCH_AGENT.unlink()
            return {"ok": True, "supported": True, "platform": "macos", "enabled": enabled}
        except Exception as exc:
            return {"ok": False, "supported": True, "platform": "macos", "error": str(exc)}
    if sys.platform != "win32":
        return {"ok": False, "supported": False, "error": "Auto-start toggle is supported on Windows and macOS"}
    try:
        import winreg  # type: ignore
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_SET_VALUE) as key:
            if enabled:
                winreg.SetValueEx(key, "MyHubWindows", 0, winreg.REG_SZ, _get_startup_command())
            else:
                try:
                    winreg.DeleteValue(key, "MyHubWindows")
                except FileNotFoundError:
                    pass
        return {"ok": True, "supported": True, "platform": "windows", "enabled": enabled}
    except Exception as exc:
        return {"ok": False, "supported": True, "platform": "windows", "error": str(exc)}

DEFAULT_SETTINGS = {
    "weather": {
        "name": "New York, NY",
        "latitude": 40.7128,
        "longitude": -74.0060,
        "timezone": LOCAL_TZ_NAME,
    },
    "feeds": [
        {"id": "bbc", "title": "BBC News", "url": "https://feeds.bbci.co.uk/news/rss.xml", "color": "#ff4d6d"},
        {"id": "npr-news", "title": "NPR News", "url": "https://feeds.npr.org/1001/rss.xml", "color": "#00d4ff"},
        {"id": "npr-politics", "title": "NPR Politics", "url": "https://feeds.npr.org/1014/rss.xml", "color": "#c77dff"},
        {"id": "npr-music", "title": "NPR Music", "url": "https://feeds.npr.org/1039/rss.xml", "color": "#00f5a0"},
    ],
}

GOOGLE_SCOPES = [
    "https://www.googleapis.com/auth/calendar",
    "https://www.googleapis.com/auth/tasks",
]

WMO_CODES = {
    0: ("Clear Sky", "☀️"),
    1: ("Mainly Clear", "🌤️"),
    2: ("Partly Cloudy", "⛅"),
    3: ("Overcast", "☁️"),
    45: ("Foggy", "🌫️"),
    48: ("Rime Fog", "🌫️"),
    51: ("Light Drizzle", "🌦️"),
    53: ("Drizzle", "🌦️"),
    55: ("Heavy Drizzle", "🌧️"),
    56: ("Freezing Drizzle", "🌧️"),
    57: ("Freezing Drizzle", "🌧️"),
    61: ("Light Rain", "🌦️"),
    63: ("Rain", "🌧️"),
    65: ("Heavy Rain", "🌧️"),
    66: ("Freezing Rain", "🌨️"),
    67: ("Freezing Rain", "🌨️"),
    71: ("Light Snow", "🌨️"),
    73: ("Snow", "❄️"),
    75: ("Heavy Snow", "❄️"),
    77: ("Snow Grains", "❄️"),
    80: ("Light Showers", "🌦️"),
    81: ("Showers", "🌧️"),
    82: ("Heavy Showers", "⛈️"),
    85: ("Snow Showers", "🌨️"),
    86: ("Heavy Snow Showers", "❄️"),
    95: ("Thunderstorm", "⛈️"),
    96: ("Thunderstorm & Hail", "⛈️"),
    99: ("Severe Thunderstorm", "⛈️"),
}

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) MyHubDesktop/1.0"
    if sys.platform == "win32"
    else (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) MyHubDesktop/1.0"
        if sys.platform == "darwin"
        else "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) MyHub/1.0"
    )
)

_cache_lock = threading.Lock()
_cache: dict[str, tuple[float, object]] = {}
_auth_lock = threading.Lock()
_oauth_state: dict[str, object] = {"inProgress": False, "lastError": None}


def ensure_config_dir() -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(CONFIG_DIR, 0o700)
    except OSError:
        pass


NEON_PALETTE = [
    "#00d4ff", "#00f5a0", "#c77dff", "#ff4d6d",
    "#ffbe0b", "#ff7b00", "#f72585", "#4cc9f0", "#72efdd",
]


def save_settings(settings: dict) -> None:
    ensure_config_dir()
    SETTINGS_FILE.write_text(json.dumps(settings, indent=2), encoding="utf-8")


def add_feed(body: dict) -> dict:
    url = (body.get("url") or "").strip()
    title = (body.get("title") or "").strip()
    color = (body.get("color") or "").strip()
    if not url:
        return {"ok": False, "error": "Feed URL is required"}
    if not (url.startswith("http://") or url.startswith("https://")):
        url = "https://" + url

    # Validate the feed live and auto-detect title if omitted
    try:
        status, raw = http_fetch(url, timeout=10)
        if status != 200:
            return {"ok": False, "error": f"Feed returned HTTP {status}"}
        root = ET.fromstring(raw)
        items = root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry")
        if not items:
            return {"ok": False, "error": "No RSS/Atom articles found at that URL"}
        if not title:
            detected = (
                root.findtext("./channel/title")
                or root.findtext("{http://www.w3.org/2005/Atom}title")
                or urlparse(url).netloc
            )
            title = _clean_text(detected, 32)
    except Exception as exc:
        return {"ok": False, "error": f"Invalid feed: {exc}"}

    settings = load_settings()
    feeds = list(settings.get("feeds", []))
    norm_new = url.rstrip("/").lower()
    if any(f["url"].rstrip("/").lower() == norm_new for f in feeds):
        return {"ok": False, "error": "That feed is already in your list"}

    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "feed"
    existing_ids = {f["id"] for f in feeds}
    fid = slug
    n = 2
    while fid in existing_ids:
        fid = f"{slug}-{n}"
        n += 1

    if not color:
        color = NEON_PALETTE[len(feeds) % len(NEON_PALETTE)]

    entry = {"id": fid, "title": title, "url": url, "color": color}
    feeds.append(entry)
    settings["feeds"] = feeds
    save_settings(settings)
    cache_clear("news")
    return {"ok": True, "feed": entry, "itemCount": len(items), "feeds": feeds}


def delete_feed(body: dict) -> dict:
    fid = (body.get("id") or "").strip()
    if not fid:
        return {"ok": False, "error": "Feed id is required"}
    settings = load_settings()
    feeds = [f for f in settings.get("feeds", []) if f["id"] != fid]
    settings["feeds"] = feeds
    save_settings(settings)
    cache_clear("news")
    return {"ok": True, "feeds": feeds}


def update_weather_location(body: dict) -> dict:
    query = (body.get("query") or "").strip()
    if not query:
        return {"ok": False, "error": "Enter a city name (e.g. Raleigh, NC)"}
    qs = urlencode({"name": query, "count": 1, "language": "en", "format": "json"})
    status, raw = http_fetch(f"https://geocoding-api.open-meteo.com/v1/search?{qs}", timeout=8)
    if status != 200:
        return {"ok": False, "error": f"Geocoding error (HTTP {status})"}
    results = json.loads(raw.decode("utf-8")).get("results") or []
    if not results:
        return {"ok": False, "error": f"Location not found: {query}"}
    r = results[0]
    admin = r.get("admin1") or r.get("country_code") or ""
    display = f"{r['name']}, {admin}" if admin else r["name"]
    settings = load_settings()
    settings["weather"] = {
        "name": display,
        "latitude": r["latitude"],
        "longitude": r["longitude"],
        "timezone": r.get("timezone", LOCAL_TZ_NAME),
    }
    save_settings(settings)
    cache_clear("weather")
    return {"ok": True, "weather": settings["weather"]}


def load_settings() -> dict:
    ensure_config_dir()
    if SETTINGS_FILE.exists():
        try:
            data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
            merged = dict(DEFAULT_SETTINGS)
            merged.update(data)
            return merged
        except Exception:
            pass
    return DEFAULT_SETTINGS


def cache_get(key: str, ttl: float):
    with _cache_lock:
        entry = _cache.get(key)
        if entry and (time.time() - entry[0]) < ttl:
            return entry[1]
    return None


def cache_set(key: str, value: object) -> None:
    with _cache_lock:
        _cache[key] = (time.time(), value)


def cache_clear(prefix: str = "") -> None:
    with _cache_lock:
        if not prefix:
            _cache.clear()
        else:
            for k in [k for k in _cache if k.startswith(prefix)]:
                del _cache[k]


def http_fetch(url: str, headers: dict | None = None, data: bytes | None = None, method: str | None = None, timeout: int = 12) -> tuple[int, bytes]:
    hdrs = {"User-Agent": USER_AGENT}
    if headers:
        hdrs.update(headers)
    req = Request(url, data=data, headers=hdrs, method=method)
    try:
        with urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read()
    except HTTPError as e:
        return e.code, e.read()


# ------------------------- Weather -------------------------

def fetch_weather(force: bool = False) -> dict:
    if not force:
        cached = cache_get("weather", 900)
        if cached is not None:
            return cached

    settings = load_settings()["weather"]
    params = urlencode({
        "latitude": settings["latitude"],
        "longitude": settings["longitude"],
        "timezone": settings.get("timezone", LOCAL_TZ_NAME),
        "temperature_unit": "fahrenheit",
        "wind_speed_unit": "mph",
        "current": "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m,pressure_msl,is_day",
        "hourly": "pressure_msl",
        "past_hours": 4,
        "forecast_hours": 1,
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
        "forecast_days": 5,
    })
    url = f"https://api.open-meteo.com/v1/forecast?{params}"
    status, body = http_fetch(url)
    if status != 200:
        raise RuntimeError(f"Weather API returned HTTP {status}")

    raw = json.loads(body.decode("utf-8"))
    cur = raw.get("current", {})
    wcode = int(cur.get("weather_code", 0))
    label, icon = WMO_CODES.get(wcode, ("Clear", "☀️"))
    if wcode in (0, 1) and cur.get("is_day") == 0:
        icon = "🌙"

    daily_raw = raw.get("daily", {})
    dates = daily_raw.get("time", [])
    codes = daily_raw.get("weather_code", [])
    highs = daily_raw.get("temperature_2m_max", [])
    lows = daily_raw.get("temperature_2m_min", [])
    precips = daily_raw.get("precipitation_probability_max", [])

    forecast = []
    for i in range(min(len(dates), 5)):
        d_obj = date.fromisoformat(dates[i])
        d_label, d_icon = WMO_CODES.get(int(codes[i]), ("Clear", "☀️"))
        forecast.append({
            "date": dates[i],
            "dayName": "Today" if i == 0 else d_obj.strftime("%a"),
            "high": round(highs[i]),
            "low": round(lows[i]),
            "precip": int(precips[i] or 0),
            "condition": d_label,
            "icon": d_icon,
        })

    pressure_hpa = float(cur.get("pressure_msl", 0) or 0)
    pressure_inhg = round(pressure_hpa * 0.02952998, 2) if pressure_hpa else None

    hourly_pressures = [p for p in raw.get("hourly", {}).get("pressure_msl", []) if p is not None]
    pressure_trend = "Steady"
    pressure_arrow = "→"
    if pressure_hpa and len(hourly_pressures) >= 2:
        delta_hpa = pressure_hpa - float(hourly_pressures[0])
        if delta_hpa >= 0.5:
            pressure_trend, pressure_arrow = "Rising", "↑"
        elif delta_hpa <= -0.5:
            pressure_trend, pressure_arrow = "Falling", "↓"

    result = {
        "location": settings["name"],
        "temp": round(cur.get("temperature_2m", 0)),
        "feelsLike": round(cur.get("apparent_temperature", 0)),
        "humidity": int(cur.get("relative_humidity_2m", 0)),
        "windMph": round(cur.get("wind_speed_10m", 0)),
        "pressureHpa": round(pressure_hpa) if pressure_hpa else None,
        "pressureInHg": pressure_inhg,
        "pressureTrend": pressure_trend,
        "pressureArrow": pressure_arrow,
        "condition": label,
        "icon": icon,
        "todayHigh": forecast[0]["high"] if forecast else None,
        "todayLow": forecast[0]["low"] if forecast else None,
        "forecast": forecast,
        "updatedAt": _fmt_12h(datetime.now()),
    }
    cache_set("weather", result)
    return result


# ------------------------- News -------------------------

IMG_TAG_RE = re.compile(r'<img[^>]+src=["\'](https?://[^"\']+)["\']', re.IGNORECASE)
OG_IMG_RE = re.compile(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\'](https?://[^"\']+)["\']', re.IGNORECASE)
OG_IMG_REV_RE = re.compile(r'<meta[^>]+content=["\'](https?://[^"\']+)["\'][^>]+property=["\']og:image["\']', re.IGNORECASE)
BRIGHTSPOT_RE = re.compile(r"/resize/\d+x\d+!?/quality/\d+/format/\w+/", re.IGNORECASE)
HTML_TAG_RE = re.compile(r"<[^>]+>")


def _clean_text(text: str | None, max_len: int = 160) -> str:
    if not text:
        return ""
    plain = HTML_TAG_RE.sub(" ", html.unescape(text))
    plain = re.sub(r"\s+", " ", plain).strip()
    if len(plain) > max_len:
        plain = plain[: max_len - 1].rstrip() + "…"
    return plain


def _valid_image_url(url: str | None) -> str:
    if not url:
        return ""
    u = html.unescape(url.strip())
    if not (u.startswith("http://") or u.startswith("https://")):
        return ""
    low = u.lower()
    if any(bad in low for bad in ("undefined", "tracking", "pixel", "1x1", "npr.org/include", "facebook-default", "feedburner")):
        return ""
    if u.startswith("http://"):
        u = "https://" + u[7:]
    # Rewrite huge NPR Brightspot 6000px+ WebP images into fast 480px JPEGs for Qt QML
    if "brightspotcdn.com" in low:
        u = BRIGHTSPOT_RE.sub("/resize/480/quality/80/format/jpeg/", u)
        u = u.replace("/format/webp/", "/format/jpeg/")
    # Upgrade tiny BBC 240px thumbnails to crisp 480px
    if "ichef.bbci.co.uk/ace/standard/240/" in u:
        u = u.replace("/standard/240/", "/standard/480/")
    return u


def _fetch_og_image(article_url: str) -> str:
    try:
        status, body = http_fetch(article_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=4)
        if status != 200:
            return ""
        head = body[:32768].decode("utf-8", errors="ignore")
        m = OG_IMG_RE.search(head) or OG_IMG_REV_RE.search(head)
        if m:
            return _valid_image_url(m.group(1))
    except Exception:
        pass
    return ""


def _format_age(dt: datetime | None) -> str:
    if dt is None:
        return ""
    now = datetime.now(timezone.utc)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    mins = max(0, int((now - dt).total_seconds() // 60))
    if mins < 60:
        return f"{mins}m ago"
    hrs = mins // 60
    if hrs < 24:
        return f"{hrs}h ago"
    return f"{hrs // 24}d ago"


def _fetch_single_feed(feed_cfg: dict) -> list[dict]:
    items: list[dict] = []
    try:
        status, body = http_fetch(feed_cfg["url"], timeout=10)
        if status != 200:
            return []
        root = ET.fromstring(body)
    except Exception:
        return []

    ns = {
        "media": "http://search.yahoo.com/mrss/",
        "content": "http://purl.org/rss/1.0/modules/content/",
        "atom": "http://www.w3.org/2005/Atom",
    }

    rss_items = root.findall(".//item")[:12]
    if not rss_items:
        # Support Atom feeds (<entry>)
        for elem in root.findall(".//atom:entry", namespaces=ns)[:12]:
            title = _clean_text(elem.findtext("atom:title", namespaces=ns), 140)
            link_el = elem.find("atom:link[@rel='alternate']", namespaces=ns) or elem.find("atom:link", namespaces=ns)
            link = (link_el.attrib.get("href", "") if link_el is not None else "").strip()
            if not title or not link:
                continue
            body_raw = elem.findtext("atom:content", namespaces=ns) or elem.findtext("atom:summary", namespaces=ns) or ""
            summary = _clean_text(body_raw, 130)
            pub_raw = elem.findtext("atom:published", namespaces=ns) or elem.findtext("atom:updated", namespaces=ns)
            pub_dt = None
            pub_ts = 0.0
            if pub_raw:
                try:
                    pub_dt = datetime.fromisoformat(pub_raw.replace("Z", "+00:00"))
                    pub_ts = pub_dt.timestamp()
                except Exception:
                    pass
            image = ""
            match = IMG_TAG_RE.search(body_raw)
            if match:
                image = _valid_image_url(match.group(1))
            items.append({
                "feedId": feed_cfg["id"],
                "source": feed_cfg["title"],
                "sourceColor": feed_cfg.get("color", "#00d4ff"),
                "title": title,
                "summary": summary,
                "link": link,
                "image": image,
                "age": _format_age(pub_dt),
                "publishedTs": pub_ts,
            })
        items.sort(key=lambda x: x["publishedTs"], reverse=True)
        return items

    for elem in rss_items:
        title = _clean_text(elem.findtext("title"), 140)
        link = (elem.findtext("link") or "").strip()
        if not title or not link:
            continue

        desc_raw = elem.findtext("description") or ""
        encoded_raw = elem.findtext("content:encoded", namespaces=ns) or ""
        summary = _clean_text(desc_raw, 130)

        pub_raw = elem.findtext("pubDate")
        pub_dt = None
        pub_ts = 0.0
        if pub_raw:
            try:
                pub_dt = parsedate_to_datetime(pub_raw)
                pub_ts = pub_dt.timestamp()
            except Exception:
                pass

        # Extract best thumbnail
        image = ""
        for tag in ("media:thumbnail", "media:content"):
            for m in elem.findall(tag, namespaces=ns):
                cand = _valid_image_url(m.attrib.get("url"))
                if cand:
                    image = cand
                    break
            if image:
                break
        if not image:
            enc = elem.find("enclosure")
            if enc is not None and "image" in enc.attrib.get("type", ""):
                image = _valid_image_url(enc.attrib.get("url"))
        if not image:
            for blob in (encoded_raw, desc_raw):
                match = IMG_TAG_RE.search(blob)
                if match:
                    cand = _valid_image_url(match.group(1))
                    if cand:
                        image = cand
                        break

        # Upgrade tiny BBC 240px thumbnails to crisp 480px
        if "ichef.bbci.co.uk/ace/standard/240/" in image:
            image = image.replace("/standard/240/", "/standard/480/")

        items.append({
            "feedId": feed_cfg["id"],
            "source": feed_cfg["title"],
            "sourceColor": feed_cfg.get("color", "#00d4ff"),
            "title": title,
            "summary": summary,
            "link": link,
            "image": image,
            "age": _format_age(pub_dt),
            "publishedTs": pub_ts,
        })

    items.sort(key=lambda x: x["publishedTs"], reverse=True)
    return items


def _interleave_feeds(buckets: dict[str, list[dict]]) -> list[dict]:
    keys = [k for k, v in buckets.items() if v]
    work = {k: list(buckets[k]) for k in keys}
    result: list[dict] = []
    last_key = None
    while keys:
        random.shuffle(keys)
        if len(keys) > 1 and keys[0] == last_key:
            swap = random.randrange(1, len(keys))
            keys[0], keys[swap] = keys[swap], keys[0]
        next_keys = []
        for k in keys:
            result.append(work[k].pop(0))
            last_key = k
            if work[k]:
                next_keys.append(k)
        keys = next_keys
    return result


def fetch_news(force: bool = False) -> dict:
    if not force:
        cached = cache_get("news", 900)
        if cached is not None:
            return cached

    feeds = load_settings()["feeds"]
    buckets: dict[str, list[dict]] = {}
    with ThreadPoolExecutor(max_workers=min(12, max(1, len(feeds)))) as pool:
        futs = {pool.submit(_fetch_single_feed, f): f["id"] for f in feeds}
        for fut, fid in futs.items():
            buckets[fid] = fut.result()

    # Deduplicate stories that appear in multiple feeds (e.g. NPR News + NPR Politics)
    seen_links: set[str] = set()
    for fid in list(buckets.keys()):
        deduped = []
        for art in buckets[fid]:
            norm = art["link"].split("?")[0].rstrip("/")
            if norm in seen_links:
                continue
            seen_links.add(norm)
            deduped.append(art)
        buckets[fid] = deduped

    articles = _interleave_feeds(buckets)

    # Fill missing thumbnails via og:image for top articles (in parallel)
    missing = [a for a in articles[:40] if not a["image"]]
    if missing:
        with ThreadPoolExecutor(max_workers=min(8, len(missing))) as pool:
            img_map = list(pool.map(lambda a: _fetch_og_image(a["link"]), missing))
            for art, img in zip(missing, img_map):
                if img:
                    art["image"] = img

    result = {
        "sources": [{"id": f["id"], "title": f["title"], "color": f.get("color", "#00d4ff")} for f in feeds],
        "articles": articles,
        "updatedAt": _fmt_12h(datetime.now()),
    }
    cache_set("news", result)
    return result


# ------------------------- Google OAuth2 -------------------------

def load_google_credentials() -> tuple[str, str] | None:
    if not CREDENTIALS_FILE.exists():
        return None
    try:
        raw = json.loads(CREDENTIALS_FILE.read_text(encoding="utf-8"))
        section = raw.get("installed") or raw.get("web") or raw
        cid = (section.get("client_id") or "").strip()
        csec = (section.get("client_secret") or "").strip()
        if cid and csec:
            return cid, csec
    except Exception:
        pass
    return None


def save_google_credentials(client_id: str, client_secret: str) -> None:
    ensure_config_dir()
    payload = {
        "installed": {
            "client_id": client_id.strip(),
            "client_secret": client_secret.strip(),
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
        }
    }
    CREDENTIALS_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    try:
        os.chmod(CREDENTIALS_FILE, 0o600)
    except OSError:
        pass


def load_token() -> dict | None:
    if not TOKEN_FILE.exists():
        return None
    try:
        return json.loads(TOKEN_FILE.read_text(encoding="utf-8"))
    except Exception:
        return None


def save_token(token_data: dict) -> None:
    ensure_config_dir()
    TOKEN_FILE.write_text(json.dumps(token_data, indent=2), encoding="utf-8")
    try:
        os.chmod(TOKEN_FILE, 0o600)
    except OSError:
        pass


def get_valid_access_token() -> str | None:
    with _auth_lock:
        token = load_token()
        if not token:
            return None
        expires_at = float(token.get("expires_at", 0))
        if token.get("access_token") and time.time() < (expires_at - 60):
            return token["access_token"]

        refresh_token = token.get("refresh_token")
        creds = load_google_credentials()
        if not refresh_token or not creds:
            return None

        cid, csec = creds
        body = urlencode({
            "client_id": cid,
            "client_secret": csec,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        }).encode("utf-8")
        status, resp_bytes = http_fetch(
            "https://oauth2.googleapis.com/token",
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            data=body,
            method="POST",
        )
        if status != 200:
            return None
        refreshed = json.loads(resp_bytes.decode("utf-8"))
        token["access_token"] = refreshed["access_token"]
        token["expires_at"] = time.time() + int(refreshed.get("expires_in", 3600))
        save_token(token)
        return token["access_token"]


def start_oauth_flow() -> dict:
    creds = load_google_credentials()
    if not creds:
        return {"ok": False, "error": f"No credentials found at {CREDENTIALS_FILE}"}

    cid, csec = creds
    state_token = secrets.token_urlsafe(24)
    result_holder: dict[str, object] = {}

    class CallbackHandler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            pass

        def do_GET(self):
            parsed = urlparse(self.path)
            qs = parse_qs(parsed.query)
            if qs.get("state", [""])[0] != state_token:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"Invalid OAuth state.")
                return
            if "error" in qs:
                result_holder["error"] = qs["error"][0]
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"Authorization denied. You can close this tab.")
                return
            code = qs.get("code", [""])[0]
            result_holder["code"] = code
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(
                b"<html><body style='background:#14161f;color:#e6f1ff;font-family:sans-serif;text-align:center;padding:60px'>"
                b"<h2>MyHub Plasma Connected!</h2><p>Google Calendar &amp; Tasks are linked. You can close this tab.</p>"
                b"</body></html>"
            )

    cb_server = ThreadingHTTPServer(("127.0.0.1", 0), CallbackHandler)
    cb_port = cb_server.server_address[1]
    redirect_uri = f"http://127.0.0.1:{cb_port}/callback"

    auth_url = "https://accounts.google.com/o/oauth2/v2/auth?" + urlencode({
        "client_id": cid,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": " ".join(GOOGLE_SCOPES),
        "access_type": "offline",
        "prompt": "consent",
        "state": state_token,
    })

    def worker():
        _oauth_state["inProgress"] = True
        _oauth_state["lastError"] = None
        cb_server.timeout = 180
        try:
            cb_server.handle_request()
            if "error" in result_holder:
                _oauth_state["lastError"] = str(result_holder["error"])
                return
            code = result_holder.get("code")
            if not code:
                _oauth_state["lastError"] = "Sign-in timed out."
                return
            body = urlencode({
                "code": code,
                "client_id": cid,
                "client_secret": csec,
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
            }).encode("utf-8")
            status, resp_bytes = http_fetch(
                "https://oauth2.googleapis.com/token",
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                data=body,
                method="POST",
            )
            if status != 200:
                _oauth_state["lastError"] = f"Token exchange failed (HTTP {status})"
                return
            tok = json.loads(resp_bytes.decode("utf-8"))
            tok["expires_at"] = time.time() + int(tok.get("expires_in", 3600))
            save_token(tok)
            cache_clear("calendar:")
            cache_clear("tasks")
        except Exception as exc:
            _oauth_state["lastError"] = str(exc)
        finally:
            cb_server.server_close()
            _oauth_state["inProgress"] = False

    threading.Thread(target=worker, daemon=True).start()
    webbrowser.open(auth_url)
    return {"ok": True, "authUrl": auth_url}


def google_api(url: str, method: str = "GET", payload: dict | None = None) -> tuple[int, dict]:
    token = get_valid_access_token()
    if not token:
        return 401, {"error": "Not connected to Google"}
    headers = {"Authorization": f"Bearer {token}"}
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")
    status, body = http_fetch(url, headers=headers, data=data, method=method)
    if not body:
        return status, {}
    try:
        return status, json.loads(body.decode("utf-8"))
    except Exception:
        return status, {"raw": body.decode("utf-8", errors="replace")}


# ------------------------- Google Calendar -------------------------

def fetch_calendar_month(year: int, month: int, force: bool = False) -> dict:
    cache_key = f"calendar:{year}-{month:02d}"
    if not force:
        cached = cache_get(cache_key, 300)
        if cached is not None:
            return cached

    tz = _get_tz(load_settings()["weather"].get("timezone", LOCAL_TZ_NAME))
    first_of_month = date(year, month, 1)
    # 6-week grid starting Sunday
    days_back = (first_of_month.weekday() + 1) % 7
    grid_start = first_of_month - timedelta(days=days_back)
    grid_end = grid_start + timedelta(days=42)

    time_min = datetime(grid_start.year, grid_start.month, grid_start.day, tzinfo=tz).isoformat()
    time_max = datetime(grid_end.year, grid_end.month, grid_end.day, tzinfo=tz).isoformat()

    status, cal_list_resp = google_api("https://www.googleapis.com/calendar/v3/users/me/calendarList?minAccessRole=reader")
    if status == 401:
        return {"connected": False, "year": year, "month": month, "eventsByDate": {}, "calendars": []}
    if status != 200:
        return {"connected": True, "error": f"Calendar API error (HTTP {status})", "year": year, "month": month, "eventsByDate": {}, "calendars": []}

    calendars = [
        c for c in cal_list_resp.get("items", [])
        if c.get("selected", True) and not c.get("deleted", False)
    ]

    events_by_date: dict[str, list[dict]] = {}

    def fetch_cal(cal: dict) -> list[tuple[dict, dict]]:
        cid = cal["id"]
        qs = urlencode({
            "timeMin": time_min,
            "timeMax": time_max,
            "singleEvents": "true",
            "orderBy": "startTime",
            "maxResults": 250,
        })
        st, resp = google_api(f"https://www.googleapis.com/calendar/v3/calendars/{urlencode({'x': cid})[2:]}/events?{qs}")
        if st != 200:
            return []
        return [(cal, ev) for ev in resp.get("items", []) if ev.get("status") != "cancelled"]

    with ThreadPoolExecutor(max_workers=min(6, max(1, len(calendars)))) as pool:
        for pairs in pool.map(fetch_cal, calendars):
            for cal, ev in pairs:
                start_obj = ev.get("start", {})
                end_obj = ev.get("end", {})
                color = cal.get("backgroundColor") or "#00d4ff"
                all_day = "date" in start_obj and "dateTime" not in start_obj

                if all_day:
                    s_date = date.fromisoformat(start_obj["date"])
                    e_date = date.fromisoformat(end_obj.get("date", start_obj["date"]))
                    span_end = max(s_date + timedelta(days=1), e_date)
                    cur = s_date
                    while cur < span_end:
                        if grid_start <= cur < grid_end:
                            dkey = cur.isoformat()
                            events_by_date.setdefault(dkey, []).append({
                                "id": ev.get("id", ""),
                                "title": ev.get("summary") or "(No title)",
                                "allDay": True,
                                "startTime": "All day",
                                "endTime": "",
                                "sortKey": "00:00",
                                "location": ev.get("location", ""),
                                "calendar": cal.get("summary", ""),
                                "color": color,
                                "link": ev.get("htmlLink", ""),
                            })
                        cur += timedelta(days=1)
                else:
                    s_dt = datetime.fromisoformat(start_obj["dateTime"].replace("Z", "+00:00")).astimezone(tz)
                    e_dt = datetime.fromisoformat(end_obj["dateTime"].replace("Z", "+00:00")).astimezone(tz) if end_obj.get("dateTime") else s_dt
                    dkey = s_dt.date().isoformat()
                    events_by_date.setdefault(dkey, []).append({
                        "id": ev.get("id", ""),
                        "title": ev.get("summary") or "(No title)",
                        "allDay": False,
                        "startTime": _fmt_12h(s_dt),
                        "endTime": _fmt_12h(e_dt),
                        "sortKey": s_dt.strftime("%H:%M"),
                        "location": ev.get("location", ""),
                        "calendar": cal.get("summary", ""),
                        "color": color,
                        "link": ev.get("htmlLink", ""),
                    })

    for dkey in events_by_date:
        events_by_date[dkey].sort(key=lambda e: (0 if e["allDay"] else 1, e["sortKey"], e["title"]))

    result = {
        "connected": True,
        "year": year,
        "month": month,
        "eventsByDate": events_by_date,
        "calendars": [{"id": c["id"], "name": c.get("summary", ""), "color": c.get("backgroundColor", "#00d4ff")} for c in calendars],
    }
    cache_set(cache_key, result)
    return result


def create_calendar_event(body: dict) -> dict:
    title = (body.get("title") or "").strip()
    event_date = (body.get("date") or "").strip()
    if not title or not event_date:
        return {"ok": False, "error": "Title and date are required"}

    tz_name = load_settings()["weather"].get("timezone", LOCAL_TZ_NAME)
    all_day = bool(body.get("allDay", False))
    start_t = (body.get("startTime") or "09:00").strip()
    end_t = (body.get("endTime") or "").strip()

    if all_day:
        d = date.fromisoformat(event_date)
        ev_payload = {
            "summary": title,
            "start": {"date": d.isoformat()},
            "end": {"date": (d + timedelta(days=1)).isoformat()},
        }
    else:
        s_dt = datetime.fromisoformat(f"{event_date}T{start_t}:00").replace(tzinfo=_get_tz(tz_name))
        if end_t:
            e_dt = datetime.fromisoformat(f"{event_date}T{end_t}:00").replace(tzinfo=_get_tz(tz_name))
            if e_dt <= s_dt:
                e_dt = s_dt + timedelta(hours=1)
        else:
            e_dt = s_dt + timedelta(hours=1)
        ev_payload = {
            "summary": title,
            "start": {"dateTime": s_dt.isoformat(), "timeZone": tz_name},
            "end": {"dateTime": e_dt.isoformat(), "timeZone": tz_name},
        }

    status, resp = google_api("https://www.googleapis.com/calendar/v3/calendars/primary/events", method="POST", payload=ev_payload)
    if status not in (200, 201):
        return {"ok": False, "error": resp.get("error", {}).get("message", f"HTTP {status}")}
    cache_clear("calendar:")
    return {"ok": True, "id": resp.get("id", "")}


# ------------------------- Google Tasks -------------------------

def fetch_tasks(force: bool = False) -> dict:
    if not force:
        cached = cache_get("tasks", 180)
        if cached is not None:
            return cached

    status, lists_resp = google_api("https://tasks.googleapis.com/tasks/v1/users/@me/lists?maxResults=50")
    if status == 401:
        return {"connected": False, "lists": []}
    if status != 200:
        msg = lists_resp.get("error", {}).get("message", f"Tasks API error (HTTP {status})")
        return {"connected": True, "error": msg, "lists": []}

    task_lists = lists_resp.get("items", [])

    def load_list(tl: dict) -> dict:
        lid = tl["id"]
        raw_items: list[dict] = []
        page_token = ""
        while True:
            params: dict[str, object] = {
                "showCompleted": "true",
                "showHidden": "false",
                "maxResults": 100,
            }
            if page_token:
                params["pageToken"] = page_token
            qs = urlencode(params)
            st, resp = google_api(f"https://tasks.googleapis.com/tasks/v1/lists/{lid}/tasks?{qs}")
            if st != 200:
                break
            raw_items.extend(resp.get("items", []))
            page_token = resp.get("nextPageToken", "")
            if not page_token:
                break

        by_id: dict[str, dict] = {}
        for t in raw_items:
            if not (t.get("title") or "").strip():
                continue
            due_raw = t.get("due", "")
            due_date = due_raw[:10] if due_raw else ""
            by_id[t["id"]] = {
                "id": t["id"],
                "listId": lid,
                "parent": t.get("parent", ""),
                "title": t.get("title", ""),
                "notes": t.get("notes", ""),
                "completed": t.get("status") == "completed",
                "due": due_date,
                "position": t.get("position", ""),
            }

        children_map: dict[str, list[dict]] = {}
        roots: list[dict] = []
        for item in by_id.values():
            pid = item["parent"]
            if pid and pid in by_id:
                children_map.setdefault(pid, []).append(item)
            else:
                roots.append(item)

        def root_sort_key(x: dict) -> tuple:
            return (1 if x["completed"] else 0, x["due"] or "9999-99-99", x["position"])

        def child_sort_key(x: dict) -> tuple:
            return (1 if x["completed"] else 0, x["position"])

        ordered: list[dict] = []
        visited: set[str] = set()

        def walk(node: dict, depth: int) -> None:
            if node["id"] in visited:
                return
            visited.add(node["id"])
            kids = sorted(children_map.get(node["id"], []), key=child_sort_key)
            entry = dict(node)
            entry["depth"] = depth
            entry["subtaskCount"] = len(kids)
            ordered.append(entry)
            for kid in kids:
                walk(kid, depth + 1)

        for root in sorted(roots, key=root_sort_key):
            walk(root, 0)

        return {
            "id": lid,
            "title": tl.get("title", "Tasks"),
            "tasks": ordered,
        }

    with ThreadPoolExecutor(max_workers=min(6, max(1, len(task_lists)))) as pool:
        enriched = list(pool.map(load_list, task_lists))

    result = {"connected": True, "lists": enriched}
    cache_set("tasks", result)
    return result


def create_task(body: dict) -> dict:
    title = (body.get("title") or "").strip()
    list_id = (body.get("listId") or "@default").strip()
    due = (body.get("due") or "").strip()
    if not title:
        return {"ok": False, "error": "Task title is required"}
    payload: dict[str, object] = {"title": title}
    if due:
        payload["due"] = f"{due}T00:00:00.000Z"
    status, resp = google_api(f"https://tasks.googleapis.com/tasks/v1/lists/{list_id}/tasks", method="POST", payload=payload)
    if status not in (200, 201):
        return {"ok": False, "error": resp.get("error", {}).get("message", f"HTTP {status}")}
    cache_clear("tasks")
    return {"ok": True, "id": resp.get("id", "")}


def toggle_task(body: dict) -> dict:
    list_id = (body.get("listId") or "").strip()
    task_id = (body.get("taskId") or "").strip()
    completed = bool(body.get("completed", False))
    if not list_id or not task_id:
        return {"ok": False, "error": "listId and taskId required"}
    payload = {
        "status": "completed" if completed else "needsAction",
        "completed": datetime.now(timezone.utc).isoformat() if completed else None,
    }
    status, resp = google_api(
        f"https://tasks.googleapis.com/tasks/v1/lists/{list_id}/tasks/{task_id}",
        method="PATCH",
        payload=payload,
    )
    if status != 200:
        return {"ok": False, "error": resp.get("error", {}).get("message", f"HTTP {status}")}
    cache_clear("tasks")
    return {"ok": True}


def delete_task(body: dict) -> dict:
    list_id = (body.get("listId") or "").strip()
    task_id = (body.get("taskId") or "").strip()
    if not list_id or not task_id:
        return {"ok": False, "error": "listId and taskId required"}
    status, _ = google_api(f"https://tasks.googleapis.com/tasks/v1/lists/{list_id}/tasks/{task_id}", method="DELETE")
    if status not in (200, 204):
        return {"ok": False, "error": f"HTTP {status}"}
    cache_clear("tasks")
    return {"ok": True}


# ------------------------- HTTP Server -------------------------

class HubHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _send_json(self, code: int, payload: object) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def _send_static(self, rel_path: str) -> None:
        clean = rel_path.lstrip("/") or "index.html"
        if ".." in clean:
            self._send_json(400, {"error": "Invalid path"})
            return
        target = (WEB_DIR / clean).resolve()
        if not str(target).startswith(str(WEB_DIR.resolve())) or not target.is_file():
            self._send_json(404, {"error": "Not found"})
            return
        data = target.read_bytes()
        ctype, _ = mimetypes.guess_type(str(target))
        if not ctype:
            ctype = "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype = f"{ctype}; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query)
        force = qs.get("refresh", ["0"])[0] == "1"

        try:
            if parsed.path in ("/", "/index.html"):
                self._send_static("index.html")
            elif parsed.path.startswith("/static/"):
                self._send_static(parsed.path[len("/static/"):])
            elif parsed.path == "/api/health":
                self._send_json(200, {"ok": True, "version": APP_VERSION, "platform": sys.platform})
            elif parsed.path == "/api/system/startup":
                self._send_json(200, get_windows_startup())
            elif parsed.path == "/api/settings":
                self._send_json(200, load_settings())
            elif parsed.path == "/api/weather":
                self._send_json(200, fetch_weather(force=force))
            elif parsed.path == "/api/moon":
                self._send_json(200, get_moon_phase())
            elif parsed.path == "/api/fortune":
                reroll = qs.get("reroll", ["0"])[0] == "1"
                self._send_json(200, get_fortune(reroll=reroll))
            elif parsed.path == "/api/news":
                self._send_json(200, fetch_news(force=force))
            elif parsed.path == "/api/auth/status":
                has_creds = load_google_credentials() is not None
                connected = get_valid_access_token() is not None if has_creds else False
                self._send_json(200, {
                    "hasCredentials": has_creds,
                    "connected": connected,
                    "inProgress": bool(_oauth_state["inProgress"]),
                    "lastError": _oauth_state["lastError"],
                    "credentialsPath": str(CREDENTIALS_FILE),
                })
            elif parsed.path == "/api/calendar":
                today = date.today()
                year = int(qs.get("year", [str(today.year)])[0])
                month = int(qs.get("month", [str(today.month)])[0])
                self._send_json(200, fetch_calendar_month(year, month, force=force))
            elif parsed.path == "/api/tasks":
                self._send_json(200, fetch_tasks(force=force))
            else:
                self._send_json(404, {"error": "Not found"})
        except Exception as exc:
            self._send_json(500, {"error": str(exc)})

    def do_POST(self):
        parsed = urlparse(self.path)
        try:
            body = self._read_json()
            if parsed.path == "/api/auth/credentials":
                cid = (body.get("clientId") or "").strip()
                csec = (body.get("clientSecret") or "").strip()
                if not cid or not csec:
                    self._send_json(400, {"ok": False, "error": "Client ID and Client Secret are required"})
                    return
                save_google_credentials(cid, csec)
                self._send_json(200, {"ok": True})
            elif parsed.path == "/api/auth/start":
                self._send_json(200, start_oauth_flow())
            elif parsed.path == "/api/auth/disconnect":
                if TOKEN_FILE.exists():
                    TOKEN_FILE.unlink()
                cache_clear("calendar:")
                cache_clear("tasks")
                self._send_json(200, {"ok": True})
            elif parsed.path == "/api/calendar/event":
                self._send_json(200, create_calendar_event(body))
            elif parsed.path == "/api/tasks":
                self._send_json(200, create_task(body))
            elif parsed.path == "/api/tasks/toggle":
                self._send_json(200, toggle_task(body))
            elif parsed.path == "/api/tasks/delete":
                self._send_json(200, delete_task(body))
            elif parsed.path == "/api/settings/feeds":
                self._send_json(200, add_feed(body))
            elif parsed.path == "/api/settings/feeds/delete":
                self._send_json(200, delete_feed(body))
            elif parsed.path == "/api/settings/weather":
                self._send_json(200, update_weather_location(body))
            elif parsed.path == "/api/system/startup":
                self._send_json(200, set_windows_startup(bool(body.get("enabled", False))))
            elif parsed.path == "/api/open-url":
                raw_url = (body.get("url") or "").strip()
                if raw_url.startswith("http://") or raw_url.startswith("https://"):
                    webbrowser.open(raw_url)
                    self._send_json(200, {"ok": True})
                else:
                    self._send_json(400, {"ok": False, "error": "Only http/https URLs allowed"})
            else:
                self._send_json(404, {"error": "Not found"})
        except Exception as exc:
            self._send_json(500, {"error": str(exc)})


def start_server_in_thread(host: str = HOST, port: int = PORT) -> ThreadingHTTPServer:
    ensure_config_dir()
    ThreadingHTTPServer.allow_reuse_address = True
    server = ThreadingHTTPServer((host, port), HubHandler)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    return server


def main() -> None:
    ensure_config_dir()
    ThreadingHTTPServer.allow_reuse_address = True
    server = ThreadingHTTPServer((HOST, PORT), HubHandler)
    print(f"MyHub backend listening on http://{HOST}:{PORT}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
