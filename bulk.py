"""Adding appointments in bulk: repeats, a paste-in table, and calendar (.ics) files.

Pure Python + pandas, no Streamlit, so it can be tested on its own.
"""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pandas as pd

import nearnext_geo as geo

NY = ZoneInfo("America/New_York")
COLUMNS = ["Client", "Date", "Start", "Duration (min)", "Address", "Neighborhood", "Notes", "Flexibility"]
REPEAT_OPTIONS = ["Does not repeat", "Every day", "Weekdays (Mon–Fri)", "Every week", "Every 2 weeks"]
MAX_REPEATS = 120


# --------------------------------------------------------------------------
# Repeating visits
# --------------------------------------------------------------------------
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def repeat_dates(first: date, rule: str, until: date | None, days=None) -> list[date]:
    """Dates for a repeating visit from `first` through `until`, never more than MAX_REPEATS.

    days: weekdays for weekly repeats, as names ("Tue") or numbers (Mon=0). For "Every week" and
    "Every 2 weeks" the visit lands on each chosen day; with none chosen, on the start date's day.
    "Every 2 weeks" counts weeks from the week of the start date.
    """
    if rule == "Does not repeat" or until is None or until < first:
        return [first]
    chosen = sorted({WEEKDAYS.index(d) if isinstance(d, str) else int(d) for d in (days or [])
                     if (isinstance(d, str) and d in WEEKDAYS) or isinstance(d, int)})
    week_zero = first - timedelta(days=first.weekday())
    out, d = [], first
    while d <= until and len(out) < MAX_REPEATS:
        if rule == "Every day":
            ok = True
        elif rule == "Weekdays (Mon–Fri)":
            ok = d.weekday() < 5
        elif rule in ("Every week", "Every 2 weeks"):
            on_day = d.weekday() in (chosen or [first.weekday()])
            on_week = rule == "Every week" or ((d - week_zero).days // 7) % 2 == 0
            ok = on_day and on_week
        else:
            return [first]
        if ok:
            out.append(d)
        d += timedelta(days=1)
    return out or [first]


# --------------------------------------------------------------------------
# Cleaning typed or pasted rows
# --------------------------------------------------------------------------
def parse_time(value) -> str | None:
    """'9:30', '9:30 AM', '930am', '13:00', '1pm' → 'HH:MM' (24-hour). None if unreadable."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if hasattr(value, "strftime") and not isinstance(value, (date, datetime)) or isinstance(value, datetime):
        return value.strftime("%H:%M")
    s = str(value).strip().lower().replace(".", "")
    m = re.fullmatch(r"(\d{1,2})(?::?(\d{2}))?\s*(am|pm|a|p)?", s)
    if not m:
        return None
    h, mins, ap = int(m.group(1)), int(m.group(2) or 0), m.group(3)
    if ap:
        if not 1 <= h <= 12:
            return None
        h = (h % 12) + (12 if ap.startswith("p") else 0)
    if not (0 <= h <= 23 and 0 <= mins <= 59):
        return None
    return f"{h:02d}:{mins:02d}"


def parse_date(value) -> date | None:
    if value is None or (isinstance(value, float) and pd.isna(value)) or str(value).strip() == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return pd.to_datetime(str(value).strip()).date()
    except Exception:
        return None


def clean_rows(table: pd.DataFrame, flex_options) -> tuple[pd.DataFrame, list[str]]:
    """Validate rows from the paste-in table. Returns (good rows, problems by row number).
    Fully blank rows are skipped silently."""
    good, problems = [], []
    for n, (_, r) in enumerate(table.iterrows(), start=1):
        vals = {c: r.get(c) for c in COLUMNS}
        text = lambda c: "" if vals[c] is None or (isinstance(vals[c], float) and pd.isna(vals[c])) else str(vals[c]).strip()
        if not any(text(c) for c in ("Client", "Date", "Start", "Address")):
            continue
        client, addr = text("Client"), text("Address")
        d, t = parse_date(vals["Date"]), parse_time(vals["Start"])
        missing = [name for name, ok in (("client", client), ("date", d), ("start time", t)) if not ok]
        if missing:
            problems.append(f"Row {n}: needs a {', '.join(missing)}" +
                            (" (times like 9:30 AM or 13:30)" if "start time" in missing and text("Start") else ""))
            continue
        try:
            mins = int(float(text("Duration (min)") or 60))
        except ValueError:
            mins = 60
        mins = max(5, min(720, mins))
        hood = text("Neighborhood") or geo.neighborhood_from_zip(addr)
        flex = text("Flexibility")
        good.append({"Client": client, "Date": d.isoformat(), "Start": t, "Duration (min)": mins,
                     "Address": addr, "Neighborhood": hood, "Notes": text("Notes"),
                     "Flexibility": flex if flex in flex_options else "Fixed"})
    return pd.DataFrame(good, columns=COLUMNS), problems


def blank_table(rows: int = 5) -> pd.DataFrame:
    return pd.DataFrame({
        "Client": [""] * rows, "Date": [None] * rows, "Start": [""] * rows,
        "Duration (min)": [60] * rows, "Address": [""] * rows, "Neighborhood": [""] * rows,
        "Notes": [""] * rows, "Flexibility": ["Fixed"] * rows,
    })


# --------------------------------------------------------------------------
# Calendar files (.ics) from Google Calendar, Apple Calendar, Outlook and booking platforms
# --------------------------------------------------------------------------
def _ics_when(raw_key: str, value: str) -> datetime | None:
    value = value.strip()
    try:
        if value.endswith("Z"):
            return datetime.strptime(value, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc).astimezone(NY)
        if "T" in value:
            tz = NY
            m = re.search(r"TZID=([^;:]+)", raw_key)
            if m:
                try:
                    tz = ZoneInfo(m.group(1))
                except Exception:
                    tz = NY
            return datetime.strptime(value[:15], "%Y%m%dT%H%M%S").replace(tzinfo=tz).astimezone(NY)
    except ValueError:
        return None
    return None  # all-day events are not visits


def _unescape(s: str) -> str:
    return s.replace("\\,", ",").replace("\\;", ";").replace("\\n", " ").replace("\\N", " ").strip()


def ics_to_rows(text: str, today: date, horizon_days: int = 120) -> pd.DataFrame:
    """Each timed event becomes a visit. Weekly/daily repeats are expanded up to `horizon_days` ahead.
    Titles in 'Name: Service' form (common in booking platforms) become Client = Name, Notes = Service."""
    text = re.sub(r"\r?\n[ \t]", "", text)
    limit = datetime.combine(today + timedelta(days=horizon_days), datetime.max.time()).replace(tzinfo=NY)
    rows = []
    for block in text.split("BEGIN:VEVENT")[1:]:
        f = {}
        for line in block.split("END:VEVENT")[0].splitlines():
            if ":" not in line:
                continue
            k, v = line.split(":", 1)
            name = k.split(";")[0].upper()
            if name.startswith("X-") or name in f:
                continue
            f[name] = (k, v)
        if f.get("STATUS", ("", ""))[1].strip().upper() == "CANCELLED":
            continue
        s = _ics_when(*f["DTSTART"]) if "DTSTART" in f else None
        if not s:
            continue
        e = _ics_when(*f["DTEND"]) if "DTEND" in f else None
        mins = int((e - s).total_seconds() // 60) if e else 60
        title = _unescape(f.get("SUMMARY", ("", "Visit"))[1]) or "Visit"
        client, _, service = title.partition(": ")
        addr = _unescape(f.get("LOCATION", ("", ""))[1])
        addr = re.sub(r",\s*(US|USA|United States)$", "", addr)
        starts = [s]
        rr = f.get("RRULE", ("", ""))[1].upper()
        freq = re.search(r"FREQ=(DAILY|WEEKLY)", rr)
        if freq:
            interval = int((re.search(r"INTERVAL=(\d+)", rr) or [None, 1])[1])
            step = timedelta(days=(7 if freq.group(1) == "WEEKLY" else 1) * interval)
            until_m = re.search(r"UNTIL=(\d{8}(T\d{6}Z?)?)", rr)
            until = limit
            if until_m:
                u = _ics_when("", until_m.group(1) if "T" in until_m.group(1) else until_m.group(1) + "T235959")
                until = min(limit, u) if u else limit
            count_m = re.search(r"COUNT=(\d+)", rr)
            count = int(count_m.group(1)) if count_m else MAX_REPEATS
            nxt = s + step
            while nxt <= until and len(starts) < min(count, MAX_REPEATS):
                starts.append(nxt)
                nxt += step
        for st_ in starts:
            rows.append({"Client": client.strip() or "Visit", "Date": st_.date().isoformat(),
                         "Start": st_.strftime("%H:%M"), "Duration (min)": max(5, min(720, mins)),
                         "Address": addr, "Neighborhood": geo.neighborhood_from_zip(addr),
                         "Notes": service.strip(), "Flexibility": "Fixed"})
    df = pd.DataFrame(rows, columns=COLUMNS)
    return df.sort_values(["Date", "Start"]).reset_index(drop=True) if not df.empty else df
