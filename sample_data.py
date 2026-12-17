"""Three years of fictional recurring appointments for the public NearNext demo.

The clients are fictional businesses, and every location is a cross street at a public
landmark (museums, libraries, parks, a transit hub), never a home or a real client.
Any resemblance to a real business is coincidental. Appointments are intentionally
staggered: many are 30-minute visits followed by travel, admin, or rest gaps, so the map
and nearby-opening tools have useful examples.
"""

from datetime import date, timedelta

import pandas as pd

import nearnext_geo as geo

SAMPLE_START = "E 86th St & Lexington Ave"  # 86th St subway station

# (client, start, minutes, cross street, notes, flexibility, weekdays: Mon=0)
# The day has several short visits with realistic buffers between them.
_PATTERN = [
    ("Alder & Finch Studio", "08:00", 30, "E 67th St & 2nd Ave", "Morning check-in", "Fixed", (0, 1, 2, 3, 4)),
    ("Bluestem Analytics", "09:00", 30, "E 79th St & 3rd Ave", "Regular visit", "±15 min", (0, 2, 4)),
    ("Copperline Media", "10:15", 30, "E 78th St & York Ave", "Weekly appointment", "±30 min", (1, 3, 5)),
    ("Dovetail Partners", "11:15", 30, "E 88th St & East End Ave", "Project support", "±15 min", (0, 1, 3, 4)),
    ("Eastgate Design Co.", "12:30", 30, "E 82nd St & 5th Ave", "Midday check-in", "Fixed", (0, 2, 4, 5)),
    ("Fernwood Consulting", "13:30", 30, "E 86th St & 5th Ave", "Regular visit", "±30 min", (1, 2, 3, 5)),
    ("Greyhaven Architects", "14:45", 30, "E 70th St & 5th Ave", "Afternoon appointment", "±15 min", (0, 2, 4)),
    ("Halcyon Print Works", "15:45", 30, "E 92nd St & Lexington Ave", "Afternoon check-in", "Fixed", (1, 3, 4, 5)),
    ("Ironbark Ventures", "17:00", 30, "E 89th St & 5th Ave", "Early evening visit", "±15 min", (0, 1, 2, 3, 4)),
    ("Jadeport Gallery", "18:00", 30, "E 91st St & 5th Ave", "Evening appointment", "±30 min", (1, 3, 5)),
    ("Kestrel Learning Lab", "08:30", 30, "E 68th St & Lexington Ave", "Morning visit", "±15 min", (1, 3)),
    ("Lumen & Lark Events", "10:00", 45, "E 42nd St & Park Ave", "Office support", "±30 min", (0, 2, 4)),
    ("Meridian Tile Co.", "11:45", 30, "E 103rd St & 5th Ave", "Regular check-in", "Fixed", (0, 2, 5)),
    ("Northfield Collective", "13:00", 30, "E 92nd St & 5th Ave", "Midday visit", "±15 min", (1, 3, 5)),
    ("Oakline Software", "14:15", 30, "W 79th St & Columbus Ave", "West Side appointment", "±30 min", (0, 4, 6)),
    ("Pinecrest Productions", "15:30", 30, "E 70th St & Park Ave", "Afternoon visit", "±15 min", (1, 3, 6)),
    ("Quillmark Publishing", "16:45", 30, "E 67th St & Park Ave", "Late-day appointment", "Fixed", (0, 2, 4)),
    ("Riverstone Advisory", "18:15", 30, "E 84th St & East End Ave", "Evening check-in", "±30 min", (2, 4, 6)),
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
