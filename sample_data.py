"""Three years of fictional recurring appointments for the public NearNext demo.

All client names and locations are invented. Locations use Manhattan cross streets,
not private residences or exact client addresses. The schedule begins on the selected
demo start date and runs for three years so visitors can explore different days.
"""

from datetime import date, timedelta

import pandas as pd

import nearnext_geo as geo

SAMPLE_START = "E 75th St & 2nd Ave"

# (client, start, minutes, cross street, notes, flexibility, weekdays: Mon=0)
# Deliberately varied across neighborhoods, times, and repeat patterns.
_PATTERN = [
    ("Okafor household", "08:00", 45, "E 73rd St & 2nd Ave", "Weekly household check-in", "Fixed", (0, 2, 4, 6)),
    ("Lindqvist office", "09:00", 60, "E 84th St & York Ave", "Admin and filing", "±30 min", (0, 2, 4)),
    ("Ramos studio", "10:30", 90, "E 85th St & 3rd Ave", "Tech setup and troubleshooting", "±30 min", (1, 3)),
    ("Bennett residence", "12:00", 60, "E 86th St & 1st Ave", "Home office organizing", "±15 min", (0, 1, 3, 5)),
    ("Park & Vega", "14:00", 45, "E 79th St & 1st Ave", "Bookkeeping drop-off", "±15 min", (0, 2, 4, 5)),
    ("Cho household", "17:00", 30, "E 90th St & 2nd Ave", "Evening visit", "Fixed", (1, 3, 5, 6)),
    ("Delaney gallery", "11:30", 60, "W 75th St & West End Ave", "Inventory and event prep", "±30 min", (5, 6)),
    ("Rivera family", "18:00", 45, "E 81st St & Lexington Ave", "Household errands", "±15 min", (1, 3, 5, 6)),
    ("Morgan workspace", "08:30", 60, "E  Madison St & 2nd Ave", "Workspace reset", "±30 min", (1, 4)),
    ("Patel household", "13:00", 45, "E 68th St & Madison Ave", "Weekly appointment", "±15 min", (0, 3)),
    ("Ellis & Co.", "15:30", 75, "E 34th St & Park Ave", "Office support", "±30 min", (1, 2, 4)),
    ("Foster residence", "16:00", 30, "E 96th St & Lexington Ave", "Afternoon check-in", "Fixed", (0, 2, 5)),
]


def sample_week(today: date) -> pd.DataFrame:
    """Return three years of fictional recurring visits, starting today."""
    rows = []
    for offset in range(0, 3 * 365 + 1):
        d = today + timedelta(days=offset)
        for client, start, mins, where, notes, flex, days in _PATTERN:
            if d.weekday() in days:
                cross = geo.parse_cross_street(where)
                neighborhood = geo.neighborhood_for_cross(*cross) if cross else ""
                rows.append({
                    "Client": client,
                    "Date": d.isoformat(),
                    "Start": start,
                    "Duration (min)": mins,
                    "Address": where,
                    "Neighborhood": neighborhood,
                    "Notes": notes,
                    "Flexibility": flex,
                })
    df = pd.DataFrame(rows)
    return df.sort_values(["Date", "Start", "Client"]).reset_index(drop=True)
