"""Checks for the pure-Python helpers. Run with:  python -m pytest -q   (or  python test_records.py)"""

from datetime import date

import pandas as pd

import nearnext_geo as geo
import records
import sample_data


def _df(rows):
    return records.normalize(pd.DataFrame(rows))[0]


BASE = [
    {"Client": "Alder & Finch Studio", "Date": "2026-12-05", "Start": "9:00", "Duration (min)": 45,
     "Address": "222 E 79th St, NY 10075", "Neighborhood": "", "Notes": "", "Flexibility": "Fixed"},
    {"Client": "Bluestem Analytics", "Date": "12/5/2026", "Start": "1:30 PM", "Duration (min)": 60,
     "Address": "328 E 67th St, NY 10065", "Neighborhood": "Upper East Side", "Notes": "Bring signed forms",
     "Flexibility": "±15 min"},
    {"Client": "Alder & Finch Studio", "Date": "2026-12-12", "Start": "09:00", "Duration (min)": 45,
     "Address": "", "Neighborhood": "", "Notes": float("nan"), "Flexibility": "nope"},
]


def test_normalize_reads_common_time_and_date_formats():
    df, problems = records.normalize(pd.DataFrame(BASE + [{"Client": "X", "Date": "someday", "Start": "9"}]))
    assert list(df["Start"]) == ["09:00", "13:30", "09:00"]
    assert list(df["Date"]) == ["2026-12-05", "2026-12-05", "2026-12-12"]
    assert df.loc[0, "Neighborhood"] == "Upper East Side"  # from the ZIP
    assert df.loc[2, "Notes"] == "" and df.loc[2, "Flexibility"] == "Fixed"
    assert len(problems) == 1 and "date" in problems[0]


def test_times_sort_as_times():
    assert sorted(["13:30", "9:00", "9:30 AM"], key=records.sort_key) == ["9:00", "9:30 AM", "13:30"]


def test_client_book_remembers_latest_non_blank_details():
    book = records.client_book(_df(BASE))
    assert list(book) == ["Alder & Finch Studio", "Bluestem Analytics"]
    assert book["Alder & Finch Studio"]["Address"] == "222 E 79th St, NY 10075"  # latest visit had no address
    assert book["Alder & Finch Studio"]["Visits"] == 2
    assert book["Bluestem Analytics"]["Flexibility"] == "±15 min"


def test_fill_from_book_fills_blank_addresses_only():
    df = _df(BASE)
    out, n = records.fill_from_book(df, records.client_book(df))
    assert n == 1 and out.loc[2, "Address"] == "222 E 79th St, NY 10075"
    assert out.loc[1, "Address"] == "328 E 67th St, NY 10065"


def test_filters_narrow_step_by_step():
    df = _df(BASE)
    assert len(records.filter_visits(df, clients=["Alder & Finch Studio"])) == 2
    assert len(records.filter_visits(df, clients=["Alder & Finch Studio"], start=date(2026, 12, 6))) == 1
    assert len(records.filter_visits(df, text="signed forms")) == 1
    assert len(records.filter_visits(df, missing_address=True)) == 1
    assert len(records.filter_visits(df, neighborhoods=["Upper East Side"])) == 2


def test_edit_only_changed_fields_for_this_and_later_visits():
    df = _df(BASE)
    before = df.loc[0].to_dict()
    after = dict(before, Start="10:15 AM", Date="2027-01-01")
    changes = records.changes_between(before, after)
    assert set(changes) == {"Start", "Date"}
    out, n = records.apply_changes(df, 0, changes, records.SCOPES[1])
    assert n == 2
    assert list(out.loc[[0, 2], "Start"]) == ["10:15", "10:15"]
    assert list(out.loc[[0, 2], "Date"]) == ["2026-12-05", "2026-12-12"]  # a series never moves to one date
    assert out.loc[1, "Start"] == "13:30"  # other clients untouched

    out, n = records.apply_changes(df, 0, changes, records.SCOPES[0])
    assert n == 1 and out.loc[0, "Date"] == "2027-01-01" and out.loc[2, "Start"] == "09:00"


def test_remove_one_or_series():
    df = _df(BASE)
    assert len(records.remove(df, 0)[0]) == 2
    out, n = records.remove(df, 0, records.SCOPES[1])
    assert n == 2 and list(out["Client"]) == ["Bluestem Analytics"]


def test_openings_include_visits_without_neighborhood_and_never_crash():
    df = _df([
        {"Client": "A", "Date": "2026-12-05", "Start": "9:00 AM", "Duration (min)": 30, "Address": ""},
        {"Client": "B", "Date": "2026-12-05", "Start": "11:00", "Duration (min)": "", "Address": ""},
    ])
    gaps = records.openings(df)
    assert gaps and gaps[0]["Neighborhood"] == "Neighborhood not set" and gaps[0]["Opening"] == "90 minutes"


def test_clean_address_variants():
    # Public landmarks only (privacy/approved-locations.txt).
    assert geo.clean_address("222 E 79th St New York NY 10075") == "222 E 79th St, New York, NY 10075"
    assert geo.clean_address("200 Eastern Pkwy Brooklyn NY 11238") == "200 Eastern Pkwy, Brooklyn, NY 11238"
    assert geo.clean_address("36-01 35th Ave Queens NY 11106") == "36-01 35th Ave, Queens, NY 11106"
    # Street names that start like a unit ("Ste", "Fl") must survive unit removal.
    assert geo.clean_address("1 Steinway Pl Queens NY 11105") == "1 Steinway Pl, Queens, NY 11105"
    assert geo.clean_address("1027 Flatbush Ave Brooklyn NY 11226") == "1027 Flatbush Ave, Brooklyn, NY 11226"
    assert geo.clean_address("222 E 79th St Apt 4B, NY 10075") == "222 E 79th St, New York, NY 10075"
    assert geo.clean_address("222 E 79th St Fl 3, NY 10075") == "222 E 79th St, New York, NY 10075"
    assert geo.clean_address("328 E 67th St") == "328 E 67th St, Manhattan, New York, NY"


def _featured(today=date(2026, 12, 17)):
    df = sample_data.sample_week(today)
    return df, df[df["Date"] == today.isoformat()].sort_values("Start").reset_index(drop=True)


def test_featured_day_has_twelve_visits_four_per_neighborhood():
    _, day = _featured()
    assert len(day) == 12
    assert list(day["Neighborhood"]) == ["Lenox Hill"] * 4 + ["Yorkville"] * 4 + ["Carnegie Hill"] * 4
    assert day["Client"].is_unique


def _mins(hhmm):
    h, m = str(hhmm).split(":")
    return int(h) * 60 + int(m)


def test_featured_day_walks_fit_inside_each_group():
    _, day = _featured()
    pts = [geo.cross_street_point(*geo.parse_cross_street(a)) for a in day["Address"]]
    for i in range(1, 12):
        gap = _mins(day.at[i, "Start"]) - _mins(day.at[i - 1, "Start"]) - int(day.at[i - 1, "Duration (min)"])
        walk, known = geo.walk_minutes(pts[i - 1], pts[i])
        assert known and walk <= gap, (i, walk, gap)
        same_group = day.at[i, "Neighborhood"] == day.at[i - 1, "Neighborhood"]
        assert (walk <= 9) if same_group else (walk > 9), (i, walk)


def test_featured_day_keeps_the_recurring_dataset():
    today = date(2026, 12, 17)
    df, _ = _featured(today)
    later = df[df["Date"] > today.isoformat()]
    assert later["Date"].nunique() == 3 * 365
    assert later["Client"].nunique() == 18
    assert len(later) > 9000


def test_demo_clock_shows_a_day_in_progress():
    """At the simulated mid-morning time: some visits done, one underway, the rest still to come."""
    today = date(2026, 12, 17)
    _, day = _featured(today)
    from datetime import datetime, timedelta
    items = [{"kind": "start", "point": geo.cross_street_point(*geo.parse_cross_street(sample_data.SAMPLE_START)),
              "start": None, "end": None, "name": "Start of day"}]
    for _, r in day.iterrows():
        start = geo.parse_start(today, r["Start"])
        items.append({"kind": "stop", "name": r["Client"], "point": geo.cross_street_point(*geo.parse_cross_street(r["Address"])),
                      "start": start, "end": start + timedelta(minutes=int(r["Duration (min)"]))})
    states = geo.now_state(items, datetime.combine(today, sample_data.DEMO_CLOCK), geo.PACES["Steady"])["states"][1:]
    assert states.count("done") >= 3 and states.count("now") == 1
    assert states.index("now") == states.count("done")
    assert all(s in ("next", "later") for s in states[states.index("now") + 1:]) and len(states) - states.index("now") >= 6


def test_demo_link_starts_a_labelled_simulated_clock_and_the_sample_button_does_not():
    from streamlit.testing.v1 import AppTest
    import os
    app = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.py")
    at = AppTest.from_file(app, default_timeout=180)
    at.query_params["demo"] = "1"
    at.run()
    assert not at.exception
    assert at.session_state["nn_sim_shift"] is not None
    assert any("Simulated demonstration" in i.value for i in at.info)
    plain = AppTest.from_file(app, default_timeout=180)
    plain.run()
    plain.button(key="sample_main").click().run()
    assert not plain.exception
    assert plain.session_state["nn_sim_shift"] is None
    assert not any("Simulated" in i.value for i in plain.info)


def test_featured_day_markers_sit_on_their_own_streets():
    """No stop on the whole-day map is pushed aside to make room for another."""
    import map_svg
    today = date(2026, 12, 17)
    _, day = _featured(today)
    items = [{"kind": "start", "num": "", "name": "Start of day", "sub": "", "start": None, "end": None,
              "point": geo.cross_street_point(*geo.parse_cross_street(sample_data.SAMPLE_START))}]
    for i, r in day.iterrows():
        s = geo.parse_start(today, r["Start"])
        items.append({"kind": "stop", "num": str(i + 1), "name": r["Client"], "sub": r["Address"], "start": s, "end": s,
                      "point": geo.cross_street_point(*geo.parse_cross_street(r["Address"]))})
    layout = {}
    map_svg.render(items, None, None, geo.PACES["Steady"], "evening", ["later"] * len(items), None, layout=layout)
    assert all(v["x"] == v["ax"] and v["y"] == v["ay"] for v in layout["stops"].values())


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
