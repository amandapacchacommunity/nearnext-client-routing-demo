"""Three years of fictional recurring appointments for the public NearNext demo.

All client names are invented first-name/last-initial combinations. Locations use
Manhattan cross streets rather than private residences or exact client addresses.
Appointments are intentionally staggered: many are 30-minute visits followed by
travel, admin, or rest gaps, so the map and nearby-opening tools have useful examples.
"""

from datetime import date, timedelta

import pandas as pd

import nearnext_geo as geo

SAMPLE_START = "E 75th St & 2nd Ave"

# (client, start, minutes, cross street, notes, flexibility, weekdays: Mon=0)
# The day has several short visits with realistic buffers between them.
_PATTERN = [
    ("Maya R.", "08:00", 30, "E 73rd St & 2nd Ave", "Morning check-in", "Fixed", (0, 1, 2, 3, 4)),
    ("Oliver K.", "09:00", 30, "E 76th St & 3rd Ave", "Regular visit", "±15 min", (0, 2, 4)),
    ("Sofia M.", "10:15", 30, "E 81st St & York Ave", "Weekly appointment", "±30 min", (1, 3, 5)),
    ("Theo B.", "11:15", 30, "E 84th St & 2nd Ave", "Home support", "±15 min", (0, 1, 3, 4)),
    ("Nina C.", "12:30", 30, "E 79th St & Lexington Ave", "Midday check-in", "Fixed", (0, 2, 4, 5)),
    ("Leo D.", "13:30", 30, "E 86th St & 1st Ave", "Regular visit", "±30 min", (1, 2, 3, 5)),
    ("Ava P.", "14:45", 30, "E 68th St & Madison Ave", "Afternoon appointment", "±15 min", (0, 2, 4)),
    ("Ethan S.", "15:45", 30, "E 90th St & 2nd Ave", "Afternoon check-in", "Fixed", (1, 3, 4, 5)),
    ("Isla T.", "17:00", 30, "E 82nd St & 3rd Ave", "Early evening visit", "±15 min", (0, 1, 2, 3, 4)),
    ("Lucas W.", "18:00", 30, "E 72nd St & York Ave", "Evening appointment", "±30 min", (1, 3, 5)),
    ("Zoe H.", "08:30", 30, "E 65th St & 1st Ave", "Morning visit", "±15 min", (1, 3)),
    ("Caleb F.", "10:00", 45, "E 34th St & Park Ave", "Office support", "±30 min", (0, 2, 4)),
    ("Amara J.", "11:45", 30, "E 96th St & Lexington Ave", "Regular check-in", "Fixed", (0, 2, 5)),
    ("Finn L.", "13:00", 30, "E 87th St & Madison Ave", "Midday visit", "±15 min", (1, 3, 5)),
    ("Ruby G.", "14:15", 30, "W 75th St & West End Ave", "West Side appointment", "±30 min", (0, 4, 6)),
    ("Miles N.", "15:30", 30, "E 57th St & 2nd Ave", "Afternoon visit", "±15 min", (1, 3, 6)),
    ("Ivy A.", "16:45", 30, "E 70th St & Park Ave", "Late-day appointment", "Fixed", (0, 2, 4)),
    ("Jasper E.", "18:15", 30, "E 88th St & York Ave", "Evening check-in", "±30 min", (2, 4, 6)),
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
