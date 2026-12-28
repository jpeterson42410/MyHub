"""Astronomical moon phase calculator for MyHub Plasma."""

from datetime import datetime, timezone
import math

# Reference New Moon: 2000-01-06 18:14 UTC (JD 2451550.2597)
SYNODIC_MONTH = 29.530588853
REF_NEW_MOON = datetime(2000, 1, 6, 18, 14, 0, tzinfo=timezone.utc)


def get_moon_phase(now: datetime | None = None) -> dict:
    if now is None:
        now = datetime.now(timezone.utc)
    elif now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)

    days_since = (now - REF_NEW_MOON).total_seconds() / 86400.0
    age = days_since % SYNODIC_MONTH
    phase = age / SYNODIC_MONTH  # 0.0 = New, 0.5 = Full, 1.0 = New
    illumination = (1.0 - math.cos(2.0 * math.pi * phase)) / 2.0 * 100.0

    if phase < 0.033863 or phase >= 0.966137:
        name, emoji = "New Moon", "🌑"
    elif phase < 0.216137:
        name, emoji = "Waxing Crescent", "🌒"
    elif phase < 0.283863:
        name, emoji = "First Quarter", "🌓"
    elif phase < 0.466137:
        name, emoji = "Waxing Gibbous", "🌔"
    elif phase < 0.533863:
        name, emoji = "Full Moon", "🌕"
    elif phase < 0.716137:
        name, emoji = "Waning Gibbous", "🌖"
    elif phase < 0.783863:
        name, emoji = "Last Quarter", "🌗"
    else:
        name, emoji = "Waning Crescent", "🌘"

    full_age = SYNODIC_MONTH / 2.0
    days_to_full = (full_age - age) % SYNODIC_MONTH
    days_to_new = (SYNODIC_MONTH - age) % SYNODIC_MONTH

    return {
        "name": name,
        "emoji": emoji,
        "phase": round(phase, 4),
        "ageDays": round(age, 1),
        "illumination": round(illumination, 1),
        "waxing": phase < 0.5,
        "daysToFull": round(days_to_full, 1),
        "daysToNew": round(days_to_new, 1),
    }
