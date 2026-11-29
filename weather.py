"""Hourly weather from the National Weather Service (free public data, no key).

api.weather.gov needs only a User-Agent. One point near the middle of Manhattan (Central Park)
covers the whole island well enough for "bring an umbrella" decisions.
"""

from __future__ import annotations

import json
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
POINT = (40.7812, -73.9665)  # Central Park
UA = "NearNext/0.3 (independent scheduling prototype; github.com/amandapacchacommunity)"


def _get(url: str, timeout: float = 6.0) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/geo+json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.load(resp)


def _num(v):
    """NWS gives plain numbers or {'value': n} depending on the field and feature flags."""
    if isinstance(v, dict):
        v = v.get("value")
    try:
        return None if v is None else float(v)
    except (TypeError, ValueError):
        return None


def hourly() -> list[dict]:
    """Next ~7 days, one dict per hour (New York time). Empty list if the service can't be reached."""
    try:
        pts = _get(f"https://api.weather.gov/points/{POINT[0]},{POINT[1]}")
        url = pts["properties"]["forecastHourly"]
        periods = _get(url)["properties"]["periods"]
    except Exception:
        return []
    out = []
    for p in periods:
        try:
            start = datetime.fromisoformat(p["startTime"]).astimezone(NY).replace(tzinfo=None)
        except Exception:
            continue
        temp = _num(p.get("temperature"))
        if temp is not None and str(p.get("temperatureUnit", "F")).upper().startswith("C"):
            temp = temp * 9 / 5 + 32
        out.append({
            "start": start,
            "temp": None if temp is None else round(temp),
            "rain": round(_num(p.get("probabilityOfPrecipitation")) or 0),
            "humidity": None if _num(p.get("relativeHumidity")) is None else round(_num(p.get("relativeHumidity"))),
            "wind": str(p.get("windSpeed") or "")[:20],
            "sky": str(p.get("shortForecast") or "")[:60],
        })
    return out


def for_day(hours: list[dict], day) -> dict[int, dict]:
    """{hour of day: weather} for one date."""
    return {h["start"].hour: h for h in hours if h["start"].date() == day}
