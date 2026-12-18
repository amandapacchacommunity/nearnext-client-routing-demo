"""Three years of fictional recurring appointments for the public NearNext demo.

The clients are fictional businesses, and every location is a cross street near a public
landmark (museums, libraries, parks, a transit hub) or a major avenue corner, never a home
or a real client. Any resemblance to a real business is coincidental.

Today is a featured sample day: 12 appointments that were planned by hand in three
groups of four, in Lenox Hill, Yorkville and Carnegie Hill, with short walks inside each
group and a longer walk uptown between groups. NearNext keeps visits in the order they are
scheduled; it does not group or reorder them itself. Every other day uses the recurring
pattern below: staggered 30-minute visits followed by travel, admin, or rest gaps, so the
map and nearby-opening tools have useful examples.
"""

from datetime import date, time, timedelta

import pandas as pd

import nearnext_geo as geo

SAMPLE_START = "E 86th St & Lexington Ave"  # 86th St subway station

# Opening time of the simulated clock for ?demo=1 visitors: four visits done, one underway.
DEMO_CLOCK = time(10, 55)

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


# Today's featured day: (client, start, minutes, cross street, neighborhood, notes, flexibility).
# Planned so each group's walks fit the 10-minute gaps between its 25-minute visits, and spaced so no
# two stops share a spot on the whole-day map.
FEATURED_DAY = [
    ("Quillmark Publishing", "08:00", 25, "E 65th St & 5th Ave", "Lenox Hill", "Near Temple Emanu-El", "Fixed"),
    ("Alder & Finch Studio", "08:35", 25, "E 66th St & Park Ave", "Lenox Hill", "Near the Park Avenue Armory", "±15 min"),
    ("Greyhaven Architects", "09:10", 25, "E 68th St & Lexington Ave", "Lenox Hill", "Near Hunter College", "±15 min"),
    ("Pinecrest Productions", "09:45", 25, "E 70th St & Park Ave", "Lenox Hill", "Near Asia Society", "Fixed"),
    ("Bluestem Analytics", "10:45", 25, "E 84th St & York Ave", "Yorkville", "York Avenue corner", "Fixed"),
    ("Copperline Media", "11:20", 25, "E 87th St & 1st Ave", "Yorkville", "Near St. Joseph's Church", "±15 min"),
    ("Halcyon Print Works", "11:55", 25, "E 86th St & 2nd Ave", "Yorkville", "Near the 86th St subway station", "±30 min"),
    ("Ironbark Ventures", "12:30", 25, "E 90th St & 2nd Ave", "Yorkville", "Near Ruppert Park", "Fixed"),
    ("Fernwood Consulting", "13:30", 25, "E 92nd St & Lexington Ave", "Carnegie Hill", "Near the 92nd Street Y", "±15 min"),
    ("Eastgate Design Co.", "14:05", 25, "E 89th St & Park Ave", "Carnegie Hill", "Park Avenue corner", "Fixed"),
    ("Northfield Collective", "14:40", 25, "E 89th St & 5th Ave", "Carnegie Hill", "Near the Guggenheim Museum", "±30 min"),
    ("Dovetail Partners", "15:15", 25, "E 92nd St & 5th Ave", "Carnegie Hill", "Near the Jewish Museum", "Fixed"),
]


def featured_day(day: date) -> list[dict]:
    """The planned 12-appointment sample day, dated for `day`."""
    return [{
        "Client": client, "Date": day.isoformat(), "Start": start, "Duration (min)": mins,
        "Address": where, "Neighborhood": hood, "Notes": notes, "Flexibility": flex,
    } for client, start, mins, where, hood, notes, flex in FEATURED_DAY]


def sample_week(today: date) -> pd.DataFrame:
    """Return three years of fictional visits, starting with today's featured day."""
    rows = featured_day(today)
    for offset in range(1, 3 * 365 + 1):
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
