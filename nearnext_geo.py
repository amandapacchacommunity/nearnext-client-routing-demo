"""NearNext places, walking times and planning helpers.

Standard library only. Nothing here talks to Streamlit, so it can be tested on its own.

- Addresses are placed with NYC Planning's free GeoSearch service (no account, no key).
- Manhattan cross streets ("E 80th & York") are placed with a street-grid model,
  because GeoSearch looks up addresses, not intersections.
- Walking time follows the Manhattan grid (along avenues, then along streets),
  which is closer to real walking than a straight line.
"""

from __future__ import annotations

import json
import math
import re
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

GEOSEARCH_URL = "https://geosearch.planninglabs.nyc/v2/search"

# --------------------------------------------------------------------------
# Manhattan street grid
# --------------------------------------------------------------------------
# The grid runs about 29° east of true north. Anchor: Fifth Ave & 59th St.
_ANCHOR = (40.7644, -73.9730)
_M_PER_DEG_LAT = 111_000.0
_M_PER_DEG_LON = 111_320.0 * math.cos(math.radians(40.78))
_ANGLE = math.radians(29.0)
_UP = (math.sin(_ANGLE), math.cos(_ANGLE))       # (east, north) uptown along avenues
_ACROSS = (math.cos(_ANGLE), -math.sin(_ANGLE))  # (east, north) east along streets
STREET_M = 80.6  # one short block between numbered streets

# Distance east (+) or west (-) of Fifth Avenue along a numbered street, in meters.
# Approximate for 14th–125th St; good to about a minute of walking.
AVENUES = {
    "east end": 1450, "york": 1300, "1st": 1080, "2nd": 820, "3rd": 560,
    "lexington": 400, "park": 270, "madison": 130, "5th": 0,
    "6th": -280, "7th": -560, "central park west": -800, "8th": -800,
    "columbus": -1080, "9th": -1080, "amsterdam": -1360, "10th": -1360,
    "broadway": -1520, "west end": -1700, "11th": -1700, "riverside": -1900, "12th": -1900,
}
_AVE_ALIASES = {
    "first": "1st", "1": "1st", "second": "2nd", "2": "2nd", "third": "3rd", "3": "3rd",
    "lex": "lexington", "fifth": "5th", "5": "5th", "sixth": "6th", "6": "6th",
    "avenue of the americas": "6th", "seventh": "7th", "7": "7th", "eighth": "8th", "8": "8th",
    "cpw": "central park west", "ninth": "9th", "9": "9th", "tenth": "10th", "10": "10th",
    "eleventh": "11th", "11": "11th", "twelfth": "12th", "12": "12th", "wea": "west end",
    "riverside dr": "riverside", "riverside drive": "riverside", "bway": "broadway",
}


def _to_local(lat: float, lon: float) -> tuple[float, float]:
    """Meters (east, north) from the anchor."""
    return ((lon - _ANCHOR[1]) * _M_PER_DEG_LON, (lat - _ANCHOR[0]) * _M_PER_DEG_LAT)


def _from_local(east: float, north: float) -> tuple[float, float]:
    return (_ANCHOR[0] + north / _M_PER_DEG_LAT, _ANCHOR[1] + east / _M_PER_DEG_LON)


def to_grid(lat: float, lon: float) -> tuple[float, float]:
    """(across, up) meters in the street-grid frame."""
    e, n = _to_local(lat, lon)
    return (e * _ACROSS[0] + n * _ACROSS[1], e * _UP[0] + n * _UP[1])


def from_grid(across: float, up: float) -> tuple[float, float]:
    e = across * _ACROSS[0] + up * _UP[0]
    n = across * _ACROSS[1] + up * _UP[1]
    return _from_local(e, n)


def grid_walk_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Walking distance in meters between two (lat, lon) points along the grid."""
    ax, ay = to_grid(*a)
    bx, by = to_grid(*b)
    return abs(ax - bx) + abs(ay - by)


def grid_path(a: tuple[float, float], b: tuple[float, float]) -> list[tuple[float, float]]:
    """A → corner → B: up/down the avenue, then across the street. Returns (lat, lon) points."""
    ax, ay = to_grid(*a)
    bx, by = to_grid(*b)
    return [a, from_grid(ax, by), b]


def _norm_avenue(text: str) -> str | None:
    t = text.lower().strip()
    t = re.sub(r"\b(avenue|ave\.?|av)\b", "", t).strip(" .")
    t = _AVE_ALIASES.get(t, t)
    return t if t in AVENUES else None


def parse_cross_street(text: str) -> tuple[int, str] | None:
    """'E 80th St & York Ave', '80th and york', 'York / 80' → (80, 'york')."""
    if not text:
        return None
    parts = re.split(r"\s*(?:&|\band\b|/|@|\bat\b|,)\s*", text.lower().strip())
    parts = [p for p in parts if p]
    if len(parts) != 2:
        return None
    street, avenue = None, None
    for p in parts:
        ave = _norm_avenue(p)
        if ave and avenue is None and not re.search(r"\b(st|street)\b", p):
            avenue = ave
            continue
        m = re.fullmatch(r"(?:e|w|east|west)?\.?\s*(\d{1,3})(?:st|nd|rd|th)?\s*(?:st\.?|street)?", p.strip())
        if m and street is None:
            street = int(m.group(1))
    if street is None or avenue is None or not (14 <= street <= 125):
        return None
    return street, avenue


def neighborhood_for_cross(street: int, avenue: str) -> str:
    east = AVENUES[avenue] >= 0
    if street >= 110 or (east and street >= 97):
        return "East Harlem" if east else "Harlem"
    if street >= 59:
        return "Upper East Side" if east else "Upper West Side"
    if street >= 34:
        return "Midtown East" if east else "Midtown West"
    return "Gramercy / Flatiron" if east else "Chelsea"


def cross_street_point(street: int, avenue: str) -> tuple[float, float]:
    up = (street - 59) * STREET_M
    return from_grid(AVENUES[avenue], up)


# --------------------------------------------------------------------------
# Geocoding
# --------------------------------------------------------------------------
@dataclass
class Place:
    lat: float
    lon: float
    label: str
    neighborhood: str = ""
    approximate: bool = False   # True for cross streets placed by the grid model


ZIP_NEIGHBORHOODS = {
    "10021": "Upper East Side", "10028": "Upper East Side", "10065": "Upper East Side",
    "10075": "Upper East Side", "10128": "Upper East Side", "10029": "East Harlem",
    "10035": "East Harlem", "10023": "Upper West Side", "10024": "Upper West Side",
    "10025": "Upper West Side", "10069": "Upper West Side", "10019": "Midtown West",
    "10022": "Midtown East", "10017": "Midtown East", "10016": "Murray Hill",
    "10010": "Gramercy", "10003": "East Village", "10009": "East Village",
    "10011": "Chelsea", "10001": "Chelsea", "10014": "West Village", "10012": "SoHo",
    "10013": "Tribeca", "10002": "Lower East Side", "10026": "Harlem", "10027": "Harlem",
    "10030": "Harlem", "10037": "Harlem", "10039": "Harlem",
}


_BOROUGHS = {"brooklyn": "Brooklyn", "queens": "Queens", "bronx": "Bronx", "the bronx": "Bronx",
             "staten island": "Staten Island", "manhattan": "Manhattan"}
# Where the street part of a comma-less address ends: a city/borough name, "NY", or a ZIP.
# "New York Ave" and the like are streets, so a street word right after the name doesn't count.
_CITY_TAIL = re.compile(
    r"\s+(?:(?:new york(?: city)?|nyc|manhattan|brooklyn|queens|(?:the )?bronx|staten island)"
    r"(?!\s+(?:ave|avenue|av|st|street|blvd|boulevard|pl|place|rd|road|ter|terrace)\b)|ny\b|\d{5}\b).*$",
    re.I)


def clean_address(address: str) -> str:
    """Street + borough/ZIP in the form GeoSearch reads best. Apartment and unit parts are dropped.

    Handles addresses typed with or without commas ("222 E 79th St New York NY 10075"), and keeps
    Brooklyn, Queens, the Bronx and Staten Island instead of assuming Manhattan.
    """
    if not address:
        return ""
    address = re.sub(r"\s+", " ", str(address)).strip()
    parts = [p.strip() for p in address.split(",") if p.strip()]
    if not parts:
        return ""
    if len(parts) > 1:
        street, rest = parts[0], ", ".join(parts[1:])
    else:
        m = _CITY_TAIL.search(parts[0])
        street, rest = (parts[0][:m.start()], parts[0][m.start():]) if m else (parts[0], "")
    street = re.sub(r"\s*(#\s*\S+|\b(apt|unit|suite|ste|fl|floor)\b\.?\s*\S+)", "", street, flags=re.I).strip()
    if not street:
        return ""
    borough = next((name for key, name in _BOROUGHS.items() if re.search(rf"\b{key}\b", rest, re.I)), "")
    zip_match = re.search(r"\b\d{5}\b", address)
    if zip_match:
        return f"{street}, {borough or 'New York'}, NY {zip_match.group(0)}"
    return f"{street}, {borough or 'Manhattan'}, New York, NY"


class LookupUnavailable(Exception):
    """GeoSearch couldn't be reached (offline, timeout). Not the same as 'address not found'."""


def geosearch(text: str, timeout: float = 5.0) -> Place | None:
    """Look up an NYC address with NYC Planning GeoSearch.

    Returns None if the address isn't found; raises LookupUnavailable if the service can't be reached.
    """
    query = clean_address(text)
    if not query:
        return None
    url = GEOSEARCH_URL + "?" + urllib.parse.urlencode({"text": query, "size": 1})
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "NearNext/0.2"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.load(resp)
    except Exception as exc:
        raise LookupUnavailable(str(exc)) from exc
    feats = data.get("features") or []
    if not feats:
        return None
    f = feats[0]
    lon, lat = f["geometry"]["coordinates"][:2]
    props = f.get("properties", {})
    hood = props.get("neighbourhood") or props.get("neighborhood") or ""
    if not hood:
        z = props.get("postalcode") or ""
        hood = ZIP_NEIGHBORHOODS.get(str(z), "")
    return Place(lat=float(lat), lon=float(lon), label=props.get("label") or query, neighborhood=hood)


def locate(text: str, lookup=None) -> Place | None:
    """Cross street → grid model; anything else → address lookup."""
    if not text or not str(text).strip():
        return None
    cs = parse_cross_street(str(text))
    if cs:
        street, avenue = cs
        lat, lon = cross_street_point(street, avenue)
        side = "E" if AVENUES[avenue] > 0 else ("W" if AVENUES[avenue] < 0 else "")
        ave_label = avenue.title() if not avenue[0].isdigit() else avenue
        suffix = "th" if 10 <= street % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(street % 10, "th")
        return Place(lat, lon, f"{side} {street}{suffix} St & {ave_label} Ave".strip(),
                     neighborhood=neighborhood_for_cross(street, avenue), approximate=True)
    return (lookup or geosearch)(str(text))


def neighborhood_from_zip(address: str) -> str:
    m = re.search(r"\b\d{5}\b", str(address or ""))
    return ZIP_NEIGHBORHOODS.get(m.group(0), "") if m else ""


# --------------------------------------------------------------------------
# Walking
# --------------------------------------------------------------------------
PACES = {"Relaxed": 70.0, "Steady": 80.0, "Brisk": 90.0}  # meters per minute
DOOR_MIN = 3  # building entrances and elevators
UNKNOWN_WALK_MIN = 15  # used when a stop has no address


def walk_minutes(a: tuple[float, float] | None, b: tuple[float, float] | None,
                 pace: float = PACES["Steady"]) -> tuple[int, bool]:
    """(minutes, known). Unknown if either end has no location."""
    if a is None or b is None:
        return UNKNOWN_WALK_MIN, False
    m = grid_walk_m(a, b)
    if m < 40:
        return 0, True
    return int(math.ceil(m / pace)) + DOOR_MIN, True


def miles(a, b) -> float:
    return grid_walk_m(a, b) / 1609.34


# --------------------------------------------------------------------------
# Flexibility & loyalty
# --------------------------------------------------------------------------
FLEX_OPTIONS = ["Fixed", "±15 min", "±30 min", "±60 min"]
FLEX_MIN = {"Fixed": 0, "±15 min": 15, "±30 min": 30, "±60 min": 60}


def flex_minutes(value) -> int:
    return FLEX_MIN.get(str(value), 0)


def loyalty_table(rows: list[dict]) -> dict[str, dict]:
    """How consistently each client books. rows need Client and Date (date or ISO string)."""
    by_client: dict[str, list[date]] = {}
    for r in rows:
        name = str(r.get("Client") or "").strip()
        d = r.get("Date")
        if not name or d is None or (isinstance(d, float) and math.isnan(d)):
            continue
        if isinstance(d, str):
            try:
                d = date.fromisoformat(d[:10])
            except ValueError:
                continue
        if isinstance(d, datetime):
            d = d.date()
        if not isinstance(d, date):
            continue
        by_client.setdefault(name, []).append(d)
    out = {}
    for name, dates in by_client.items():
        weeks = {d.isocalendar()[:2] for d in dates}
        first, last = min(dates), max(dates)
        span_weeks = max(1, (last - first).days // 7 + 1)
        consistency = min(1.0, len(weeks) / span_weeks)
        visits = len(dates)
        if len(weeks) >= 4 and consistency >= 0.6:
            tier = "Steady"
        elif len(weeks) >= 2 or visits >= 5:
            tier = "Regular"
        else:
            tier = "Occasional"
        out[name] = {"Client": name, "Visits": visits, "Weeks booked": len(weeks),
                     "Consistency": round(consistency * 100), "First": first, "Last": last,
                     "Loyalty": tier}
    return out


# --------------------------------------------------------------------------
# Day plan and inquiry fit
# --------------------------------------------------------------------------
@dataclass
class Stop:
    client: str
    start: datetime
    end: datetime
    point: tuple[float, float] | None = None
    flex: int = 0
    is_anchor: bool = False
    meta: dict = field(default_factory=dict)


def parse_start(day: date, hhmm) -> datetime | None:
    try:
        h, m = (int(x) for x in str(hhmm).strip().split(":")[:2])
        return datetime.combine(day, datetime.min.time()).replace(hour=h, minute=m)
    except Exception:
        return None


def legs(points: list[tuple[float, float] | None], pace: float) -> list[tuple[int, bool, float | None]]:
    """For consecutive points: (walk minutes, known, miles or None)."""
    out = []
    for a, b in zip(points, points[1:]):
        mins, known = walk_minutes(a, b, pace)
        out.append((mins, known, miles(a, b) if known else None))
    return out


def find_fits(stops: list[Stop], new_point: tuple[float, float], duration: int,
              window_start: datetime, window_end: datetime, origin: tuple[float, float] | None,
              pace: float) -> list[dict]:
    """Where could a new visit at new_point go on this day?

    Each gap between two stops (plus start/end of the working window) is checked.
    Walking there and on to the next stop is counted. If it doesn't fit as-is, we check
    whether the flexibility on the neighboring visits would make room.
    Steady clients are protected: their visits are never suggested to move.
    """
    timeline = sorted(stops, key=lambda s: s.start)
    head = Stop("Start of day", window_start, window_start, origin, 0, True)
    tail = Stop("End of day", window_end, window_end, None, 0, True)
    seq = [head] + timeline + [tail]
    results = []

    def room_earlier(i: int) -> int:
        """How far stop seq[i] can move earlier without crowding the stop before it."""
        s_, prev = seq[i], seq[i - 1]
        if s_.is_anchor or i == 0 or s_.meta.get("loyalty") == "Steady":
            return 0
        walk_in = 0 if prev.is_anchor and prev.point is None else walk_minutes(prev.point, s_.point, pace)[0]
        spare = int((s_.start - (prev.end + timedelta(minutes=walk_in))).total_seconds() // 60)
        return max(0, min(s_.flex, spare))

    def room_later(i: int) -> int:
        """How far stop seq[i] can move later without making you late for the next one."""
        s_, nxt = seq[i], seq[i + 1]
        if s_.is_anchor or s_.meta.get("loyalty") == "Steady":
            return 0
        walk_out = 0 if nxt.is_anchor else walk_minutes(s_.point, nxt.point, pace)[0]
        spare = int(((nxt.start - timedelta(minutes=walk_out)) - s_.end).total_seconds() // 60)
        return max(0, min(s_.flex, spare))

    for idx, (a, b) in enumerate(zip(seq, seq[1:])):
        if b.start <= window_start or a.end >= window_end:
            continue
        to_new, k1 = walk_minutes(a.point, new_point, pace) if not (a.is_anchor and a.point is None) else (0, True)
        to_next, k2 = walk_minutes(new_point, b.point, pace) if not b.is_anchor else (0, True)
        direct, k3 = (walk_minutes(a.point, b.point, pace)
                      if not (a.is_anchor or b.is_anchor) else (0, True))
        earliest = max(a.end + timedelta(minutes=to_new), window_start)
        latest_end = min(b.start - timedelta(minutes=to_next), window_end)
        slack = int((latest_end - earliest).total_seconds() // 60) - duration
        detour = max(0, to_new + to_next - direct) if not (a.is_anchor or b.is_anchor) else to_new + to_next
        base = {"after": a.client, "before": b.client, "after_end": a.end, "before_start": b.start,
                "walk_in": to_new, "walk_out": to_next, "detour": detour,
                "estimate": not (k1 and k2 and k3), "after_meta": a.meta, "before_meta": b.meta}
        if slack >= 0:
            results.append({**base, "status": "fits", "earliest": earliest,
                            "latest": latest_end - timedelta(minutes=duration), "shift": []})
            continue
        need = -slack
        can_a = room_earlier(idx)
        can_b = room_later(idx + 1)
        if can_a + can_b >= need and need <= 90:
            use_a = min(can_a, need)
            use_b = need - use_a
            shift = []
            if use_a:
                shift.append((a.client, -use_a, a.meta))
            if use_b:
                shift.append((b.client, use_b, b.meta))
            new_start = earliest - timedelta(minutes=use_a)
            results.append({**base, "status": "flex", "earliest": new_start,
                            "latest": new_start, "shift": shift})
    order = {"fits": 0, "flex": 1}
    results.sort(key=lambda r: (order[r["status"]], r["detour"], r["earliest"]))
    return results


# --------------------------------------------------------------------------
# Live "now": where you are in the day
# --------------------------------------------------------------------------
def _fmt_clock(dt: datetime) -> str:
    return dt.strftime("%I:%M %p").lstrip("0")


def _dur(mins: float) -> str:
    m = max(0, int(round(mins)))
    h, r = divmod(m, 60)
    return (f"{h} hr {r} min" if r else f"{h} hr") if h else f"{r} min"


def point_along(a: tuple[float, float], b: tuple[float, float], frac: float) -> tuple[float, float]:
    """A point part-way along the grid walk from a to b (up the avenue, then across)."""
    ax, ay = to_grid(*a)
    bx, by = to_grid(*b)
    d1, d2 = abs(by - ay), abs(bx - ax)
    total = d1 + d2
    if total == 0:
        return a
    r = max(0.0, min(1.0, frac)) * total
    if r <= d1:
        return from_grid(ax, ay + (by - ay) * (r / d1 if d1 else 0))
    return from_grid(ax + (bx - ax) * ((r - d1) / d2 if d2 else 0), by)


def now_state(items: list[dict], now: datetime, pace: float) -> dict:
    """items: start-of-day (kind 'start', no times) then visits with start/end datetimes,
    point, name. Returns where you are, a state per item, and the words for the "now" card."""
    stops = [i for i, it in enumerate(items) if it["kind"] == "stop" and it.get("start")]
    has_start = bool(items) and items[0]["kind"] == "start"
    states = ["later"] * len(items)
    if not stops:
        return {"states": states, "walker": None, "kicker": "", "title": "", "detail": "", "pct": 0}

    def walk(a, b):
        return walk_minutes(items[a]["point"], items[b]["point"], pace)[0]

    # Visits sorted by time are already in order; build the chain of moves.
    chain = ([0] if has_start else []) + stops
    phase, at, leg, frac = "done", chain[-1], None, 0.0
    depart_first = None
    for n, idx in enumerate(chain):
        it = items[idx]
        if it["kind"] == "stop" and it["end"] and now < it["end"] and now >= it["start"]:
            phase, at = "visit", idx
            break
        if n + 1 < len(chain):
            nxt = chain[n + 1]
            mins = walk(idx, nxt)
            depart = items[nxt]["start"] - timedelta(minutes=mins)
            if n == 0:
                depart_first = depart
            free_from = it["end"] if it["kind"] == "stop" else None
            if now < depart:
                if it["kind"] == "start" or (free_from and now >= free_from):
                    phase, at = ("home" if it["kind"] == "start" else "free"), idx
                else:
                    phase, at = "before", idx
                break
            if now < items[nxt]["start"]:
                phase, leg, at = "walk", (idx, nxt), idx
                frac = (now - depart).total_seconds() / 60 / max(1, mins)
                break
        elif it["kind"] == "stop" and now < it["start"]:
            phase, at = "before", idx
            break

    if not has_start and phase == "before" and at == chain[0]:
        phase = "early"

    next_idx = next((i for i in stops if items[i]["start"] > now), None)
    for i, it in enumerate(items):
        if it["kind"] == "start":
            states[i] = "done" if (depart_first and now >= depart_first) or phase not in ("home", "early") else "now"
        elif it["end"] and it["end"] <= now:
            states[i] = "done"
        elif phase in ("visit", "free") and at == i:
            states[i] = "now"
        elif i == next_idx:
            states[i] = "next"
    if phase == "early" and has_start:
        states[0] = "now"

    walker = None
    if phase == "walk":
        a, b = leg
        if items[a]["point"] and items[b]["point"]:
            walker = point_along(items[a]["point"], items[b]["point"], frac)
    elif phase in ("visit", "free", "home", "done") and items[at].get("point"):
        walker = items[at]["point"]

    nm = lambda i: items[i]["name"]
    if phase == "walk":
        a, b = leg
        left = max(1, int((items[b]["start"] - now).total_seconds() // 60) + 1)
        mi = miles(items[a]["point"], items[b]["point"]) if items[a]["point"] and items[b]["point"] else None
        card = (f"Walking · {left} min left", f"On your way to {nm(b)}",
                f"Arrive {_fmt_clock(items[b]['start'])}" + (f" · {mi:.1f} mi on foot" if mi else ""), frac * 100)
    elif phase == "visit":
        it = items[at]
        n = chain.index(at)
        after = (f" · then {walk(at, chain[n + 1])} min to {nm(chain[n + 1])}" if n + 1 < len(chain)
                 else " · last visit today")
        pct = (now - it["start"]).total_seconds() / max(60, (it["end"] - it["start"]).total_seconds()) * 100
        card = ("With client", nm(at), f"Until {_fmt_clock(it['end'])}{after}", pct)
    elif phase in ("free", "home"):
        n = chain.index(at)
        nxt = chain[n + 1]
        depart = items[nxt]["start"] - timedelta(minutes=walk(at, nxt))
        if phase == "home":
            card = ("Starting point", "At your starting point",
                    f"Leave by {_fmt_clock(depart)} for {nm(nxt)}", 0)
        else:
            free_from = items[at]["end"]
            span = max(1, (depart - free_from).total_seconds())
            card = (f"Open window · {_dur((depart - now).total_seconds() / 60)}", f"Free time near {nm(at)}",
                    f"Leave by {_fmt_clock(depart)} for {nm(nxt)} · room for a nearby inquiry",
                    (now - free_from).total_seconds() / span * 100)
    elif phase in ("early", "before"):
        target = next_idx if next_idx is not None else at
        card = ("Up next", f"{nm(target)} at {_fmt_clock(items[target]['start'])}",
                f"In {_dur((items[target]['start'] - now).total_seconds() / 60)}", 0)
    else:
        total_walk = sum(walk(a, b) for a, b in zip(chain, chain[1:]))
        card = ("Day complete", f"{len(stops)} visit{'s' if len(stops) != 1 else ''} done",
                f"About {_dur(total_walk)} of walking today", 100)
    kicker, title, detail, pct = card
    return {"phase": phase, "states": states, "walker": walker, "kicker": kicker.upper(),
            "title": title, "detail": detail, "pct": max(0, min(100, round(pct)))}


# --------------------------------------------------------------------------
# Privacy: describe a place by its block, never its address
# --------------------------------------------------------------------------
_BLOCK_AVES = sorted({off: name for name, off in [
    ("East End Ave", 1450), ("York Ave", 1300), ("1st Ave", 1080), ("2nd Ave", 820), ("3rd Ave", 560),
    ("Lexington Ave", 400), ("Park Ave", 270), ("Madison Ave", 130), ("5th Ave", 0),
    ("Central Park West", -800), ("Columbus Ave", -1080), ("Amsterdam Ave", -1360),
    ("Broadway", -1520), ("West End Ave", -1700), ("Riverside Dr", -1900)]}.items())


def _ordinal(n: int) -> str:
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def block_description(lat: float, lon: float) -> tuple[str, tuple[float, float]]:
    """'on E 87th St between 1st & 2nd Ave' or 'on 1st Ave between 87th & 88th St',
    plus the middle of that block (so a shared map never shows the exact building)."""
    across, up = to_grid(lat, lon)
    n = up / STREET_M + 59
    offs = [o for o, _ in _BLOCK_AVES]
    names = dict(_BLOCK_AVES)
    east = across >= 0
    side = "E" if east else "W"
    nearest_ave = min(offs, key=lambda o: abs(o - across))
    d_ave = abs(nearest_ave - across)
    d_street = abs(n - round(n)) * STREET_M
    if not (14 <= n <= 125) or across > 1700 or across < -2100:
        lat2, lon2 = from_grid(round(across / 200) * 200, round(up / 160) * 160)
        return "nearby", (lat2, lon2)
    if d_ave < d_street:
        lo = math.floor(n)
        lo = max(lo, 1)
        mid = from_grid(nearest_ave, ((lo + 0.5) - 59) * STREET_M)
        return f"on {names[nearest_ave]} between {_ordinal(lo)} & {_ordinal(lo + 1)} St", mid
    street = int(round(n))
    west_of = max([o for o in offs if o <= across] or [offs[0]])
    east_of = min([o for o in offs if o > across] or [offs[-1]])
    if west_of == east_of:
        return f"on {side} {_ordinal(street)} St", from_grid(across, (street - 59) * STREET_M)
    a, b = (names[east_of], names[west_of]) if east else (names[west_of], names[east_of])
    short = lambda x: x.replace(" Ave", "")
    label = f"on {side} {_ordinal(street)} St between {short(a)} & {short(b)}" + (
        " Ave" if a.endswith("Ave") and b.endswith("Ave") else "")
    mid = from_grid((west_of + east_of) / 2, (street - 59) * STREET_M)
    return label, mid


# House numbers on numbered streets → which avenues the building sits between.
_EAST_BLOCKS = [(1, "5th", "Madison"), (50, "Madison", "Park"), (100, "Park", "Lexington"),
                (140, "Lexington", "3rd"), (200, "3rd", "2nd"), (300, "2nd", "1st"),
                (400, "1st", "York"), (500, "York", "East End")]
_WEST_BLOCKS_UPPER = [(1, "Central Park West", "Columbus"), (100, "Columbus", "Amsterdam"),
                      (200, "Amsterdam", "West End"), (300, "West End", "Riverside")]
# Avenue house numbers → cross street: drop the last digit, halve, add the key.
_AVE_KEYS = {"1st": 3, "2nd": 3, "3rd": 10, "lexington": 22, "madison": 26, "park": 35, "york": 4,
             "east end": 79, "amsterdam": 60, "columbus": 60, "west end": 60}


def block_from_address(address: str) -> tuple[int, str, str, str] | None:
    """Parse a Manhattan address into a block: (street, side, avenue A, avenue B) for a street
    address, or (street, 'AVE', avenue, '') for an avenue address meaning 'between street & street+1'."""
    if not address:
        return None
    first = str(address).split(",")[0].strip()
    first = re.sub(r"\s*(#\s*\S+|\b(apt|unit|suite|ste|fl|floor)\.?\s*\S+)\s*$", "", first, flags=re.I).strip()
    m = re.match(r"^(\d+)(?:-\d+)?\s+(e|w|east|west)\.?\s+(\d{1,3})(?:st|nd|rd|th)?(?:\s+(?:st|street)\b\.?)?\s*$", first, re.I)
    if m:
        num, side, street = int(m.group(1)), m.group(2)[0].upper(), int(m.group(3))
        table = _EAST_BLOCKS if side == "E" else (_WEST_BLOCKS_UPPER if street >= 59 else None)
        if not table:
            return None
        row = max((r for r in table if num >= r[0]), key=lambda r: r[0])
        return street, side, row[1], row[2]
    m = re.match(r"^(\d+)\s+(.+?)\s+(ave|avenue|av)\.?$", first, re.I)
    if m:
        ave = _norm_avenue(m.group(2) + " ave")
        key = _AVE_KEYS.get(ave or "")
        if key is None:
            return None
        street = (int(m.group(1)) // 10) // 2 + key
        if 14 <= street <= 130:
            return street, "AVE", ave, ""
    return None


def _ave_title(a: str) -> str:
    return {"lexington": "Lexington", "york": "York", "park": "Park", "madison": "Madison",
            "east end": "East End", "amsterdam": "Amsterdam", "columbus": "Columbus",
            "west end": "West End", "central park west": "Central Park West"}.get(a, a)


def describe_block(address: str, point: tuple[float, float] | None) -> tuple[str, tuple[float, float] | None]:
    """Block-level wording for clients, plus the block's middle for a privacy-safe map dot."""
    cs = parse_cross_street(address or "")
    if cs:
        street, ave = cs
        side = "E" if AVENUES[ave] > 0 else ("W" if AVENUES[ave] < 0 else "")
        return (f"near {side} {_ordinal(street)} St & {_ave_title(ave)}"
                f"{'' if ave == 'central park west' else ' Ave'}".replace("  ", " "),
                cross_street_point(street, ave))
    b = block_from_address(address or "")
    if b:
        street, side, a, c = b
        if side == "AVE":
            label = f"on {_ave_title(a)}{'' if a == 'central park west' else ' Ave'} between {_ordinal(street)} & {_ordinal(street + 1)} St"
            return label, from_grid(AVENUES[a], (street + 0.5 - 59) * STREET_M)
        na, nc = _norm_avenue(a + " ave") or a.lower(), _norm_avenue(c + " ave") or c.lower()
        if na in AVENUES and nc in AVENUES:
            mid = from_grid((AVENUES[na] + AVENUES[nc]) / 2, (street - 59) * STREET_M)
        else:
            mid = point
        full = lambda x: {"Central Park West": "Central Park West", "Riverside": "Riverside Dr"}.get(
            x, _ave_title(x.lower()) + " Ave")
        fa, fc = full(a), full(c)
        if fa.endswith(" Ave") and fc.endswith(" Ave"):
            between = f"{fa[:-4]} & {fc}"
        else:
            between = f"{fa} & {fc}"
        return f"on {side} {_ordinal(street)} St between {between}", mid
    if point:
        label, mid = block_description(*point)
        if label == "nearby":
            hood = neighborhood_from_zip(address)
            label = _in_hood(hood) if hood else "nearby"
        return label, mid
    hood = neighborhood_from_zip(address)
    return (_in_hood(hood) if hood else "location shared on request"), None


def _in_hood(hood: str) -> str:
    the = hood.startswith(("Upper ", "Lower ", "West Village", "East Village"))
    return f"in {'the ' if the else ''}{hood}"
