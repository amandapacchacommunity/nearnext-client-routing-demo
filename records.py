"""Keeping the appointment list tidy: clean imports, remembered clients, finding and changing visits.

Pure Python + pandas, no Streamlit, so it can be tested on its own (see test_records.py).
"""

from __future__ import annotations

from datetime import date, timedelta

import pandas as pd

import bulk
import nearnext_geo as geo

COLUMNS = bulk.COLUMNS  # Client, Date, Start, Duration (min), Address, Neighborhood, Notes, Flexibility
TEXT_COLUMNS = ["Client", "Address", "Neighborhood", "Notes"]
# Fields that can be changed on a visit, in the order the edit form shows them.
EDITABLE = ["Client", "Date", "Start", "Duration (min)", "Address", "Neighborhood", "Notes", "Flexibility"]
# Changing "this and later visits" never moves a whole series to one date.
SERIES_FIELDS = [f for f in EDITABLE if f != "Date"]
SCOPES = ["This visit only", "This and later visits for this client"]


def _text(v) -> str:
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return ""
    s = str(v).strip()
    return "" if s.lower() in {"nan", "none", "<na>", "nat"} else s


# --------------------------------------------------------------------------
# Clean rows from any source (CSV, calendar, form, table)
# --------------------------------------------------------------------------
def normalize(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Every row in the same shape: Date 'YYYY-MM-DD', Start 'HH:MM' (24-hour), whole-minute durations,
    text without NaN, a known Flexibility. Accepts '9:30 AM', '1pm', '12/5/2026' and the like.

    Rows whose date or start time can't be read are kept out and reported, instead of vanishing
    from the map later. Returns (clean rows, problems).
    """
    df = df.copy()
    for c in COLUMNS:
        if c not in df.columns:
            df[c] = "" if c != "Duration (min)" else 60
    good, problems = [], []
    for n, (_, r) in enumerate(df.iterrows(), start=1):
        d, t = bulk.parse_date(r["Date"]), bulk.parse_time(r["Start"])
        client = _text(r["Client"])
        if not client and not d and not t:
            continue  # a blank line
        if not (d and t):
            what = " and ".join(x for x, ok in (("date", d), ("start time", t)) if not ok)
            problems.append(f"Row {n} ({client or 'no name'}): couldn't read the {what}")
            continue
        try:
            mins = int(float(r["Duration (min)"]))
        except (TypeError, ValueError):
            mins = 60
        row = {c: _text(r[c]) for c in TEXT_COLUMNS}
        row["Client"] = client or "Visit"
        if not row["Neighborhood"]:
            row["Neighborhood"] = geo.neighborhood_from_zip(row["Address"])
        flex = _text(r["Flexibility"])
        row.update({"Date": d.isoformat(), "Start": t, "Duration (min)": max(5, min(720, mins)),
                    "Flexibility": flex if flex in geo.FLEX_OPTIONS else "Fixed"})
        good.append(row)
    return pd.DataFrame(good, columns=COLUMNS), problems


def combine(existing: pd.DataFrame, incoming: pd.DataFrame) -> pd.DataFrame:
    """Add rows, skipping exact repeats (same client, day, time, length and address)."""
    both = pd.concat([existing[COLUMNS] if not existing.empty else existing, incoming[COLUMNS]],
                     ignore_index=True)
    return both.drop_duplicates(subset=["Client", "Date", "Start", "Duration (min)", "Address"]) \
               .reset_index(drop=True)


def sort_key(start) -> str:
    """'9:00' and '13:30' sort as times, not as text."""
    return bulk.parse_time(start) or "99:99"


# --------------------------------------------------------------------------
# Remembered clients
# --------------------------------------------------------------------------
def client_book(df: pd.DataFrame) -> dict[str, dict]:
    """Each client's usual details, from their most recent visits: the latest non-blank value per field.

    {name: {"Address", "Neighborhood", "Duration (min)", "Flexibility", "Notes", "Start", "Visits"}}
    """
    if df is None or df.empty:
        return {}
    fields = ("Address", "Neighborhood", "Notes", "Flexibility", "Start", "Duration (min)")
    rows = pd.DataFrame({c: df[c].map(_text) for c in ("Client",) + fields})
    rows = rows[rows["Client"] != ""]
    if rows.empty:
        return {}
    rows["_k"] = df.loc[rows.index, "Date"].astype(str) + " " + rows["Start"].map(sort_key)
    rows = rows.sort_values("_k", ascending=False)
    defaults = {"Address": "", "Neighborhood": "", "Notes": "", "Flexibility": "Fixed", "Start": "09:00",
                "Duration (min)": 60}
    book = {name: {"Visits": int(n)} for name, n in rows["Client"].value_counts().items()}
    for f in fields:
        latest = rows[rows[f] != ""].groupby("Client", sort=False)[f].first()
        for name, entry in book.items():
            v = latest.get(name, "")
            if f == "Duration (min)":
                try:
                    v = int(float(v)) if v != "" else defaults[f]
                except ValueError:
                    v = defaults[f]
            entry[f] = v if v != "" else defaults[f]
    return dict(sorted(book.items(), key=lambda kv: kv[0].lower()))


def fill_from_book(df: pd.DataFrame, book: dict[str, dict]) -> tuple[pd.DataFrame, int]:
    """Fill blank addresses (and neighborhoods) for clients whose address is already known.
    Returns (rows, how many addresses were filled)."""
    df = df.copy()
    filled = 0
    for i, r in df.iterrows():
        info = book.get(_text(r.get("Client")))
        if not info or _text(r.get("Address")) or not info.get("Address"):
            continue
        df.at[i, "Address"] = info["Address"]
        if not _text(r.get("Neighborhood")):
            df.at[i, "Neighborhood"] = info.get("Neighborhood", "")
        filled += 1
    return df, filled


# --------------------------------------------------------------------------
# Finding visits
# --------------------------------------------------------------------------
def filter_visits(df: pd.DataFrame, clients=None, neighborhoods=None, start: date | None = None,
                  end: date | None = None, text: str = "", missing_address: bool = False) -> pd.DataFrame:
    """Narrow the list step by step. Empty filters don't filter. Keeps the original index,
    so a picked row can be changed in the full list."""
    if df.empty:
        return df
    out = df.copy()
    d = pd.to_datetime(out["Date"], errors="coerce").dt.date
    keep = pd.Series(True, index=out.index)
    if clients:
        keep &= out["Client"].isin(clients)
    if neighborhoods:
        keep &= out["Neighborhood"].fillna("").replace("", "Not set").isin(neighborhoods)
    if start:
        keep &= d >= start
    if end:
        keep &= d <= end
    if text.strip():
        t = text.strip().lower()
        blob = out[["Client", "Address", "Neighborhood", "Notes"]].fillna("").astype(str) \
            .agg(" ".join, axis=1).str.lower()
        keep &= blob.str.contains(t, regex=False)
    if missing_address:
        keep &= out["Address"].map(_text) == ""
    out = out[keep]
    order = out["Date"].astype(str) + " " + out["Start"].map(sort_key)
    return out.loc[order.sort_values().index]


def visit_label(r) -> str:
    """'Fri Dec 5 · 9:30 AM · Alder & Finch Studio'"""
    d = bulk.parse_date(r.get("Date"))
    t = sort_key(r.get("Start"))
    try:
        h, m = (int(x) for x in t.split(":"))
        clock = f"{(h % 12) or 12}:{m:02d} {'AM' if h < 12 else 'PM'}"
    except ValueError:
        clock = _text(r.get("Start"))
    day = f"{d:%a} {d:%b} {d.day}" if d else _text(r.get("Date"))
    return f"{day} · {clock} · {_text(r.get('Client'))}"


# --------------------------------------------------------------------------
# Changing and removing visits
# --------------------------------------------------------------------------
def series_index(df: pd.DataFrame, idx) -> pd.Index:
    """This visit and every later visit (same day or after) for the same client."""
    r = df.loc[idx]
    same = df["Client"].map(_text) == _text(r["Client"])
    k = df["Date"].astype(str) + " " + df["Start"].map(sort_key)
    return df.index[same & (k >= str(r["Date"]) + " " + sort_key(r["Start"]))]


def changes_between(before: dict, after: dict) -> dict:
    """Only the fields that really changed (so 'leave the rest alone' is automatic)."""
    out = {}
    for f in EDITABLE:
        a, b = before.get(f), after.get(f)
        if f == "Duration (min)":
            try:
                same = int(float(a)) == int(float(b))
            except (TypeError, ValueError):
                same = _text(a) == _text(b)
        elif f == "Start":
            same = sort_key(a) == sort_key(b)
        elif f == "Date":
            same = bulk.parse_date(a) == bulk.parse_date(b)
        else:
            same = _text(a) == _text(b)
        if not same:
            out[f] = b
    return out


def apply_changes(df: pd.DataFrame, idx, changes: dict, scope: str = SCOPES[0]) -> tuple[pd.DataFrame, int]:
    """Change one visit, or this and later visits for the client. Only the given fields change.
    Returns (rows, how many visits changed)."""
    if not changes:
        return df, 0
    df = df.copy()
    targets = [idx] if scope == SCOPES[0] else list(series_index(df, idx))
    fields = changes if scope == SCOPES[0] else {k: v for k, v in changes.items() if k in SERIES_FIELDS}
    clean = {}
    for f, v in fields.items():
        if f == "Date":
            d = bulk.parse_date(v)
            if d:
                clean[f] = d.isoformat()
        elif f == "Start":
            t = bulk.parse_time(v)
            if t:
                clean[f] = t
        elif f == "Duration (min)":
            clean[f] = max(5, min(720, int(float(v))))
        elif f == "Flexibility":
            clean[f] = v if v in geo.FLEX_OPTIONS else "Fixed"
        else:
            clean[f] = _text(v)
    if "Address" in clean and "Neighborhood" not in clean:
        clean["Neighborhood"] = geo.neighborhood_from_zip(clean["Address"]) or ""
    for i in targets:
        for f, v in clean.items():
            df.at[i, f] = v
    return df, len(targets) if clean else 0


def remove(df: pd.DataFrame, idx, scope: str = SCOPES[0]) -> tuple[pd.DataFrame, int]:
    targets = [idx] if scope == SCOPES[0] else list(series_index(df, idx))
    return df.drop(index=targets), len(targets)


# --------------------------------------------------------------------------
# Openings between visits in the same neighborhood
# --------------------------------------------------------------------------
def openings(df: pd.DataFrame, min_gap: int = 60) -> list[dict]:
    """Gaps of `min_gap`+ minutes between visits in the same neighborhood on the same day.
    Visits with no neighborhood are grouped as 'Neighborhood not set' rather than skipped."""
    if df.empty:
        return []
    rows = pd.DataFrame({
        "day": pd.to_datetime(df["Date"].astype(str), errors="coerce", format="mixed").dt.normalize(),
        "t": df["Start"].map(bulk.parse_time),
        "mins": pd.to_numeric(df["Duration (min)"], errors="coerce").fillna(60).astype(int),
        "area": df["Neighborhood"].map(_text).replace("", "Neighborhood not set"),
    }).dropna(subset=["day", "t"])
    if rows.empty:
        return []
    rows["start"] = rows["day"] + pd.to_timedelta(rows["t"] + ":00")
    rows["end"] = rows["start"] + pd.to_timedelta(rows["mins"], unit="m")
    rows = rows.sort_values(["day", "area", "start"])
    # Latest finish so far within the same day and neighborhood, up to the visit before this one.
    rows["latest"] = rows.groupby(["day", "area"])["end"].cummax()
    rows["prev_end"] = rows.groupby(["day", "area"])["latest"].shift()
    rows["gap"] = (rows["start"] - rows["prev_end"]).dt.total_seconds() // 60
    hits = rows[rows["gap"] >= min_gap]
    return [{"Date": str(r.day.date()), "Neighborhood": r.area, "Opening": f"{int(r.gap)} minutes",
             "From": r.prev_end.strftime("%I:%M %p"), "Until": r.start.strftime("%I:%M %p")}
            for r in hits.itertuples()]
