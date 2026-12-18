# NearNext

<a href="https://amandapacchacommunity.github.io/resume2026/portfolio.html"><img src="assets/amanda-paccha-mark.svg" alt="Amanda Paccha logo" width="24" height="24" align="absmiddle"></a> by [Amanda Paccha](https://amandapacchacommunity.github.io/resume2026/portfolio.html). See more of my work in the [portfolio](https://amandapacchacommunity.github.io/resume2026/portfolio.html).

NearNext is a client scheduling and route-planning application for professionals who visit clients across Manhattan. It shows the day on a map, estimates walking time between visits, and finds room for new clients nearby. Built with Streamlit.

## Design and Development

NearNext was conceived and designed by Amanda Paccha to address real-world scheduling, route planning and operational coordination challenges. Amanda defined the product requirements, workflow logic, privacy safeguards and user experience, and directed iterative development and testing. Software implementation was AI-assisted using Claude Code.

All demonstration data is fictional.

## Run locally

1. Install Python 3.10 or newer.
2. In this folder, run:

   `pip install -r requirements.txt`

3. Start the app:

   `streamlit run app.py`

## Current prototype

- **Save my work:** one button downloads every visit as a CSV; import it next time to pick up where you left off. A reminder appears when you have unsaved changes.
- **Remembered clients:** pick a client you've added before from the drop-down and their address, usual time, length, flexibility and notes fill in. Pasted rows and imports with a blank address get it filled in for known clients.
- **Find and change visits:** narrow the list by client, neighborhood, dates, search text or missing address; pick a visit; change only what you want, for that visit or for this and later visits for that client; or remove it.
- **Not on map flag:** any address NearNext couldn't find is named under the map and tagged in the day list, with how to fix it. Addresses typed without commas, and Brooklyn, Queens, Bronx and Staten Island addresses, now look up correctly.
- **Map first:** the day's map sits right under the date picker; the day's numbers follow it.
- Add appointments with client, date, time, duration, address, neighborhood, notes, and flexibility.
- Set a temporary starting point for the day (address or cross street, e.g. "E 80th & York").
- **Add appointments three ways:** one at a time (with **Repeat**: every day, weekdays, weekly or every 2 weeks until a date, on any days of the week you pick, e.g. Tue and Thu), **Several at once** in a table you can type or paste spreadsheet rows into, or **import** a CSV or calendar file (.ics from Google Calendar, Apple Calendar, Outlook or a booking platform; repeats expanded up to 120 days ahead).
- **Evening Stage map** (or Daylight): your clients in the spotlight, a live clock, and a dot showing where you should be right now on today's map, updated every minute. Step through the day one leg at a time.
- **Share your availability:** a link for clients showing where you'll be by block (e.g. “on 1st Ave between 87th & 88th St”) and your open windows. No names, addresses or notes, and nothing stored on a server: it's all inside the link.
- **Weather:** hourly rain chance and temperature from the National Weather Service under the time slider, with an umbrella note on rainy walks.
- **Look-ahead slider:** drag through the day like an hourly forecast (the map follows as you drag) to see where you'll be at any time; tap Now to return.
- **Try it with sample data:** fictional businesses placed near public landmarks on the Upper East Side. Today is a planned sample day of 12 appointments, four each in Lenox Hill, Yorkville and Carnegie Hill; the rest of the three years follows a recurring weekly pattern. Opening the app with `?demo=1` loads it straight away, with a simulated clock that starts at 10:55 AM so the day is already in progress (marked SIMULATED on the map). Everywhere else the clock is the real New York time.
- **Stops stay in the order you schedule.** NearNext estimates walks and flags tight connections; it does not group appointments or reorder your day automatically.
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

## Tests

The planning logic has no Streamlit dependency and can be checked on its own:

`python test_records.py` (or `python -m pytest -q`)

## Design

All visual styling lives in `brand.py` (palette, type, icons, page fragments) and `.streamlit/config.toml` (theme for Streamlit's built-in widgets). App logic in `app.py` only calls these for display.

- **Palette — Juniper & Copper:** paper `#F7F3EC`, ink `#1E2A27`, juniper `#2E5A4C` (actions, route line), copper `#B4673F` (accent, start point), sage `#5F8460` (openings).
- **Type:** Fraunces for the wordmark and headings, DM Sans for everything else (loaded from Google Fonts in the browser; no Python dependency).
- **Map colors** for future live maps are defined in `brand.MAP_COLORS`.

## Watchlist

See [WATCHLIST.md](WATCHLIST.md) for known risks and ideas.

## Privacy

Real client data never goes into Git. Sample, example and test data use fictional businesses at public landmarks, and a privacy check runs before every commit and push. See [PRIVACY.md](PRIVACY.md).

## Important limitations

This is an early prototype. Appointment data is held in the active Streamlit session; it is not yet saved to a private database. Transit (bus and subway) times, automatic route reordering, calendar sync, and multi-user accounts are not implemented yet. Walking times are estimates. Do not enter sensitive client information until private persistent storage and access controls are added.

## CSV import columns

`Client, Date, Start, Duration (min), Address, Neighborhood`

Optional columns: `Notes`, `Flexibility` (`Fixed`, `±15 min`, `±30 min`, `±60 min`). Dates should use `YYYY-MM-DD`; times should use 24-hour `HH:MM`.
