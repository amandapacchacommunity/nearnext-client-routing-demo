# NearNext watchlist

A running tab of what could go wrong and what to improve. Newest first within each section.
Updated with each change to the app.

## ⚠️ Watch closely (could cause real problems)

1. **Appointments disappear on refresh.** Data lives only in the open browser tab. Refreshing,
   closing the tab, an app update, or Streamlit putting the app to sleep clears it. *Workaround:* use
   **Save my work** (a reminder shows when there are unsaved changes) and import the file next time. *Fix:* private saved storage (needs a login so
   only you can see your clients).
2. **The app link is public.** Anyone with the link can open NearNext. They can't see your appointments
   (each visitor gets an empty session), but don't post the link publicly until there's a login.
   *Check:* Streamlit › Manage app › Settings › Sharing. Real client files never go into any Git repository,
   public or private (see PRIVACY.md); import them into the app instead.
3. **Client addresses leave the app for lookup.** The street and ZIP (not apartment numbers) go to NYC
   Planning's GeoSearch to place them on the map. Fine for a city service, but worth knowing.
4. **Imported visits often have no address.** Calendar and booking-platform exports frequently leave the
   location blank. Those visits can't go on the map, walking times to them count as 15 minutes, and openings
   near them can't be checked. *Fix:* fill addresses in the CSV; remembered clients fill in known addresses.
5. **Overlapping visits.** Imported calendars sometimes list two visits at the same time. NearNext marks the
   walk between them "Tight" but doesn't ask which comes first.

6a. **Shared links can be forwarded.** A client link shows blocks and times for one day (no names or
   addresses), but anyone holding it can see that. Share only with people you'd tell in person; make a
   new link each day. Old links keep working because everything is inside the link itself.
6b. **Weather comes from the National Weather Service** for Central Park, refreshed every 30 minutes.
   If the service is down, the rain strip just doesn't show. Forecasts cover about 7 days.

6c. **Hosting terms.** Streamlit's free Community Cloud is meant for non-commercial use. For day-to-day business
   use, run NearNext on your own computer or on paid hosting, and keep the public demo for demonstrations only.

## 🔍 Accuracy limits

6. **Walking times are estimates.** They follow the street grid at your chosen pace plus 3 minutes for
   doors. They don't know about construction, weather, park paths, or slow elevators.
7. **Cross streets work best from 14th to 125th St.** Below 14th (the Village, downtown) the grid bends;
   use full addresses there.
8. **Walking only.** No bus or subway times yet.
9. **"Nearby openings" still uses neighborhood, not walking time.** The newer *New client inquiry* is more
   accurate; the two should eventually become one.
10. **Free Streamlit apps go to sleep** after a few days without visits. The first visit after that takes
    a minute to wake up (and starts with empty data — see #1).

## ✨ Ideas to improve

- **Sign in + saved data** (together): needed before the owner view can remember clients between visits.
  Streamlit supports Google sign-in; it takes a one-time setup in Google Cloud.
- **Link expiry**: optionally make shared links stop working after the day ends.

- **Client address book**: done as a drop-down built from past visits; a separate editable client list could come next.
- **Move the most-used controls out of the side panel on iPhone** (start point, import), since the panel is
  hidden behind the › arrow.
- **Transit times** from free MTA data, for longer hops (e.g. Upper East Side → Upper West Side).
- **Suggest a better order** for the day when visits are flexible.
- **Text a client** an arrival time from the "now" card.
- **Weekly view**: a strip of seven small maps.

## ✅ Recently fixed

- Privacy: sample, example and test data now use fictional businesses at public landmarks; a privacy check runs before every commit and push (2026-12-16).
- Save my work, remembered clients with a drop-down, find-and-change visits (this or later visits), map first (2026-12-05).
- Addresses NearNext can't find are named under the map and tagged "Not on map" instead of vanishing (2026-12-05).
- Addresses without commas, other boroughs, and streets like Steinway or Flatbush (read as "Ste"/"Fl" units) now look up correctly (2026-12-05).
- CSV times like 9:30 AM and dates like 12/5/2026 are read on import; the day list sorts 9:00 before 13:30; Nearby openings no longer crashes or skips visits with no neighborhood (2026-12-05).
- Add visits one by one (with repeats), many at once in a paste-in table, or import calendar (.ics) files directly (2026-11-29).
- `?demo=1` opens NearNext with the sample week loaded (2026-11-29).
- Map now follows the slider while you drag; hourly rain and temperature from the National Weather Service (2026-11-28).
- Client share links: block-level places and open windows only, checked to contain no names or addresses (2026-11-28).
- Block wording reads the house number (222 E 79th → 79th St between 2nd & 3rd), not just the map estimate (2026-11-28).
- Added **Try it with sample data**: a week of fictional businesses, so the public link never shows real clients (2026-11-28).
- Re-uploading the same CSV no longer re-imports it on every click (2026-11-28).
- "Today" used the server's UTC clock and switched to tomorrow after 7 PM New York time (2026-11-28).
- Map was blank on laptop and iPhone; NearNext now draws its own map (2026-11-28).
- App crashed after an update until rebooted; updates now load without a reboot (2026-11-28).
- Suggested schedule shifts could make you late for the next visit; shifts now check both neighbors (2026-11-28).
