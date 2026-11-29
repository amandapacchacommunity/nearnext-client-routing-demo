"""A made-up week of visits for trying NearNext without uploading anything.

An independent professional's week of client visits around Manhattan, with invented
names and cross streets instead of real addresses, so the sample is safe to show anyone.
Dates are built around today, so the sample always has a "today" to watch live.
"""

from datetime import date, timedelta

import pandas as pd

import nearnext_geo as geo

SAMPLE_START = "E 75th St & 2nd Ave"

# (client, start, minutes, cross street, notes, flexibility, weekdays it happens: Mon=0)
_PATTERN = [
    ("Okafor household", "08:00", 45, "E 73rd St & 2nd Ave", "Weekly check-in", "Fixed", range(7)),
    ("Lindqvist office", "09:30", 60, "E 84th St & York Ave", "Admin and filing", "±30 min", (0, 2, 4)),
    ("Ramos studio", "11:00", 90, "E 85th St & 3rd Ave", "Tech setup and troubleshooting", "±30 min", (1, 3)),
    ("Bennett residence", "13:30", 60, "E 86th St & 1st Ave", "Home office organizing", "±15 min", range(7)),
    ("Park & Vega", "15:00", 45, "E 79th St & 1st Ave", "Bookkeeping drop-off", "±15 min", (0, 2, 4, 5)),
    ("Cho household", "17:00", 30, "E 90th St & 2nd Ave", "Evening visit", "Fixed", range(7)),
    ("Delaney gallery", "12:00", 60, "W 75th St & West End Ave", "Inventory and event prep", "±30 min", (5, 6)),
    ("Rivera family", "18:30", 45, "E 81st St & Lexington Ave", "Household errands", "±15 min", (1, 3, 5, 6)),
]


def sample_week(today: date) -> pd.DataFrame:
    rows = []
    for offset in range(-3, 5):
        d = today + timedelta(days=offset)
        for client, start, mins, where, notes, flex, days in _PATTERN:
            if d.weekday() in days:
                rows.append({"Client": client, "Date": d.isoformat(), "Start": start, "Duration (min)": mins,
                             "Address": where,
                             "Neighborhood": geo.neighborhood_for_cross(*geo.parse_cross_street(where)), "Notes": notes, "Flexibility": flex})
    df = pd.DataFrame(rows)
    return df.sort_values(["Date", "Start"]).reset_index(drop=True)
