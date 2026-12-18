import importlib
import math
from pathlib import Path

import streamlit as st
import pandas as pd
from datetime import date, time, datetime, timedelta
from zoneinfo import ZoneInfo

import brand
import map_svg
import nearnext_geo as geo
import sample_data
import bulk
import records as store
import share
import stage_component
import weather
import streamlit.components.v1 as components

# Streamlit Cloud keeps imported files in memory between updates; reload them so a new
# version from GitHub is always used together (no "Reboot app" needed after merging).
for _mod in (geo, brand, map_svg, sample_data, share, weather, stage_component, bulk, store):
    importlib.reload(_mod)

_MARK = Path(__file__).parent / "assets" / "nearnext-mark.png"
st.set_page_config(
    page_title="NearNext · Clients, routes, opportunities",
    page_icon=str(_MARK) if _MARK.exists() else "📍",
    layout="wide",
)

st.markdown(brand.CSS, unsafe_allow_html=True)

NY = ZoneInfo("America/New_York")  # the app server runs on UTC; your day runs on New York time
_today = datetime.now(NY).date()


def _now_ny() -> datetime:
    """New York time, without a time zone. In the ?demo=1 walkthrough the clock is shifted to a
    simulated mid-morning and runs on from there; everywhere else it is the real time."""
    now = datetime.now(NY).replace(tzinfo=None)
    shift = st.session_state.get("nn_sim_shift")
    return now + shift if shift is not None else now


def _fmt_time(dt: datetime) -> str:
    return dt.strftime("%I:%M %p").lstrip("0")


def _share_page(data: dict):
    """What a client sees from a shared link: blocks and times only. Nothing else is in the link."""
    st.markdown("<style>[data-testid='stSidebar'],[data-testid='stSidebarCollapsedControl'],"
                "[data-testid='collapsedControl']{display:none}</style>", unsafe_allow_html=True)
    d = data["date"]
    who = data["name"] or "Your appointments"
    st.markdown(brand.share_header(who, f"{d:%A}, {d:%B} {d.day}"), unsafe_allow_html=True)
    visits = sorted(data["visits"], key=lambda v: v["start"])
    items = []
    for i, v in enumerate(visits, start=1):
        start = geo.parse_start(d, v["start"])
        items.append({"kind": "stop", "num": str(i), "name": brand._pretty_time(v["start"]),
                      "sub": v["where"], "point": (v["lat"], v["lon"]) if v["lat"] or v["lon"] else None,
                      "start": start, "end": start + timedelta(minutes=v["mins"]) if start else None})
    if any(it["point"] for it in items):
        svg = map_svg.render(items, None, None, 80, "evening", ["later"] * len(items), None)
        st.markdown(brand.stage(svg, "", "", "Where I'll be", "", None, True), unsafe_allow_html=True)
    # Busy blocks and the open windows between them
    day_from = geo.parse_start(d, data["from"]) or datetime.combine(d, time(7, 0))
    day_to = geo.parse_start(d, data["to"]) or datetime.combine(d, time(21, 0))
    rows, cursor, last_where = [], day_from, ""
    for it in items:
        if not it["start"]:
            continue
        if (it["start"] - cursor).total_seconds() >= 30 * 60:
            rows.append(("open", cursor, it["start"], f"finishing {last_where}" if last_where else ""))
        rows.append(("busy", it["start"], it["end"], it["sub"]))
        cursor, last_where = max(cursor, it["end"]), it["sub"]
    if (day_to - cursor).total_seconds() >= 30 * 60:
        rows.append(("open", cursor, day_to, f"finishing {last_where}" if last_where else ""))
    st.markdown(brand.share_timeline(rows, _fmt_time, who), unsafe_allow_html=True)
    st.markdown(brand.footer("Shared with NearNext. This link shows blocks and times only: no client "
                             "names, no addresses."), unsafe_allow_html=True)


_share_token = st.query_params.get("share")
if _share_token:
    _shared = share.decode(_share_token)
    if _shared:
        _share_page(_shared)
    else:
        st.markdown(brand.empty("route", "This link doesn't work",
                                "It may be incomplete. Ask for a fresh link."), unsafe_allow_html=True)
    st.stop()
st.markdown(
    brand.hero(_today.strftime("%A"), f"{_today:%B} {_today.day}, {_today.year}"),
    unsafe_allow_html=True,
)

BASE_COLUMNS = ["Client", "Date", "Start", "Duration (min)", "Address", "Neighborhood", "Notes"]


def _with_flexibility(df: pd.DataFrame) -> pd.DataFrame:
    """Every visit has a flexibility setting; anything missing or unrecognised is Fixed."""
    df = df.copy()
    if "Flexibility" not in df.columns:
        df["Flexibility"] = "Fixed"
    df["Flexibility"] = df["Flexibility"].where(df["Flexibility"].isin(geo.FLEX_OPTIONS), "Fixed")
    return df


with st.expander("New here? How NearNext works", expanded=False):
    st.markdown(brand.how_to(), unsafe_allow_html=True)
    st.caption("Tip: hover over (or tap) the ⓘ next to any control for a quick explanation. "
               "On iPhone, the side panel opens from the › arrow at the top left.")

if "appointments" not in st.session_state:
    st.session_state.appointments = pd.DataFrame(columns=store.COLUMNS)
st.session_state.appointments = _with_flexibility(st.session_state.appointments)


def _mark_changed():
    """Something in the schedule changed: remind to save, and refresh edit forms."""
    st.session_state["nn_unsaved"] = st.session_state.get("nn_unsaved", 0) + 1
    st.session_state["nn_rev"] = st.session_state.get("nn_rev", 0) + 1


def _mark_saved():
    st.session_state["nn_unsaved"] = 0


def _add_rows(rows: pd.DataFrame) -> tuple[int, int, list[str]]:
    """Clean new rows, fill blank addresses for known clients, and add them (skipping exact repeats).
    Returns (rows added, addresses filled in, problems)."""
    rows, problems = store.normalize(rows)
    current = st.session_state.appointments
    rows, filled = store.fill_from_book(rows, store.client_book(pd.concat([current, rows], ignore_index=True)))
    before = len(current)
    st.session_state.appointments = store.combine(current, rows)
    added = len(st.session_state.appointments) - before
    if added:
        _mark_changed()
    return added, filled, problems


def _backup_csv() -> bytes:
    """Everything, in the same columns NearNext imports, so the file opens straight back in."""
    a = st.session_state.appointments
    a = a.loc[store.filter_visits(a).index] if not a.empty else a
    return a[store.COLUMNS].to_csv(index=False).encode("utf-8")


# --------------------------------------------------------------------------
# Places (cached so each address is looked up once)
# --------------------------------------------------------------------------
@st.cache_data(ttl=60 * 60 * 24 * 14, show_spinner=False)
def _lookup(text: str):
    p = geo.locate(text)  # raises LookupUnavailable when offline, so that isn't cached
    return None if p is None else (p.lat, p.lon, p.label, p.neighborhood, p.approximate)


st.session_state["_lookup_offline"] = False


def place(text):
    if text is None or (isinstance(text, float) and math.isnan(text)) or not str(text).strip():
        return None
    try:
        hit = _lookup(str(text).strip())
    except geo.LookupUnavailable:
        st.session_state["_lookup_offline"] = True
        return None
    return None if hit is None else geo.Place(*hit)


@st.cache_data(ttl=30 * 60, show_spinner=False)
def _weather_hours():
    return weather.hourly()


def _is_phone() -> bool:
    try:
        ua = (st.context.headers.get("user-agent") or "").lower()
    except Exception:
        return False
    return any(k in ua for k in ("iphone", "android", "mobile"))


def _pt(p):
    return None if p is None else (p.lat, p.lon)


def _load_sample():
    st.session_state.appointments = store.normalize(sample_data.sample_week(_today))[0]
    st.session_state["nn_unsaved"] = 0
    st.session_state["nn_rev"] = st.session_state.get("nn_rev", 0) + 1
    st.session_state["origin_input"] = sample_data.SAMPLE_START
    st.session_state["nn_sample"] = True
    st.session_state["nn_inquiry"] = None
    st.session_state["nn_sim_shift"] = None  # real time unless the ?demo=1 walkthrough sets it


# Portfolio link: ?demo=1 opens with the sample data (today's planned 12-appointment day) loaded, once per visit.
if str(st.query_params.get("demo", "")).lower() in ("1", "true", "yes") and not st.session_state.get("_demo_loaded"):
    st.session_state["_demo_loaded"] = True
    if st.session_state.appointments.empty:
        _load_sample()
        # Simulated clock: open mid-morning with the day in progress, then run in real time.
        st.session_state["nn_sim_shift"] = (datetime.combine(_today, sample_data.DEMO_CLOCK)
                                            - datetime.now(NY).replace(tzinfo=None))

# --------------------------------------------------------------------------
# Sidebar
# --------------------------------------------------------------------------
with st.sidebar:
    st.markdown(brand.sidebar_brand(), unsafe_allow_html=True)
    if not st.session_state.appointments.empty:
        st.markdown(brand.section("save", "Save your work", side=True), unsafe_allow_html=True)
        st.download_button("Save my work", _backup_csv(), file_name=f"nearnext-saved-{_today}.csv",
                           mime="text/csv", use_container_width=True, on_click=_mark_saved,
                           type="primary" if st.session_state.get("nn_unsaved") else "secondary",
                           key="save_side",
                           help="Downloads every visit as a CSV. To pick up where you left off, "
                                "import that file below.")
        st.caption("NearNext forgets your visits when the page reloads. Save, then import the file to continue.")
        st.divider()
    st.markdown(brand.section("start", "Your starting point", side=True), unsafe_allow_html=True)
    origin = st.text_input("Temporary start address", key="origin_input",
                           placeholder="Address or cross street, e.g. E 80th & York",
                           help="Where your day begins: home, a temporary stay, or your first stop. "
                                "A cross street like “E 80th & York” works too.")
    st.caption("Use a temporary starting point, such as home, a temporary stay, or your first stop.")
    st.divider()
    st.markdown(brand.section("import", "Bring in your schedule", side=True), unsafe_allow_html=True)
    upload = st.file_uploader(
        "Import appointments — CSV or calendar file (.csv, .ics)", type=["csv", "ics"],
        key=f"uploader_{st.session_state.get('uploader_gen', 0)}",
        help="A .csv with one visit per row, or a calendar export (.ics) from Google Calendar, Apple "
             "Calendar, Outlook or a booking platform. Re-uploading the same file won't create duplicates.")
    st.caption("**CSV or calendar (.ics) files.** Excel files (.xlsx) need to be saved as CSV first. "
               "CSV columns: Client, Date, Start, Duration (min), Address, Neighborhood. "
               "Optional: Notes, Flexibility. To type or paste many visits, use **Several at once**.")
    upload_id = None if upload is None else f"{getattr(upload, 'file_id', '')}{upload.name}{upload.size}"
    if upload is not None and st.session_state.get("_imported_file") != upload_id:
        try:
            if upload.name.lower().endswith(".ics"):
                incoming = bulk.ics_to_rows(upload.getvalue().decode("utf-8", errors="replace"), _today)
                if incoming.empty:
                    raise ValueError("no timed events found in that calendar file")
            else:
                incoming = pd.read_csv(upload, dtype=str, keep_default_na=False)
                incoming.columns = [str(c).strip() for c in incoming.columns]
            required = {"Client", "Date", "Start", "Duration (min)", "Address", "Neighborhood"}
            missing = required.difference(incoming.columns)
            if missing:
                st.error("CSV is missing these columns: " + ", ".join(sorted(missing)))
            else:
                added, filled, problems = _add_rows(incoming)
                st.session_state["_imported_file"] = upload_id
                note = f"Added {added} visit{'s' if added != 1 else ''} from {upload.name}."
                if len(incoming) - len(problems) > added:
                    note += f" {len(incoming) - len(problems) - added} were already in your schedule."
                if filled:
                    note += f" Filled in {filled} missing address{'es' if filled != 1 else ''} from your clients."
                st.session_state["_import_note"] = note
                st.session_state["_import_problems"] = problems
        except Exception as exc:
            st.error(f"Couldn't read that file: {exc}")
    if upload is not None and st.session_state.get("_import_note"):
        st.success(st.session_state["_import_note"])
        for msg in st.session_state.get("_import_problems", [])[:8]:
            st.warning(msg + " — skipped. Fix it in the file and import again.")

    with st.expander("What goes in the CSV? · template"):
        st.markdown(
            "| Column | Needed? | Example |\n|---|---|---|\n"
            "| Client | Yes | Alder & Finch Studio |\n"
            "| Date | Yes | 2026-12-01 *(year-month-day)* |\n"
            "| Start | Yes | 13:30 *(24-hour time)* |\n"
            "| Duration (min) | Yes | 30 |\n"
            "| Address | Yes* | 222 E 79th St, New York, NY 10075 |\n"
            "| Neighborhood | Yes* | Upper East Side |\n"
            "| Notes | Optional | Consultation · bring signed forms |\n"
            "| Flexibility | Optional | Fixed, ±15 min, ±30 min or ±60 min |\n\n"
            "\\* The column must be there, but a cell can be blank. Without an address, a visit "
            "can't go on the map.\n\n"
            "**From a spreadsheet:** rename your columns to match these, then *File › Download › "
            "Comma-separated values (.csv)* in Google Sheets, or *Save As › CSV* in Excel.")
        template = pd.DataFrame([
            {"Client": "Alder & Finch Studio", "Date": _today.isoformat(), "Start": "13:30", "Duration (min)": 30,
             "Address": "222 E 79th St, New York, NY 10075", "Neighborhood": "Upper East Side",
             "Notes": "Consultation", "Flexibility": "±15 min"},
            {"Client": "Bluestem Analytics", "Date": _today.isoformat(), "Start": "17:00", "Duration (min)": 30,
             "Address": "328 E 67th St, New York, NY 10065", "Neighborhood": "Upper East Side",
             "Notes": "Follow-up", "Flexibility": "Fixed"},
        ])
        st.download_button("Download CSV template", template.to_csv(index=False).encode("utf-8"),
                           file_name="nearnext-template.csv", mime="text/csv", use_container_width=True,
                           help="A ready-made file with the right columns and two example rows to replace.")

    if st.session_state.appointments.empty:
        st.button("Try it with sample data", on_click=_load_sample, use_container_width=True,
                  help="Load fictional visits on the Upper East Side. Today is a planned sample day: 12 appointments "
                       "in Lenox Hill, Yorkville and Carnegie Hill. Start over clears it.")

    with st.popover("Start over…", use_container_width=True,
                    help="Clear every appointment and inquiry, then import or add again."):
        st.markdown("**Clear everything and start fresh?**")
        st.caption("This removes all appointments, flexibility settings and inquiries from this "
                   "session. Download your schedule first if you've made changes you want to keep.")

        def _clear_all():
            st.session_state.appointments = pd.DataFrame(columns=store.COLUMNS)
            st.session_state["nn_unsaved"] = 0
            st.session_state["nn_rev"] = st.session_state.get("nn_rev", 0) + 1
            st.session_state["nn_inquiry"] = None
            st.session_state["nn_sample"] = False
            st.session_state["nn_sim_shift"] = None
            st.session_state["_imported_file"] = None
            st.session_state["_import_note"] = ""
            st.session_state["uploader_gen"] = st.session_state.get("uploader_gen", 0) + 1
            for k in [k for k in st.session_state.keys() if str(k).startswith(("nn_step_", "nn_scrub"))]:
                del st.session_state[k]

        st.button("Yes, clear everything", type="primary", on_click=_clear_all, use_container_width=True)
    st.divider()
    st.markdown(brand.section("walk", "Walking", side=True), unsafe_allow_html=True)
    pace_name = st.select_slider("Walking pace", options=list(geo.PACES), value="Steady",
                                 help="Relaxed ≈ 2.6 mph, Steady ≈ 3 mph, Brisk ≈ 3.4 mph. "
                                      "Changes every walking time and fit check.")
    pace = geo.PACES[pace_name]
    h1, h2 = st.columns(2)
    work_start = h1.time_input("Day starts", value=time(7, 0),
                               help="Earliest time a new client inquiry could be booked.")
    work_end = h2.time_input("Day ends", value=time(21, 0),
                             help="Latest time a new visit could end.")
    st.caption(f"Walking times follow the Manhattan street grid and include {geo.DOOR_MIN} minutes "
               "for doors and elevators. Addresses are placed with NYC Planning's free GeoSearch.")
    st.divider()
    st.markdown(brand.section("map", "Map", side=True), unsafe_allow_html=True)
    map_style = st.radio("Map style", ["Evening", "Daylight"], horizontal=True,
                         help="Evening: a dark map where your clients glow. Daylight: a light paper map.")
    follow = st.toggle("Follow the clock", value=True,
                       help="On today's map, the pink dot shows where you should be right now and moves "
                            "every minute. Drag the time slider under the map to look ahead.")

appointments = st.session_state.appointments
loyalty = geo.loyalty_table(appointments.to_dict("records")) if not appointments.empty else {}


def stops_for(day_value: date) -> list[geo.Stop]:
    """Visits on one day, placed on the map, with flexibility and loyalty attached."""
    rows = appointments.copy()
    rows["_d"] = pd.to_datetime(rows["Date"], errors="coerce").dt.date
    rows = rows[rows["_d"] == day_value]
    out = []
    for _, r in rows.iterrows():
        start_dt = geo.parse_start(day_value, r["Start"])
        if start_dt is None:
            continue
        try:
            mins = int(float(r["Duration (min)"]))
        except Exception:
            mins = 30
        p = place(r.get("Address"))
        info = loyalty.get(str(r["Client"]).strip(), {})
        out.append(geo.Stop(str(r["Client"]), start_dt, start_dt + timedelta(minutes=mins), _pt(p),
                            geo.flex_minutes(r.get("Flexibility")),
                            meta={"loyalty": info.get("Loyalty", "")}))
    return out


# --------------------------------------------------------------------------
# Map: NearNext draws its own Manhattan grid, so no map service or graphics card is needed
# --------------------------------------------------------------------------
_fragment = getattr(st, "fragment", None)
try:  # vertical_alignment arrived in Streamlit 1.36
    import inspect as _inspect
    _cols_va = "vertical_alignment" in _inspect.signature(st.columns).parameters
except Exception:
    _cols_va = False


def default_states(items, day_value):
    """Not today: past days read as done, future days start with a 'next'."""
    if day_value < _today:
        return ["done"] * len(items)
    states = ["later"] * len(items)
    first = next((i for i, it in enumerate(items) if it["kind"] == "stop"), None)
    if first is not None:
        states[first] = "next"
    return states


# --------------------------------------------------------------------------
# Your day + add appointment
# --------------------------------------------------------------------------
left, right = st.columns([1.6, 1.05], gap="large")
with right:
    st.markdown(brand.section("add", "Add appointments", "One at a time, repeating, or many at once"),
                unsafe_allow_html=True)
    one_tab, many_tab = st.tabs(["One visit", "Several at once"])

    NEW_CLIENT = "＋ New client"
    _book = store.client_book(st.session_state.appointments)
    st.session_state["_client_book"] = _book  # reused by the Clients table further down
    _form_defaults = {"f_client": "", "f_date": _today, "f_start": time(9, 0), "f_dur": 60, "f_address": "",
                      "f_hood": "", "f_notes": "", "f_flex": geo.FLEX_OPTIONS[0], "f_repeat": bulk.REPEAT_OPTIONS[0],
                      "f_until": _today + timedelta(weeks=4), "f_days": []}
    for _k, _v in _form_defaults.items():
        st.session_state.setdefault(_k, _v)
    if st.session_state.get("f_pick") not in [NEW_CLIENT] + list(_book):
        st.session_state["f_pick"] = NEW_CLIENT

    def _prefill():
        """Picking a client you've seen before fills in their usual details."""
        info = _book.get(st.session_state.get("f_pick"))
        if not info:
            for k in ("f_client", "f_address", "f_hood", "f_notes"):
                st.session_state[k] = ""
            st.session_state["f_flex"], st.session_state["f_dur"] = geo.FLEX_OPTIONS[0], 60
            return
        h, m = (int(x) for x in store.sort_key(info["Start"]).split(":"))
        st.session_state.update({
            "f_address": info["Address"], "f_hood": info["Neighborhood"], "f_notes": info["Notes"],
            "f_flex": info["Flexibility"] if info["Flexibility"] in geo.FLEX_OPTIONS else geo.FLEX_OPTIONS[0],
            "f_dur": max(15, min(480, int(info["Duration (min)"]))), "f_start": time(h, m)})

    def _submit_one():
        ss = st.session_state
        picked = ss.get("f_pick")
        client = (ss.get("f_client") if picked == NEW_CLIENT else picked) or ""
        address = (ss.get("f_address") or "").strip()
        if not client.strip() or not address:
            ss["_one_msg"] = ("error", "Please enter at least a client name and address.")
            return
        repeat_days = ss.get("f_days") or []
        rule = "Every week" if (ss["f_repeat"] == "Does not repeat" and repeat_days) else ss["f_repeat"]
        dates = bulk.repeat_dates(ss["f_date"], rule, ss["f_until"], repeat_days)
        rows = pd.DataFrame([{
            "Client": client.strip(), "Date": d.isoformat(), "Start": ss["f_start"].strftime("%H:%M"),
            "Duration (min)": int(ss["f_dur"]), "Address": address, "Neighborhood": (ss.get("f_hood") or "").strip(),
            "Notes": (ss.get("f_notes") or "").strip(), "Flexibility": ss["f_flex"],
        } for d in dates])
        added, _, _ = _add_rows(rows)
        if not added:
            ss["_one_msg"] = ("info", f"{client.strip()} is already booked then, so nothing new was added.")
            return
        msg = (f"Added {client.strip()}." if len(dates) == 1 else
               f"Added {len(dates)} visits for {client.strip()}, {dates[0]:%b} {dates[0].day} to "
               f"{dates[-1]:%b} {dates[-1].day}.")
        ss["_one_msg"] = ("success", msg)
        ss["_one_check_addr"] = address
        # Ready for the next visit: same date, blank client details.
        ss["f_pick"] = NEW_CLIENT
        for k in ("f_client", "f_address", "f_hood", "f_notes"):
            ss[k] = ""
        ss["f_repeat"], ss["f_days"] = bulk.REPEAT_OPTIONS[0], []

    with one_tab:
        st.selectbox("Client", [NEW_CLIENT] + list(_book), key="f_pick", on_change=_prefill,
                     help="Pick someone you've added before and NearNext fills in their address, usual time, "
                          "length, flexibility and notes. You can still change any of it below.")
        with st.form("new_appointment", clear_on_submit=False):
            if st.session_state["f_pick"] == NEW_CLIENT:
                st.text_input("Client name", key="f_client",
                              help="The client or business you are visiting.")
            st.date_input("Date", key="f_date")
            st.time_input("Start time", key="f_start", step=300)
            st.number_input("Duration (minutes)", min_value=15, max_value=480, step=15, key="f_dur")
            st.text_input("Address", key="f_address",
                          help="Street address with ZIP, e.g. 222 E 79th St, NY 10075, or a cross street like "
                               "E 80th & York. Apartment numbers are fine; they're removed before lookup.")
            st.text_input("Neighborhood", placeholder="e.g. Upper East Side (filled in from the ZIP if blank)",
                          key="f_hood")
            st.text_input("Notes (optional)", key="f_notes")
            st.selectbox("Flexibility", geo.FLEX_OPTIONS, key="f_flex",
                         help="How far this visit could move if needed. "
                              "Fixed is right for feedings and medication times.")
            r1, r2 = st.columns(2)
            r1.selectbox("Repeat", bulk.REPEAT_OPTIONS, key="f_repeat",
                         help="Make this a regular client: the same time on each repeat day.")
            r2.date_input("Repeat until", key="f_until",
                          help="Last date to repeat on. Ignored when the visit doesn't repeat.")
            _days_help = ("For Every week or Every 2 weeks: tap each day this client is seen, e.g. Tue and Thu. "
                          "Leave empty to repeat on the start date's day.")
            if hasattr(st, "pills"):
                st.pills("On these days", bulk.WEEKDAYS, selection_mode="multi", help=_days_help, key="f_days")
            else:
                st.multiselect("On these days", bulk.WEEKDAYS, help=_days_help, key="f_days")
            st.form_submit_button("Add to my schedule", use_container_width=True, type="primary",
                                  on_click=_submit_one)
        _msg = st.session_state.pop("_one_msg", None)
        if _msg:
            {"error": st.error, "info": st.info}.get(_msg[0], st.success)(_msg[1])
        _check = st.session_state.pop("_one_check_addr", None)
        if _check and place(_check) is None and not st.session_state.get("_lookup_offline"):
            st.warning(f"NearNext couldn't find “{_check}” on the map. Check the spelling, add the ZIP code, "
                       "or use a cross street like E 80th & York. You can fix it under **Find and change visits**.")

    with many_tab:
        st.caption("Type in the table, or copy rows from a spreadsheet and paste them into the first cell. "
                   "Add rows with the + at the bottom. Blank rows are skipped. For clients you've added before, "
                   "you can leave the address blank: NearNext fills it in.")
        grid_key = f"bulk_grid_{st.session_state.get('bulk_gen', 0)}"
        grid = st.data_editor(
            bulk.blank_table(5), key=grid_key, num_rows="dynamic", hide_index=True, use_container_width=True,
            column_config={
                "Client": st.column_config.TextColumn("Client", required=False),
                "Date": st.column_config.DateColumn("Date", format="MMM D, YYYY"),
                "Start": st.column_config.TextColumn("Start", help="e.g. 9:30 AM or 13:30"),
                "Duration (min)": st.column_config.NumberColumn("Duration (min)", min_value=5, max_value=720,
                                                                step=5, default=60),
                "Address": st.column_config.TextColumn("Address", help="Street address with ZIP, or a cross street"),
                "Flexibility": st.column_config.SelectboxColumn("Flexibility", options=geo.FLEX_OPTIONS,
                                                                default="Fixed"),
            })
        if st.button("Add all to my schedule", type="primary", use_container_width=True, key="bulk_add"):
            good, problems = bulk.clean_rows(grid, geo.FLEX_OPTIONS)
            if not good.empty:
                added, filled, _ = _add_rows(good)
                st.session_state["bulk_gen"] = st.session_state.get("bulk_gen", 0) + 1
                st.session_state["_bulk_note"] = (
                    f"Added {added} visit{'s' if added != 1 else ''}."
                    + (f" Filled in {filled} address{'es' if filled != 1 else ''} from your clients." if filled else "")
                    + (" Check the rows listed below." if problems else ""))
                st.session_state["_bulk_problems"] = problems
                st.rerun()
            elif problems:
                for msg in problems:
                    st.error(msg)
            else:
                st.info("The table is empty. Type or paste at least one visit.")
        if st.session_state.get("_bulk_note"):
            st.success(st.session_state.pop("_bulk_note"))
            for msg in st.session_state.pop("_bulk_problems", []):
                st.warning(msg + " — this row wasn't added; enter it again.")

with left:
    st.markdown(brand.section("route", "Your day", "Stops in order, from your starting point"),
                unsafe_allow_html=True)
    df = st.session_state.appointments.copy()
    if st.session_state.get("nn_sample") and not df.empty:
        if st.session_state.get("nn_sim_shift") is not None:
            st.info(f"**Simulated demonstration:** the clock starts at "
                    f"{_fmt_time(datetime.combine(_today, sample_data.DEMO_CLOCK))} so you can see a day in progress, "
                    "then runs on in real time. Drag the time slider under the map to explore the day. "
                    "Fictional businesses near public landmarks; the 12 visits were planned in three nearby "
                    "groups, and NearNext times the walks but doesn't reorder visits.")
        else:
            st.info("**Sample data:** fictional businesses near public landmarks. Today's 12 visits were planned "
                    "in three nearby groups; NearNext times the walks but doesn't reorder visits. "
                    "**Start over** in the side panel clears it.")
    if st.session_state.get("nn_unsaved") and not df.empty:
        n_unsaved = st.session_state["nn_unsaved"]
        sv1, sv2 = st.columns([1.7, 1])
        sv1.caption(f"**You have unsaved changes** ({n_unsaved}). NearNext forgets them if the page reloads. "
                    "Save a copy, then import it next time to pick up where you left off.")
        sv2.download_button("Save my work", _backup_csv(), file_name=f"nearnext-saved-{_today}.csv",
                            mime="text/csv", use_container_width=True, on_click=_mark_saved, type="primary",
                            key="save_main")
    if not df.empty:
        df["Date"] = pd.to_datetime(df["Date"], errors="coerce").dt.date
        selected_day = st.date_input("Show day", value=_today, key="schedule_day",
                                     help="Pick a day to map. Today shows where you are right now.")
        day = df[df["Date"] == selected_day].copy()
        day["_sort"] = day["Start"].map(store.sort_key)
        day = day.sort_values("_sort").drop(columns=["_sort"])

        def _day_metrics():
            c1, c2, c3 = st.columns(3)
            c1.metric("Appointments", len(day))
            c2.metric("Neighborhoods", day["Neighborhood"].replace("", pd.NA).nunique())
            _booked = int(pd.to_numeric(day["Duration (min)"], errors="coerce").fillna(0).sum())
            c3.metric("Booked", f"{_booked // 60}h {_booked % 60:02d}m" if _booked >= 60 else f"{_booked}m")

        if not day.empty:
            with st.spinner("Placing today's stops…"):
                origin_place = place(origin)
                stop_places = [place(a) for a in day["Address"]]
            records = day.to_dict("records")

            # Fill a blank neighborhood from the address lookup, for display only.
            for rec, p in zip(records, stop_places):
                if (not isinstance(rec.get("Neighborhood"), str) or not rec["Neighborhood"].strip()) and p:
                    rec["Neighborhood"] = p.neighborhood or geo.neighborhood_from_zip(rec.get("Address"))

            items = []
            if origin.strip():
                items.append({"point": _pt(origin_place), "kind": "start", "num": "",
                              "name": "Start of day", "sub": origin.strip(), "end": None, "start": None})
            for i, (rec, p) in enumerate(zip(records, stop_places), start=1):
                s_dt = geo.parse_start(selected_day, rec["Start"])
                try:
                    dur_min = int(float(rec["Duration (min)"]))
                except Exception:
                    dur_min = 0
                items.append({"point": _pt(p), "kind": "stop", "num": str(i), "name": str(rec["Client"]),
                              "sub": f"{brand._pretty_time(str(rec['Start']))} · {rec.get('Address') or 'No address'}",
                              "start": s_dt, "end": s_dt + timedelta(minutes=dur_min) if s_dt else None})

            legs = []
            for a, b in zip(items, items[1:]):
                mins, known = geo.walk_minutes(a["point"], b["point"], pace)
                leg = {"minutes": mins, "known": known,
                       "miles": geo.miles(a["point"], b["point"]) if known else None}
                if a["end"] and b["start"]:
                    spare = int((b["start"] - a["end"]).total_seconds() // 60)
                    leg["spare"] = max(spare, 0)
                    leg["tight"] = known and mins > spare
                legs.append(leg)

            # Step through the day one leg at a time.
            step_key = f"nn_step_{selected_day}"
            n_legs = len(legs)
            if st.session_state.get(step_key, -1) >= n_legs:
                st.session_state[step_key] = -1
            step = st.session_state.get(step_key, -1)  # -1 = whole day

            def _go(delta):
                cur = st.session_state.get(step_key, -1)
                st.session_state[step_key] = max(-1, min(n_legs - 1, cur + delta))

            inquiry = st.session_state.get("nn_inquiry")
            inquiry_pin = inquiry if inquiry and inquiry.get("date") == selected_day else None

            evening = map_style == "Evening"
            is_today = selected_day == _today
            live = is_today and follow
            _simulated = is_today and st.session_state.get("nn_sim_shift") is not None
            ns_now = geo.now_state(items, _now_ny(), pace) if is_today else None
            day_label = "Today" if is_today else f"{selected_day:%A} · {selected_day:%b} {selected_day.day}"

            if step >= 0:
                a, b = items[step], items[step + 1]
                st.markdown(brand.step_caption(step + 1, n_legs, a["name"], b["name"], legs[step]),
                            unsafe_allow_html=True)

            # Time slider range: a little before the first visit to a little after the last.
            _starts = [it["start"] for it in items if it.get("start")]
            _ends = [it["end"] for it in items if it.get("end")]
            _day0 = datetime.combine(selected_day, time(0, 0))
            _lo = max(_day0, min(_starts) - timedelta(minutes=45)) if _starts else _day0 + timedelta(hours=7)
            _hi = min(_day0 + timedelta(hours=23, minutes=55), max(_ends) + timedelta(minutes=30)) if _ends \
                else _day0 + timedelta(hours=21)
            if is_today:  # keep "now" on the slider even before the first visit or after the last
                _now = _now_ny().replace(second=0, microsecond=0)
                _lo, _hi = min(_lo, _now - timedelta(minutes=15)), max(_hi, _now + timedelta(minutes=15))
                _lo, _hi = max(_lo, _day0), min(_hi, _day0 + timedelta(hours=23, minutes=55))
            _lo = _lo.replace(minute=_lo.minute - _lo.minute % 15)
            _hi = _hi.replace(minute=_hi.minute - _hi.minute % 5)
            def _stage():
                """Step-by-step view: a still map zoomed on one walk."""
                svg = map_svg.render(items, step, inquiry_pin, pace, "evening" if evening else "daylight",
                                     default_states(items, selected_day) if not is_today else
                                     geo.now_state(items, _now_ny(), pace)["states"],
                                     None)
                st.markdown(brand.stage(svg, "", "", day_label, "", None, evening), unsafe_allow_html=True)

            def _live_panel():
                """Whole-day view: the map follows the slider as you drag, with hourly weather."""
                now = _now_ny()
                wx = weather.for_day(_weather_hours(), selected_day)
                html = stage_component.build(
                    items, selected_day, _lo, _hi, pace, "evening" if evening else "daylight", inquiry_pin, wx,
                    is_today=is_today, follow=follow, now=now, day_label=day_label,
                    rest_states=None if is_today else default_states(items, selected_day),
                    live_label="SIMULATED" if _simulated else "LIVE")
                components.html(html, height=620 if _is_phone() else 790, scrolling=False)

            if any(it["point"] for it in items):
                if step >= 0:
                    _stage()
                else:
                    _live_panel()
                if n_legs:
                    b1, b2, b3 = st.columns(3)
                    b1.button("‹ Back", on_click=_go, args=(-1,), disabled=step < 0,
                              use_container_width=True, key=f"back_{selected_day}",
                              help="Show the previous walk.")
                    b2.button("Whole day", on_click=lambda: st.session_state.update({step_key: -1}),
                              disabled=step < 0, use_container_width=True, key=f"all_{selected_day}")
                    b3.button("Next step ›", on_click=_go, args=(1,), disabled=step >= n_legs - 1,
                              use_container_width=True, key=f"next_{selected_day}",
                              help="Zoom in on one walk at a time, stop to stop.")
                st.markdown(brand.map_legend(bool(inquiry_pin), evening, live), unsafe_allow_html=True)
            elif st.session_state.get("_lookup_offline"):
                st.markdown(brand.empty("map", "Map unavailable right now",
                                        "NearNext couldn't reach the address lookup. Your stops are listed below."),
                            unsafe_allow_html=True)
            else:
                st.markdown(brand.empty("map", "No mappable addresses",
                                        "Add a street address or a cross street to see this day on the map."),
                            unsafe_allow_html=True)

            _day_metrics()  # the map comes first; the numbers sit under it

            # Addresses that were entered but couldn't be found: say so, instead of leaving them off quietly.
            unplaced = [] if st.session_state.get("_lookup_offline") else [
                (str(rec["Client"]), str(rec.get("Address")).strip())
                for rec, p in zip(records, stop_places) if p is None and brand._clean(rec.get("Address"))]
            if origin.strip() and origin_place is None and not st.session_state.get("_lookup_offline"):
                unplaced.insert(0, ("Your starting point", origin.strip()))
            if unplaced:
                st.warning(
                    "**Not on the map yet:** " + "; ".join(f"{who} ({addr})" for who, addr in unplaced) + ". "
                    "NearNext couldn't find "
                    + ("this address" if len(unplaced) == 1 else "these addresses")
                    + ". Add the ZIP code, check the spelling, or use a cross street like E 80th & York. "
                    "Change it under **Find and change visits** below.")

            badges = []
            row_states = (ns_now["states"][1:] if origin.strip() else ns_now["states"]) if ns_now else []
            for k, rec in enumerate(records):
                tags = []
                if k < len(row_states) and row_states[k] in ("done", "now", "next"):
                    tags.append((row_states[k].title(), f"state-{row_states[k]}"))
                tier = loyalty.get(str(rec["Client"]).strip(), {}).get("Loyalty")
                if tier in ("Steady", "Regular"):
                    tags.append((tier, tier.lower()))
                if stop_places[k] is None and brand._clean(rec.get("Address")) \
                        and not st.session_state.get("_lookup_offline"):
                    tags.append(("Not on map", "unplaced"))
                if rec.get("Flexibility") and rec["Flexibility"] != "Fixed":
                    tags.append((rec["Flexibility"], "flex"))
                badges.append(tags)
            st.markdown(brand.route_list(records, origin, legs=legs, badges=badges,
                                         active=step if step >= 0 else None),
                        unsafe_allow_html=True)

            with st.expander("Set flexibility · table view"):
                st.caption("Choose how far each visit could move. Everything starts as Fixed.")
                edited = st.data_editor(
                    day, hide_index=True, use_container_width=True, key=f"flex_editor_{selected_day}",
                    disabled=[c for c in day.columns if c != "Flexibility"],
                    column_config={"Flexibility": st.column_config.SelectboxColumn(
                        "Flexibility", options=geo.FLEX_OPTIONS, required=True)},
                )
                changed = edited["Flexibility"] != day["Flexibility"]
                if changed.any():
                    st.session_state.appointments.loc[edited.index[changed], "Flexibility"] = \
                        edited.loc[changed, "Flexibility"]
                    _mark_changed()
                    st.rerun()
            csv = day.to_csv(index=False).encode("utf-8")
            st.download_button("Download this day's schedule", csv,
                               file_name=f"nearnext-{selected_day}.csv", mime="text/csv")
        else:
            _day_metrics()
            st.markdown(brand.empty("route", "Nothing booked this day",
                                    "Pick another date, or add an appointment."),
                        unsafe_allow_html=True)
    else:
        st.markdown(brand.empty("route", "Your day starts here",
                                "Your appointments will appear here once you add them or import a CSV."),
                    unsafe_allow_html=True)
        st.button("Try it with sample data", on_click=_load_sample, key="sample_main", type="primary",
                  help="Made-up visits, starting with a planned 12-appointment day today, so you can watch the live map.")

# --------------------------------------------------------------------------
# Find and change visits: narrow the list, pick one, change only what you want
# --------------------------------------------------------------------------
if not st.session_state.appointments.empty:
    st.divider()
    st.markdown(brand.section(
        "edit", "Find and change visits",
        "Narrow the list as you go, pick a visit, then change only what you want. Anything you leave "
        "alone stays as it is."), unsafe_allow_html=True)
    _all = st.session_state.appointments
    _rev = st.session_state.get("nn_rev", 0)
    _dates = pd.to_datetime(_all["Date"].astype(str), errors="coerce", format="mixed").dropna().dt.date.tolist()
    f1, f2 = st.columns(2)
    flt_clients = f1.multiselect("Client", sorted(_all["Client"].map(store._text).unique(), key=str.lower),
                                 placeholder="Any client", key="flt_clients")
    flt_hoods = f2.multiselect("Neighborhood",
                               sorted(_all["Neighborhood"].map(store._text).replace("", "Not set").unique()),
                               placeholder="Any neighborhood", key="flt_hoods")
    f3, f4 = st.columns(2)
    _first = _today if _dates and max(_dates) >= _today else (min(_dates) if _dates else _today)
    flt_range = f3.date_input("Dates", value=(_first, max(_dates)) if _dates else (),
                              key=f"flt_range_{_rev}",
                              help="Starts at today. Pick an earlier first day to change past visits.")
    flt_text = f4.text_input("Search", placeholder="Name, address or note", key="flt_text")
    flt_missing = st.toggle("Only visits with no address", key="flt_missing",
                            help="Visits without an address can't go on the map or get walking times.")
    _lo_d = flt_range[0] if isinstance(flt_range, (list, tuple)) and len(flt_range) > 0 else None
    _hi_d = flt_range[1] if isinstance(flt_range, (list, tuple)) and len(flt_range) > 1 else None
    found = store.filter_visits(_all, flt_clients, flt_hoods, _lo_d, _hi_d, flt_text, flt_missing)

    if found.empty:
        st.markdown(brand.empty("edit", "No visits match", "Clear a filter or two to see more."),
                    unsafe_allow_html=True)
    else:
        PICK_LIMIT = 200
        if len(found) > PICK_LIMIT:
            st.caption(f"{len(found)} visits match. The next {PICK_LIMIT} are listed; "
                       "narrow it down with the filters above to find others.")
        else:
            st.caption(f"{len(found)} visit{'s' if len(found) != 1 else ''} match.")
        _shown = found.head(PICK_LIMIT)
        _labels = {i: store.visit_label(r) for i, r in zip(_shown.index, _shown.to_dict("records"))}
        pick = st.selectbox("Visit to change", list(_labels), format_func=_labels.get, key=f"edit_pick_{_rev}")
        row = _all.loc[pick]
        _h0, _m0 = (int(x) for x in store.sort_key(row["Start"]).split(":"))
        _k = f"{pick}_{_rev}"
        with st.form(f"edit_form_{_k}"):
            e1, e2 = st.columns(2)
            e_client = e1.text_input("Client", value=store._text(row["Client"]), key=f"e_client_{_k}")
            e_date = e2.date_input("Date", value=bulk.parse_date(row["Date"]) or _today, key=f"e_date_{_k}",
                                   help="Only changes this one visit, even when changing later visits too.")
            e3, e4 = st.columns(2)
            e_start = e3.time_input("Start time", value=time(_h0, _m0), step=300, key=f"e_start_{_k}")
            e_dur = e4.number_input("Duration (minutes)", min_value=5, max_value=720, step=5,
                                    value=int(float(row["Duration (min)"] or 60)), key=f"e_dur_{_k}")
            e_addr = st.text_input("Address", value=store._text(row["Address"]), key=f"e_addr_{_k}",
                                   help="Street address with ZIP, or a cross street like E 80th & York.")
            e5, e6 = st.columns(2)
            e_hood = e5.text_input("Neighborhood", value=store._text(row["Neighborhood"]), key=f"e_hood_{_k}")
            _flex = store._text(row["Flexibility"])
            e_flex = e6.selectbox("Flexibility", geo.FLEX_OPTIONS, key=f"e_flex_{_k}",
                                  index=geo.FLEX_OPTIONS.index(_flex) if _flex in geo.FLEX_OPTIONS else 0)
            e_notes = st.text_input("Notes", value=store._text(row["Notes"]), key=f"e_notes_{_k}")
            e_scope = st.radio("Apply to", store.SCOPES, horizontal=True, key=f"e_scope_{_k}",
                               help="This and later visits: every visit for this client from this one on "
                                    "(dates are never changed in bulk).")
            saved = st.form_submit_button("Save changes", type="primary", use_container_width=True)
        if saved:
            after = {"Client": e_client, "Date": e_date.isoformat(), "Start": e_start.strftime("%H:%M"),
                     "Duration (min)": e_dur, "Address": e_addr, "Neighborhood": e_hood,
                     "Notes": e_notes, "Flexibility": e_flex}
            changes = store.changes_between(row.to_dict(), after)
            if not changes:
                st.info("Nothing changed.")
            else:
                st.session_state.appointments, n = store.apply_changes(_all, pick, changes, e_scope)
                _mark_changed()
                st.session_state["_edit_note"] = (
                    f"Changed {', '.join(c.replace(' (min)', '').lower() for c in changes)} on "
                    f"{n} visit{'s' if n != 1 else ''}.")
                if "Address" in changes:
                    st.session_state["_edit_check_addr"] = store._text(e_addr)
                st.rerun()
        with st.popover("Remove this visit…", use_container_width=True):
            r_scope = st.radio("Remove", store.SCOPES, key=f"r_scope_{_k}")
            if st.button("Yes, remove", type="primary", use_container_width=True, key=f"r_go_{_k}"):
                st.session_state.appointments, n = store.remove(_all, pick, r_scope)
                _mark_changed()
                st.session_state["_edit_note"] = f"Removed {n} visit{'s' if n != 1 else ''}."
                st.rerun()
    if st.session_state.get("_edit_note"):
        st.success(st.session_state.pop("_edit_note"))
        _chk = st.session_state.pop("_edit_check_addr", None)
        if _chk and place(_chk) is None and not st.session_state.get("_lookup_offline"):
            st.warning(f"NearNext still can't find “{_chk}” on the map. Try adding the ZIP code or a cross street.")

# --------------------------------------------------------------------------
# New client inquiry
# --------------------------------------------------------------------------
st.divider()
st.markdown(brand.section(
    "inquiry", "New client inquiry",
    "Enter their cross street or address. NearNext checks where a visit fits between your stops on foot. "
    "Steady clients' visits are never moved."),
    unsafe_allow_html=True)
with st.form("inquiry_form"):
    q1, q2 = st.columns([1.6, 1])
    inq_where = q1.text_input("Cross street or address", placeholder="e.g. E 80th & York, or 222 E 79th St",
                              help="Where the new client is. A cross street is enough to check walking time.")
    inq_date = q2.date_input("Date they asked for", value=st.session_state.get("schedule_day", _today))
    q3, q4, q5, q6 = st.columns(4)
    inq_len = q3.number_input("Visit length (min)", min_value=15, max_value=240, value=30, step=15)
    inq_from = q4.time_input("Earliest", value=work_start)
    inq_to = q5.time_input("Latest end", value=work_end)
    inq_span = q6.selectbox("Check", ["That day", "Next 7 days"],
                            help="Next 7 days shows the best fit on each day, starting from the date above.")
    asked = st.form_submit_button("Check my schedule", type="primary")

if asked:
    if not inq_where.strip():
        st.error("Enter a cross street or address first.")
    else:
        p = place(inq_where)
        if p is None:
            st.session_state["nn_inquiry"] = None
            st.error("Couldn't place that location. Try a cross street like “E 80th & York” "
                     "or a full street address.")
        else:
            st.session_state["nn_inquiry"] = {
                "where": inq_where.strip(), "point": (p.lat, p.lon), "label": p.label,
                "neighborhood": p.neighborhood, "approximate": p.approximate, "date": inq_date,
                "length": int(inq_len), "from": inq_from, "to": inq_to, "span": inq_span,
            }
            st.rerun()

inq = st.session_state.get("nn_inquiry")
if inq:
    days = [inq["date"]] if inq["span"] == "That day" else [inq["date"] + timedelta(days=k) for k in range(7)]
    origin_pt = _pt(place(origin))
    all_fits = []
    with st.spinner("Checking your schedule…"):
        for d in days:
            fits = geo.find_fits(stops_for(d), inq["point"], inq["length"],
                                 datetime.combine(d, inq["from"]), datetime.combine(d, inq["to"]),
                                 origin_pt, pace)
            if inq["span"] != "That day":
                fits = fits[:1]
                for f in fits:
                    f["day_label"] = f"{d:%a} {d:%b} {d.day}"
            all_fits.extend(fits)
    label = inq["label"] + (f" · {inq['neighborhood']}" if inq.get("neighborhood") else "")
    st.markdown(brand.fit_cards(all_fits, label, inq["approximate"], _fmt_time), unsafe_allow_html=True)
    st.button("Clear this inquiry", on_click=lambda: st.session_state.update({"nn_inquiry": None}),
              help="Remove the inquiry and its pin from the map.")
    if inq["span"] == "That day" and inq["date"] != st.session_state.get("schedule_day", _today):
        st.caption("Tip: set “Show day” above to this date to see the inquiry on the map.")

# --------------------------------------------------------------------------
# Share your availability (privacy-safe link for clients)
# --------------------------------------------------------------------------
def _share_payload(day_value: date, name: str) -> dict:
    rows = appointments.copy()
    rows["_d"] = pd.to_datetime(rows["Date"], errors="coerce").dt.date
    rows = rows[rows["_d"] == day_value]
    visits = []
    for _, r in rows.iterrows():
        if geo.parse_start(day_value, r["Start"]) is None:
            continue
        try:
            mins = int(float(r["Duration (min)"]))
        except Exception:
            mins = 30
        addr = r.get("Address")
        addr = "" if not isinstance(addr, str) else addr
        label, mid = geo.describe_block(addr, _pt(place(addr)) if addr.strip() else None)
        lat, lon = (round(mid[0], 4), round(mid[1], 4)) if mid else (0, 0)
        visits.append([str(r["Start"]).strip()[:5], mins, label, lat, lon])  # no names, no addresses
    return {"d": day_value.isoformat(), "n": name.strip()[:40], "v": visits,
            "f": work_start.strftime("%H:%M"), "t": work_end.strftime("%H:%M")}


if not appointments.empty:
    st.divider()
    st.markdown(brand.section(
        "people", "Share your availability",
        "A link for clients: where you'll be by block and when you're free. "
        "No client names, no addresses, no notes."), unsafe_allow_html=True)
    s1, s2 = st.columns([1, 1])
    share_day = s1.date_input("Day to share", value=st.session_state.get("schedule_day", _today), key="share_day",
                              help="Clients see this day's booked times by block, and the open windows between.")
    share_name = s2.text_input("Your first name (shown to clients)", key="share_name", max_chars=40,
                               help="Optional. Shown as “Amanda's day”.")
    payload = _share_payload(share_day, share_name)
    if not payload["v"]:
        st.caption("Nothing booked that day yet, so there's nothing to share.")
    else:
        token = share.encode(payload)
        try:
            host = st.context.headers.get("host") or ""
        except Exception:
            host = ""
        link = (f"https://{host}/?share={token}" if host and "localhost" not in host
                else f"http://{host or 'localhost:8501'}/?share={token}")
        st.code(link, language=None)
        st.caption("Copy the link with the button on the right of the box, then text or email it. "
                   "Everything a client sees is inside the link itself; it shows blocks like "
                   "“on E 87th St between 1st & 2nd Ave”, never the building.")
        with st.expander("Preview what a client sees"):
            for v in sorted(payload["v"]):
                st.markdown(f"**{brand._pretty_time(v[0])}** · {v[1]} min · {v[2]}")

# --------------------------------------------------------------------------
# Nearby openings
# --------------------------------------------------------------------------
st.divider()
st.markdown(brand.section(
    "opening", "Nearby openings",
    "A first-pass helper: flags a 60-minute-or-longer opening between appointments in the same "
    "neighborhood. It does not yet calculate travel time."), unsafe_allow_html=True)
df = st.session_state.appointments.copy()
if df.empty:
    st.markdown(brand.empty("opening", "No openings yet",
                            "Add two or more appointments to see potential openings."),
                unsafe_allow_html=True)
else:
    gaps = store.openings(df)
    if gaps:
        st.markdown(brand.opening_cards(gaps), unsafe_allow_html=True)
        with st.expander("Table view"):
            st.dataframe(pd.DataFrame(gaps), use_container_width=True, hide_index=True)
    else:
        st.markdown(brand.empty("opening", "No openings found",
                                "No 60-minute openings found between appointments in the same neighborhood."),
                    unsafe_allow_html=True)

# --------------------------------------------------------------------------
# Clients & loyalty
# --------------------------------------------------------------------------
if loyalty:
    st.divider()
    st.markdown(brand.section(
        "people", "Clients",
        "How consistently each client books. Steady: booked in at least 4 weeks, most weeks. "
        "Regular: booked in 2+ weeks or 5+ visits. Occasional: everyone else."),
        unsafe_allow_html=True)
    order = {"Steady": 0, "Regular": 1, "Occasional": 2}
    table = pd.DataFrame(sorted(loyalty.values(), key=lambda r: (order[r["Loyalty"]], -r["Visits"])))
    _cb = st.session_state.get("_client_book") or store.client_book(appointments)
    table["Address on file"] = table["Client"].map(lambda c: _cb.get(str(c).strip(), {}).get("Address", ""))
    st.dataframe(
        table[["Client", "Loyalty", "Visits", "Address on file", "Weeks booked", "Consistency", "Last"]],
        hide_index=True, use_container_width=True,
        column_config={
            "Consistency": st.column_config.ProgressColumn(
                "Consistency", help="Share of weeks booked between first and last visit",
                min_value=0, max_value=100, format="%d%%"),
            "Last": st.column_config.DateColumn("Last visit"),
        },
    )

st.markdown(brand.footer(
    "Prototype note: this version keeps appointment data in the current app session. Download your "
    "schedule before closing; persistent private storage is next."),
    unsafe_allow_html=True)
