# NearNext

A lightweight client-day planner prototype built with Streamlit.

## Run locally

1. Install Python 3.10 or newer.
2. In this folder, run:

   `pip install -r requirements.txt`

3. Start the app:

   `streamlit run app.py`

## Current prototype

- Add appointments with client, date, time, duration, address, neighborhood, notes, and flexibility.
- Set a temporary starting point for the day (address or cross street, e.g. "E 80th & York").
- **Add appointments three ways:** one at a time (with **Repeat**: every day, weekdays, weekly or every 2 weeks until a date, on any days of the week you pick, e.g. Tue and Thu), **Several at once** in a table you can type or paste spreadsheet rows into, or **import** a CSV or calendar file (.ics from Google Calendar, Rover, Apple Calendar or Outlook; repeats expanded up to 120 days ahead).
- **Evening Stage map** (or Daylight): your clients in the spotlight, a live clock, and a dot showing where you should be right now on today's map, updated every minute. Step through the day one leg at a time.
- **Share your availability:** a link for clients showing where you'll be by block (e.g. “on 1st Ave between 87th & 88th St”) and your open windows. No names, addresses or notes, and nothing stored on a server: it's all inside the link.
- **Weather:** hourly rain chance and temperature from the National Weather Service under the time slider, with an umbrella note on rainy walks.
- **Look-ahead slider:** drag through the day like an hourly forecast (the map follows as you drag) to see where you'll be at any time; tap Now to return.
- **Try it with sample data:** a made-up week on the Upper East Side (invented names, cross streets), with today included.
- **Help built in:** a short how-to, an ⓘ tip on every control, a CSV template download, and Start over to clear everything.
- **Now card:** walking, with a client, or an open window with room for a nearby inquiry.
- Accessible: text 4.5:1 and map marks 3:1 contrast or better, every stop also labelled Done/Now/Next/Later, and the pulse stops for reduced-motion settings.
- **Walking time between stops**, with a "tight" warning when there isn't enough time to get there.
- **Flexibility per visit** (Fixed, ±15, ±30, ±60 min). Everything starts as Fixed.
- **New client inquiry:** enter a cross street or address, and NearNext shows where a visit fits on
  that day or across the next 7 days, including fits that work if a flexible visit moves.
- **Client loyalty:** Steady, Regular, or Occasional, based on how consistently each client books.
- View and download a selected day's schedule.
- Flag 60-minute-or-longer openings between appointments in the same neighborhood.

## How places and walking times work

- Street addresses are placed with NYC Planning's free [GeoSearch](https://geosearch.planninglabs.nyc/) service (no account or key).
  The street and ZIP are sent; apartment numbers are removed first.
- Manhattan cross streets are placed with a street-grid model (14th–125th St), since GeoSearch looks up addresses, not intersections.
- Walking time follows the street grid (up the avenue, then across the street) at the chosen pace,
  plus 3 minutes for doors and elevators. Stops without an address count as 15 minutes and are marked "unknown".
- The map is drawn by NearNext itself (`map_svg.py`): the Manhattan street grid, Central Park, the rivers, your stops and the walking route, in brand colors. No map service, API key, or graphics acceleration needed, so it works on any phone or laptop.

## Design

All visual styling lives in `brand.py` (palette, type, icons, page fragments) and `.streamlit/config.toml` (theme for Streamlit's built-in widgets). App logic in `app.py` only calls these for display.

- **Palette — Juniper & Copper:** paper `#F7F3EC`, ink `#1E2A27`, juniper `#2E5A4C` (actions, route line), copper `#B4673F` (accent, start point), sage `#5F8460` (openings).
- **Type:** Fraunces for the wordmark and headings, DM Sans for everything else (loaded from Google Fonts in the browser; no Python dependency).
- **Map colors** for future live maps are defined in `brand.MAP_COLORS`.

## Watchlist

See [WATCHLIST.md](WATCHLIST.md) for known risks and ideas.

## Important limitations

This is an early prototype. Appointment data is held in the active Streamlit session; it is not yet saved to a private database. Transit (bus and subway) times, automatic route reordering, calendar sync, and multi-user accounts are not implemented yet. Walking times are estimates. Do not enter sensitive client information until private persistent storage and access controls are added.

## CSV import columns

`Client, Date, Start, Duration (min), Address, Neighborhood`

Optional columns: `Notes`, `Flexibility` (`Fixed`, `±15 min`, `±30 min`, `±60 min`). Dates should use `YYYY-MM-DD`; times should use 24-hour `HH:MM`.
