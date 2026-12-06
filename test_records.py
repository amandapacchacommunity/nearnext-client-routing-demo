"""Checks for the pure-Python helpers. Run with:  python -m pytest -q   (or  python test_records.py)"""

from datetime import date

import pandas as pd

import nearnext_geo as geo
import records


def _df(rows):
    return records.normalize(pd.DataFrame(rows))[0]


BASE = [
    {"Client": "Okafor", "Date": "2026-12-05", "Start": "9:00", "Duration (min)": 45,
     "Address": "217 E 85th St, NY 10028", "Neighborhood": "", "Notes": "", "Flexibility": "Fixed"},
    {"Client": "Bennett", "Date": "12/5/2026", "Start": "1:30 PM", "Duration (min)": 60,
     "Address": "303 E 90th St, NY 10128", "Neighborhood": "Upper East Side", "Notes": "Key with doorman",
     "Flexibility": "±15 min"},
    {"Client": "Okafor", "Date": "2026-12-12", "Start": "09:00", "Duration (min)": 45,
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
    assert list(book) == ["Bennett", "Okafor"]
    assert book["Okafor"]["Address"] == "217 E 85th St, NY 10028"  # latest visit had no address
    assert book["Okafor"]["Visits"] == 2
    assert book["Bennett"]["Flexibility"] == "±15 min"


def test_fill_from_book_fills_blank_addresses_only():
    df = _df(BASE)
    out, n = records.fill_from_book(df, records.client_book(df))
    assert n == 1 and out.loc[2, "Address"] == "217 E 85th St, NY 10028"
    assert out.loc[1, "Address"] == "303 E 90th St, NY 10128"


def test_filters_narrow_step_by_step():
    df = _df(BASE)
    assert len(records.filter_visits(df, clients=["Okafor"])) == 2
    assert len(records.filter_visits(df, clients=["Okafor"], start=date(2026, 12, 6))) == 1
    assert len(records.filter_visits(df, text="doorman")) == 1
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
    assert n == 2 and list(out["Client"]) == ["Bennett"]


def test_openings_include_visits_without_neighborhood_and_never_crash():
    df = _df([
        {"Client": "A", "Date": "2026-12-05", "Start": "9:00 AM", "Duration (min)": 30, "Address": ""},
        {"Client": "B", "Date": "2026-12-05", "Start": "11:00", "Duration (min)": "", "Address": ""},
    ])
    gaps = records.openings(df)
    assert gaps and gaps[0]["Neighborhood"] == "Neighborhood not set" and gaps[0]["Opening"] == "90 minutes"


def test_clean_address_variants():
    assert geo.clean_address("217 E 85th St New York NY 10028") == "217 E 85th St, New York, NY 10028"
    assert geo.clean_address("123 New York Ave Brooklyn NY 11216") == "123 New York Ave, Brooklyn, NY 11216"
    assert geo.clean_address("30-12 Steinway St Queens NY 11103") == "30-12 Steinway St, Queens, NY 11103"
    assert geo.clean_address("217 E 85th St Apt 4B, NY 10028") == "217 E 85th St, New York, NY 10028"
    assert geo.clean_address("303 E 90th St") == "303 E 90th St, Manhattan, New York, NY"


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
