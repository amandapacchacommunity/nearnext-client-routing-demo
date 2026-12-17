"""NearNext visual identity.

Presentation only: colors, type, icons and small HTML fragments used by app.py.
Nothing in here touches scheduling, import, or openings logic.
"""

from html import escape

# ---------------------------------------------------------------------------
# Palette — "Juniper & Copper"
# Warm paper surfaces, a deep juniper green for action, copper for "next".
# ---------------------------------------------------------------------------
PALETTE = {
    "paper": "#F7F3EC",       # app background
    "linen": "#EFE8DC",       # sidebar / secondary surfaces
    "card": "#FFFDF9",        # cards, inputs
    "line": "#E3DACB",        # hairlines and borders
    "ink": "#1E2A27",         # primary text
    "ink_soft": "#55615C",    # secondary text
    "muted": "#8A918C",       # captions, labels
    "juniper": "#2E5A4C",     # primary actions, route line
    "juniper_deep": "#1F3F35",
    "juniper_wash": "#E4ECE7",
    "copper": "#B4673F",      # accent, the "Next" in NearNext, start point
    "copper_wash": "#F4E6DC",
    # Status
    "open": "#5F8460",        # openings / available
    "open_wash": "#E6EEE1",
    "caution": "#A67A22",
    "caution_wash": "#F5ECD6",
    "alert": "#A6473A",
    "alert_wash": "#F4E1DC",
}

# Map colors, for when live maps are added: keep routes and pins on-brand.
MAP_COLORS = {
    "route_line": PALETTE["juniper"],
    "start_pin": PALETTE["copper"],
    "stop_pin": PALETTE["ink"],
    "opening_area": PALETTE["open"],
    "base_tint": PALETTE["paper"],
}

TAGLINE = "Know who’s nearby. Know where to go next."
MAKER_URL = "https://amandapacchacommunity.github.io/resume2026/portfolio.html"
DESCRIPTOR = "CLIENTS · ROUTES · OPPORTUNITIES"

# ---------------------------------------------------------------------------
# Icons — thin-line, 24px grid, drawn to share one stroke weight.
# ---------------------------------------------------------------------------
_ICON_PATHS = {
    "mark": '<circle cx="6" cy="17" r="2.4"/><circle cx="18" cy="7" r="2.4" fill="currentColor" stroke="none"/>'
            '<path d="M7.8 15.4C10 10.5 12.6 8.6 15.6 7.6" stroke-dasharray="0.1 2.6"/>',
    "start": '<path d="M4 11.5 12 5l8 6.5"/><path d="M6.5 10v8.5h11V10"/><path d="M10.5 18.5v-4.5h3v4.5"/>',
    "import": '<path d="M12 4v10"/><path d="m8 10.5 4 4 4-4"/><path d="M5 15.5v3h14v-3"/>',
    "add": '<rect x="4" y="5.5" width="16" height="14" rx="2.5"/><path d="M4 10h16"/><path d="M8.5 3.5v3M15.5 3.5v3"/>'
           '<path d="M12 12.5v5M9.5 15h5"/>',
    "route": '<circle cx="6" cy="6" r="2"/><circle cx="18" cy="18" r="2"/>'
             '<path d="M8 6h6.5a3.5 3.5 0 0 1 0 7h-5a3.5 3.5 0 0 0 0 7H16"/>',
    "opening": '<circle cx="12" cy="12" r="8"/><path d="M12 7.5V12l3 2"/>',
    "pin": '<path d="M12 21s-6.5-6-6.5-11a6.5 6.5 0 0 1 13 0c0 5-6.5 11-6.5 11Z"/><circle cx="12" cy="10" r="2.3"/>',
    "clock": '<circle cx="12" cy="12" r="8"/><path d="M12 8v4l2.5 1.5"/>',
    "walk": '<circle cx="13" cy="4.5" r="1.6"/><path d="m9.5 21 2-6.5 2.5 2.5V21"/><path d="M8 11.5 10 8.5l3.5-.5 2 3 2.5 1"/><path d="M11.5 14.5 12.5 8"/>',
    "inquiry": '<circle cx="11" cy="11" r="6.5"/><path d="m16 16 4 4"/><path d="M11 8.5v5M8.5 11h5"/>',
    "people": '<circle cx="9" cy="8.5" r="3"/><path d="M3.5 19c.6-3 2.8-4.5 5.5-4.5s4.9 1.5 5.5 4.5"/><circle cx="17" cy="9.5" r="2.3"/><path d="M15.5 14.6c2.4.1 4.2 1.4 4.8 4"/>',
    "map": '<path d="M4 6.5 9 4.5l6 2 5-2v13l-5 2-6-2-5 2z"/><path d="M9 4.5v13M15 6.5v13"/>',
    "note": '<path d="M6 4.5h9l3 3v12H6z"/><path d="M9 11h6M9 14.5h4"/>',
    "save": '<path d="M5 4.5h11l3 3v12H5z"/><path d="M8 4.5v4.5h7V4.5"/><rect x="8" y="13" width="8" height="6.5" rx="1"/>',
    "edit": '<path d="M4.5 19.5h4l10-10-4-4-10 10z"/><path d="m12.5 7.5 4 4"/>',
}


def icon(name: str, size: int = 18, cls: str = "nn-ico") -> str:
    return (
        f'<svg class="{cls}" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        f'stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" '
        f'aria-hidden="true">{_ICON_PATHS[name]}</svg>'
    )


def _h(s: str) -> str:
    """Flatten HTML so Markdown never mistakes indentation for a code block."""
    return "".join(line.strip() for line in s.splitlines())


# ---------------------------------------------------------------------------
# Global stylesheet
# ---------------------------------------------------------------------------
P = PALETTE
CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,400;0,9..144,500;1,9..144,400;1,9..144,500&family=DM+Sans:opsz,wght@9..40,400;9..40,500;9..40,600&display=swap');

:root {{
  --nn-paper:{P['paper']}; --nn-linen:{P['linen']}; --nn-card:{P['card']}; --nn-line:{P['line']};
  --nn-ink:{P['ink']}; --nn-ink-soft:{P['ink_soft']}; --nn-muted:{P['muted']};
  --nn-juniper:{P['juniper']}; --nn-juniper-deep:{P['juniper_deep']}; --nn-juniper-wash:{P['juniper_wash']};
  --nn-copper:{P['copper']}; --nn-copper-wash:{P['copper_wash']};
  --nn-open:{P['open']}; --nn-open-wash:{P['open_wash']};
  --nn-caution:{P['caution']}; --nn-caution-wash:{P['caution_wash']}; --nn-alert:{P['alert']}; --nn-alert-wash:{P['alert_wash']};
  --nn-serif:'Fraunces', 'Iowan Old Style', Georgia, serif;
  --nn-sans:'DM Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  --nn-radius:14px;
  --nn-shadow:0 1px 2px rgba(30,42,39,.04), 0 6px 20px -12px rgba(30,42,39,.18);
}}

/* ---------- Base ---------- */
html, body, .stApp, [class*="st-"], button, input, textarea, select {{
  font-family: var(--nn-sans);
}}
/* Keep Streamlit's icon font intact */
[data-testid="stIconMaterial"], .material-symbols-rounded, span[translate="no"] {{
  font-family: 'Material Symbols Rounded' !important;
}}
.stApp {{ background: var(--nn-paper); color: var(--nn-ink); }}
[data-testid="stHeader"] {{ background: transparent; }}
.block-container, [data-testid="stMainBlockContainer"] {{
  max-width: 1180px; padding-top: 2.2rem; padding-bottom: 4rem;
}}
h1, h2, h3, h4 {{ font-family: var(--nn-serif); color: var(--nn-ink); font-weight: 500; letter-spacing: -0.01em; }}
p, li, label {{ color: var(--nn-ink); }}
[data-testid="stCaptionContainer"], .stCaption {{ color: var(--nn-muted); }}
hr {{ border-color: var(--nn-line) !important; }}
::selection {{ background: var(--nn-copper-wash); }}

/* ---------- Sidebar ---------- */
[data-testid="stSidebar"] {{ background: var(--nn-linen); border-right: 1px solid var(--nn-line); }}
[data-testid="stSidebar"] [data-testid="stSidebarContent"] {{ padding-top: .5rem; }}

/* ---------- Inputs ---------- */
[data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="select"] > div,
[data-testid="stNumberInputContainer"], .stTextInput input, .stDateInput input, .stTimeInput input {{
  background: var(--nn-card) !important; border-radius: 10px !important;
}}
[data-baseweb="input"], [data-testid="stNumberInputContainer"], [data-baseweb="select"] > div {{
  border: 1px solid var(--nn-line) !important;
}}
[data-baseweb="input"]:focus-within, [data-testid="stNumberInputContainer"]:focus-within {{
  border-color: var(--nn-juniper) !important; box-shadow: 0 0 0 3px var(--nn-juniper-wash) !important;
}}
[data-testid="stWidgetLabel"] p {{
  font-size: .8rem; font-weight: 500; color: var(--nn-ink-soft); letter-spacing: .01em;
}}

/* ---------- Buttons ---------- */
.stButton button, [data-testid="stFormSubmitButton"] button, [data-testid="stDownloadButton"] button {{
  border-radius: 999px; font-weight: 500; letter-spacing: .01em; padding: .55rem 1.2rem;
  border: 1px solid var(--nn-line); background: var(--nn-card); color: var(--nn-ink);
  transition: background .15s ease, border-color .15s ease, transform .15s ease;
}}
[data-testid="stFormSubmitButton"] button {{
  background: var(--nn-juniper); border-color: var(--nn-juniper); color: #fff;
}}
[data-testid="stFormSubmitButton"] button:hover {{ background: var(--nn-juniper-deep); border-color: var(--nn-juniper-deep); color: #fff; }}
[data-testid="stFormSubmitButton"] button p {{ color: #fff; }}
.stButton button:hover, [data-testid="stDownloadButton"] button:hover {{
  border-color: var(--nn-juniper); color: var(--nn-juniper);
}}
button:active {{ transform: translateY(1px); }}

/* ---------- Surfaces ---------- */
[data-testid="stForm"] {{
  background: var(--nn-card); border: 1px solid var(--nn-line); border-radius: var(--nn-radius);
  padding: 1.25rem 1.25rem .75rem; box-shadow: var(--nn-shadow);
}}
[data-testid="stMetric"] {{
  background: var(--nn-card); border: 1px solid var(--nn-line); border-radius: var(--nn-radius);
  padding: .9rem 1rem; box-shadow: var(--nn-shadow);
}}
[data-testid="stMetricLabel"] p {{
  font-size: .7rem; text-transform: uppercase; letter-spacing: .14em; color: var(--nn-muted); font-weight: 600;
}}
[data-testid="stMetricValue"] {{ font-family: var(--nn-serif); color: var(--nn-ink); font-size: 2rem; }}
[data-testid="stDataFrame"] {{ border: 1px solid var(--nn-line); border-radius: 12px; overflow: hidden; }}
[data-testid="stExpander"] details {{ border: 1px solid var(--nn-line); border-radius: 12px; background: var(--nn-card); }}
[data-testid="stExpander"] summary p {{ font-size: .85rem; color: var(--nn-ink-soft); }}
[data-testid="stFileUploaderDropzone"] {{
  background: var(--nn-card); border: 1px dashed #CFC4B2; border-radius: 12px;
}}
[data-testid="stAlert"] {{ border-radius: 12px; }}

/* ---------- Wordmark & hero ---------- */
.nn-wordmark {{ display:inline-flex; align-items:center; gap:.55rem; text-decoration:none; }}
.nn-wordmark .nn-mark {{ color: var(--nn-juniper); }}
.nn-wordmark .nn-mark svg circle[fill="currentColor"] {{ color: var(--nn-copper); }}
.nn-word {{ font-family: var(--nn-serif); font-weight: 500; letter-spacing: -0.02em; color: var(--nn-ink); line-height: 1; }}
.nn-word em {{ font-style: italic; font-weight: 400; color: var(--nn-copper); }}

.nn-hero {{
  display:flex; align-items:flex-end; justify-content:space-between; gap:1.5rem; flex-wrap:wrap;
  padding-bottom: 1.4rem; margin-bottom: 1.6rem; border-bottom: 1px solid var(--nn-line);
}}
.nn-hero .nn-word {{ font-size: 2.9rem; }}
.nn-descriptor {{
  font-size:.68rem; font-weight:600; letter-spacing:.28em; color: var(--nn-muted); margin: 0 0 .65rem 2px;
}}
.nn-tagline {{
  font-family: var(--nn-serif); font-style: italic; font-size: 1.12rem; color: var(--nn-ink-soft);
  margin: .55rem 0 0 2px;
}}
.nn-today {{ text-align:right; }}
.nn-today .nn-dow {{ font-size:.7rem; letter-spacing:.2em; text-transform:uppercase; color: var(--nn-muted); font-weight:600; }}
.nn-today .nn-date {{ font-family: var(--nn-serif); font-size:1.35rem; color: var(--nn-ink); }}

/* ---------- Section headers ---------- */
.nn-section {{ display:flex; align-items:center; gap:.6rem; margin: .2rem 0 .9rem; }}
.nn-section .nn-badge-ico {{
  width:32px; height:32px; border-radius:10px; display:grid; place-items:center;
  background: var(--nn-juniper-wash); color: var(--nn-juniper); flex: none;
}}
.nn-section h3 {{ margin:0; padding:0; font-size:1.3rem; }}
.nn-section .nn-sub {{ font-size:.82rem; color: var(--nn-muted); margin-top:1px; }}
.nn-side .nn-section h3 {{ font-size:1.08rem; }}
.nn-side .nn-section .nn-badge-ico {{ background: var(--nn-card); }}

/* ---------- Route list ---------- */
.nn-route {{ position:relative; margin: .4rem 0 1.1rem; }}
.nn-stop {{
  position:relative; display:grid; grid-template-columns: 34px 1fr auto; gap: .2rem .9rem;
  padding: .85rem 1rem; background: var(--nn-card); border:1px solid var(--nn-line);
  border-radius: var(--nn-radius); margin-bottom:.55rem; box-shadow: var(--nn-shadow);
}}
.nn-stop:not(:last-child)::after {{
  content:""; position:absolute; left: calc(1rem + 16px); top: calc(.85rem + 30px); bottom: calc(-.55rem - .85rem);
  border-left: 1.5px dotted var(--nn-juniper); opacity:.55; z-index:0;
}}
.nn-num {{
  position:relative; z-index:1; width:32px; height:32px; border-radius:50%; display:grid; place-items:center;
  background: var(--nn-juniper); color:#fff; font-size:.8rem; font-weight:600;
}}
.nn-stop.is-start .nn-num {{ background: var(--nn-copper); }}
.nn-stop.is-start {{ background: var(--nn-copper-wash); border-color: #EBD3C3; box-shadow:none; }}
.nn-client {{ font-weight:600; color: var(--nn-ink); font-size:.98rem; line-height:1.3; }}
.nn-meta {{ display:flex; flex-wrap:wrap; gap:.25rem .9rem; font-size:.82rem; color: var(--nn-ink-soft); margin-top:.15rem; }}
.nn-meta span {{ display:inline-flex; align-items:center; gap:.3rem; }}
.nn-meta .nn-ico {{ color: var(--nn-muted); }}
.nn-time {{ font-family: var(--nn-serif); font-size:1.08rem; color: var(--nn-ink); text-align:right; white-space:nowrap; }}
.nn-dur {{ font-size:.75rem; color: var(--nn-muted); text-align:right; }}
.nn-chip {{
  display:inline-block; font-size:.7rem; font-weight:600; letter-spacing:.06em; text-transform:uppercase;
  padding:.18rem .55rem; border-radius:999px; background: var(--nn-juniper-wash); color: var(--nn-juniper);
}}

/* ---------- Openings ---------- */
.nn-openings {{ display:grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap:.8rem; margin-bottom: 1rem; }}
.nn-opening {{
  background: var(--nn-card); border:1px solid var(--nn-line); border-left: 3px solid var(--nn-open);
  border-radius: var(--nn-radius); padding: .95rem 1.05rem; box-shadow: var(--nn-shadow);
}}
.nn-opening .nn-status, .nn-share-row .nn-status {{
  display:inline-flex; align-items:center; gap:.35rem; font-size:.68rem; font-weight:600; letter-spacing:.12em;
  text-transform:uppercase; color: var(--nn-open); background: var(--nn-open-wash); padding:.2rem .55rem; border-radius:999px;
}}
.nn-opening .nn-window {{ font-family: var(--nn-serif); font-size:1.25rem; color: var(--nn-ink); margin:.55rem 0 .15rem; }}
.nn-opening .nn-where {{ font-size:.85rem; color: var(--nn-ink-soft); }}

/* ---------- Empty states & notes ---------- */
.nn-empty {{
  border:1px dashed #D3C8B6; border-radius: var(--nn-radius); padding: 1.6rem 1.2rem; text-align:center;
  color: var(--nn-ink-soft); background: rgba(255,253,249,.6); font-size:.92rem;
}}
.nn-empty .nn-ico {{ color: var(--nn-copper); margin-bottom:.4rem; }}
.nn-empty strong {{ display:block; font-family: var(--nn-serif); font-weight:500; font-size:1.1rem; color: var(--nn-ink); margin-bottom:.2rem; }}
.nn-footer {{
  margin-top: 2.5rem; padding-top: 1.2rem; border-top:1px solid var(--nn-line);
  display:flex; justify-content:space-between; align-items:center; gap:1rem; flex-wrap:wrap;
  font-size:.78rem; color: var(--nn-muted);
}}
.nn-footer .nn-word {{ font-size:1.05rem; }}
.nn-maker {{ display:inline-flex; align-items:center; gap:.4rem; margin-left:auto; font-size:.72rem; letter-spacing:.04em;
  color: var(--nn-ink-soft) !important; text-decoration:none !important; }}
.nn-maker:hover, .nn-maker:focus-visible {{ color: var(--nn-ink) !important; text-decoration:underline !important; }}
.nn-maker img {{ display:block; border-radius:50%; }}
.nn-footer p {{ margin:0; max-width: 640px; color: var(--nn-muted); }}
.nn-side-brand {{ padding: .2rem 0 1rem; margin-bottom: .6rem; border-bottom:1px solid var(--nn-line); }}
.nn-side-brand .nn-word {{ font-size:1.4rem; }}
.nn-side-brand .nn-descriptor {{ font-size:.58rem; margin:.45rem 0 0 2px; letter-spacing:.24em; }}

/* ---------- Walking legs ---------- */
.nn-route.has-legs .nn-stop::after {{ display:none; }}
.nn-route.has-legs .nn-stop {{ margin-bottom:0; }}
.nn-leg {{ position:relative; display:flex; align-items:center; flex-wrap:wrap; gap:.2rem .7rem; min-height:38px; padding: .3rem 0 .3rem calc(1rem + 40px); font-size:.8rem; color: var(--nn-ink-soft); }}
.nn-leg-line {{ position:absolute; left: calc(1rem + 15px); top:0; bottom:0; border-left: 1.5px dotted var(--nn-juniper); opacity:.6; }}
.nn-leg-text {{ display:inline-flex; align-items:center; gap:.35rem; }}
.nn-leg-text .nn-ico {{ color: var(--nn-juniper); }}
.nn-leg.is-active .nn-leg-text {{ color: var(--nn-copper); font-weight:600; }}
.nn-leg.is-active .nn-leg-line {{ border-left: 2px solid var(--nn-copper); opacity:1; }}
.nn-leg.is-tight .nn-leg-line {{ border-left-color: var(--nn-alert); }}
.nn-leg-warn {{ font-size:.7rem; font-weight:600; letter-spacing:.04em; color: var(--nn-alert); background: var(--nn-alert-wash); padding:.15rem .5rem; border-radius:999px; }}
.nn-faint {{ color: var(--nn-muted); font-style: italic; }}
.nn-tag {{ display:inline-block; margin-left:.45rem; vertical-align: 2px; font-size:.62rem; font-weight:600; letter-spacing:.08em; text-transform:uppercase; padding:.12rem .45rem; border-radius:999px; border:1px solid var(--nn-line); color: var(--nn-ink-soft); background: var(--nn-paper); }}
.nn-tag-steady {{ color: var(--nn-copper); border-color:#E7C9B6; background: var(--nn-copper-wash); }}
.nn-tag-unplaced {{ color:#8A2E1F; border-color:#E9B8AC; background:#FBEAE5; }}
.nn-tag-flex {{ color: var(--nn-juniper); border-color:#C9DAD1; background: var(--nn-juniper-wash); }}

/* ---------- Map ---------- */
.nn-stepcap {{ display:flex; flex-wrap:wrap; align-items:baseline; gap:.3rem .9rem; margin:.6rem 0 .2rem; }}
.nn-step-count {{ font-size:.66rem; font-weight:600; letter-spacing:.18em; text-transform:uppercase; color: var(--nn-muted); }}
.nn-step-route {{ font-family: var(--nn-serif); font-size:1.12rem; color: var(--nn-ink); }}
.nn-arrow {{ color: var(--nn-copper); padding: 0 .15rem; }}
.nn-step-walk {{ display:inline-flex; align-items:center; gap:.3rem; font-size:.82rem; color: var(--nn-ink-soft); }}
.nn-legend {{ display:flex; flex-wrap:wrap; gap:.4rem 1.1rem; font-size:.74rem; color: var(--nn-ink-soft); margin:.45rem 0 1rem; }}
.nn-legend span {{ display:inline-flex; align-items:center; gap:.35rem; }}
.nn-dot {{ width:10px; height:10px; border-radius:50%; display:inline-block; }}
.nn-dot-start {{ background: var(--nn-copper); }}
.nn-dot-stop {{ background: var(--nn-juniper); }}
.nn-dot-inq {{ background: transparent; border:2px solid var(--nn-copper); }}
.nn-line {{ width:18px; border-top:2px solid var(--nn-juniper); display:inline-block; }}
.nn-map {{ border-radius: var(--nn-radius); overflow:hidden; border:1px solid var(--nn-line); box-shadow: var(--nn-shadow); background:#FBF8F2; margin:.3rem 0 0; }}
.nn-map svg {{ display:block; width:100%; height:auto; }}

/* ---------- Inquiry ---------- */
.nn-inq-place {{ display:flex; align-items:center; flex-wrap:wrap; gap:.35rem; font-size:.88rem; color: var(--nn-ink); margin:.2rem 0 .8rem; }}
.nn-opening.is-caution {{ border-left-color: var(--nn-caution); }}
.nn-status-caution {{ color: var(--nn-caution) !important; background: var(--nn-caution-wash) !important; }}
.nn-opening .nn-where {{ margin-top:.15rem; }}
.nn-opening .nn-where .nn-ico {{ vertical-align:-2px; color: var(--nn-juniper); }}
.nn-shift {{ margin-top:.55rem; padding-top:.5rem; border-top:1px dashed var(--nn-line); font-size:.82rem; color: var(--nn-caution); }}

/* ---------- Shared availability (client view) ---------- */
.nn-share {{ display:flex; flex-direction:column; gap:.55rem; margin:1rem 0; }}
.nn-share-row {{ background: var(--nn-card); border:1px solid var(--nn-line); border-radius: var(--nn-radius); padding:.75rem 1rem; }}
.nn-share-row.is-open {{ border-left:3px solid var(--nn-open); }}
.nn-share-tag {{ font-size:.66rem; font-weight:600; letter-spacing:.12em; text-transform:uppercase; color: var(--nn-ink-soft); }}
.nn-share-when {{ font-family: var(--nn-serif); font-size:1.15rem; margin:.2rem 0 .1rem; color: var(--nn-ink); }}
.nn-share-where {{ font-size:.86rem; color: var(--nn-ink-soft); }}
.nn-share-where .nn-ico {{ vertical-align:-2px; color: var(--nn-juniper); }}
.nn-share-ask {{ margin:.6rem 0 0; font-family: var(--nn-serif); font-style: italic; color: var(--nn-ink-soft); }}

/* ---------- How-to ---------- */
.nn-howto {{ list-style:none; margin:.2rem 0 .4rem; padding:0; display:grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap:.8rem; }}
.nn-howto li {{ display:flex; gap:.7rem; align-items:flex-start; }}
.nn-howto-ico {{ flex:none; width:30px; height:30px; border-radius:9px; display:grid; place-items:center; background: var(--nn-juniper-wash); color: var(--nn-juniper); }}
.nn-howto b {{ display:block; font-size:.9rem; color: var(--nn-ink); }}
.nn-howto span {{ font-size:.82rem; color: var(--nn-ink-soft); line-height:1.4; }}

/* ---------- Evening stage (live map) ---------- */
.nn-stage {{ background:#141829; color:#F4EFE6; border-radius:20px; overflow:hidden; border:1px solid #2E3459; box-shadow: 0 18px 40px -24px rgba(20,24,41,.6); margin:.4rem 0 .2rem; }}
.nn-stage.is-day {{ background:#FBF8F2; color: var(--nn-ink); border-color: var(--nn-line); box-shadow: var(--nn-shadow); }}
.nn-stage-top {{ display:flex; justify-content:space-between; align-items:flex-end; gap:1rem; padding:16px 18px 10px; }}
.nn-stage-kicker {{ font-size:.66rem; font-weight:600; letter-spacing:.22em; color:#A6A9C8; }}
.nn-stage.is-day .nn-stage-kicker {{ color: var(--nn-ink-soft); }}
.nn-clock {{ font-family: var(--nn-serif); font-size:2.3rem; line-height:1; letter-spacing:-.02em; }}
.nn-clock small {{ font-family: var(--nn-sans); font-size:.72rem; font-weight:600; letter-spacing:.1em; color:#C4B5FD; margin-left:.25rem; }}
.nn-stage.is-day .nn-clock small {{ color: var(--nn-copper); }}
.nn-live {{ display:inline-flex; align-items:center; gap:.4rem; font-size:.66rem; font-weight:600; letter-spacing:.18em; color:#FF8A65; }}
.nn-live i {{ width:7px; height:7px; border-radius:50%; background:#FF5CA8; display:inline-block; }}
.nn-stage.is-day .nn-live {{ color: var(--nn-copper); }}
.nn-live.is-preview {{ color:#6FE3D3; }}
.nn-live.is-preview i {{ background:transparent; border:2px solid #6FE3D3; width:5px; height:5px; }}
.nn-stage.is-day .nn-live.is-preview {{ color: var(--nn-juniper); }}
.nn-stage.is-day .nn-live.is-preview i {{ border-color: var(--nn-juniper); }}
.nn-stage .nn-map {{ border:none; border-radius:0; box-shadow:none; margin:0; background:transparent; }}
.nn-now {{ margin:12px; padding:13px 15px; border-radius:16px; background:#1D2240; border:1px solid #2E3459; }}
.nn-stage.is-day .nn-now {{ background: var(--nn-card); border-color: var(--nn-line); }}
.nn-now-kicker {{ display:flex; align-items:center; gap:.45rem; font-size:.66rem; font-weight:600; letter-spacing:.18em; color:#FF8A65; }}
.nn-stage.is-day .nn-now-kicker {{ color: var(--nn-copper); }}
.nn-now-kicker i {{ width:8px; height:8px; border-radius:50%; background:#FF5CA8; display:inline-block; }}
.nn-now-title {{ font-family: var(--nn-serif); font-size:1.28rem; line-height:1.2; margin-top:.3rem; }}
.nn-now-detail {{ font-size:.84rem; color:#A6A9C8; margin-top:.15rem; }}
.nn-stage.is-day .nn-now-detail {{ color: var(--nn-ink-soft); }}
.nn-now-bar {{ height:4px; border-radius:2px; background:#2E3459; margin-top:.65rem; overflow:hidden; }}
.nn-stage.is-day .nn-now-bar {{ background: var(--nn-line); }}
.nn-now-bar span {{ display:block; height:4px; background:#6FE3D3; border-radius:2px; }}
.nn-stage.is-day .nn-now-bar span {{ background: var(--nn-juniper); }}
@keyframes nnYouPulse {{ 0% {{ r:9; opacity:.8; }} 100% {{ r:24; opacity:0; }} }}
.nn-you-pulse {{ animation: nnYouPulse 1.8s ease-out infinite; }}
@media (prefers-reduced-motion: reduce) {{ .nn-you-pulse {{ animation:none; opacity:0; }} }}
.nn-tag-state-done {{ color:#5B6162; background:#EEEBE5; }}
.nn-tag-state-now {{ color:#fff; background: var(--nn-ink); border-color: var(--nn-ink); }}
.nn-tag-state-next {{ color:#fff; background: var(--nn-copper); border-color: var(--nn-copper); }}
.nn-stop.is-done {{ opacity:.72; }}

/* ---------- iPhone & small screens ---------- */
@media (max-width: 640px) {{
  .block-container, [data-testid="stMainBlockContainer"] {{ padding: 1.2rem 1rem 3rem; }}
  .nn-hero {{ align-items:flex-start; gap:.9rem; padding-bottom:1.1rem; margin-bottom:1.2rem; }}
  .nn-hero .nn-word {{ font-size: 2.2rem; }}
  .nn-tagline {{ font-size: 1rem; }}
  .nn-descriptor {{ font-size:.6rem; letter-spacing:.22em; }}
  .nn-today {{ text-align:left; }}
  .nn-stop {{ grid-template-columns: 30px 1fr; padding: .8rem .85rem; }}
  .nn-stop .nn-when {{ grid-column: 2; display:flex; gap:.6rem; align-items:baseline; }}
  .nn-time, .nn-dur {{ text-align:left; }}
  .nn-num {{ width:28px; height:28px; }}
  .nn-stop:not(:last-child)::after {{ left: calc(.85rem + 14px); top: calc(.8rem + 26px); }}
  .nn-openings {{ grid-template-columns: 1fr; }}
  .nn-clock {{ font-size:1.9rem; }}
  .nn-stage-top {{ padding:14px 14px 8px; }}
  .nn-now {{ margin:10px; }}
  .nn-leg {{ padding-left: calc(.85rem + 36px); }}
  .nn-leg-line {{ left: calc(.85rem + 13px); }}
  [data-testid="stMetricValue"] {{ font-size: 1.6rem; }}
  [data-testid="stForm"] {{ padding: 1rem .9rem .5rem; }}
  /* 16px inputs stop iOS Safari from zooming on focus */
  input, textarea, select {{ font-size: 16px !important; }}
  .stButton button, [data-testid="stFormSubmitButton"] button, [data-testid="stDownloadButton"] button {{
    width: 100%; min-height: 46px;
  }}
}}
</style>
"""


# ---------------------------------------------------------------------------
# Fragments
# ---------------------------------------------------------------------------
def wordmark(size_cls: str = "") -> str:
    return _h(f"""
    <span class="nn-wordmark {size_cls}">
      <span class="nn-mark">{icon('mark', 30, 'nn-mark-svg')}</span>
      <span class="nn-word">Near<em>Next</em></span>
    </span>""")


def hero(today_dow: str, today_date: str) -> str:
    return _h(f"""
    <header class="nn-hero">
      <div>
        <div class="nn-descriptor">{DESCRIPTOR}</div>
        {wordmark()}
        <div class="nn-tagline">{TAGLINE}</div>
      </div>
      <div class="nn-today">
        <div class="nn-dow">{escape(today_dow)}</div>
        <div class="nn-date">{escape(today_date)}</div>
      </div>
    </header>""")


def sidebar_brand() -> str:
    return _h(f"""
    <div class="nn-side-brand">
      {wordmark()}
      <div class="nn-descriptor">{DESCRIPTOR}</div>
    </div>""")


def section(icon_name: str, title: str, sub: str = "", side: bool = False) -> str:
    sub_html = f'<div class="nn-sub">{escape(sub)}</div>' if sub else ""
    wrap_open, wrap_close = ('<div class="nn-side">', "</div>") if side else ("", "")
    return _h(f"""
    {wrap_open}
    <div class="nn-section">
      <div class="nn-badge-ico">{icon(icon_name, 18)}</div>
      <div><h3>{escape(title)}</h3>{sub_html}</div>
    </div>
    {wrap_close}""")


def empty(icon_name: str, title: str, body: str) -> str:
    return _h(f"""
    <div class="nn-empty">
      {icon(icon_name, 24)}
      <strong>{escape(title)}</strong>
      {escape(body)}
    </div>""")


def _clean(value) -> str:
    if value is None:
        return ""
    s = str(value).strip()
    return "" if s.lower() in {"nan", "none", "<na>", "nat"} else s


def _pretty_time(hhmm: str) -> str:
    try:
        h, m = (int(x) for x in hhmm.split(":")[:2])
        suffix = "AM" if h < 12 else "PM"
        return f"{(h % 12) or 12}:{m:02d} {suffix}"
    except Exception:
        return hhmm


def _pretty_duration(minutes) -> str:
    try:
        m = int(float(minutes))
    except Exception:
        return ""
    h, r = divmod(m, 60)
    if h and r:
        return f"{h} hr {r} min"
    return f"{h} hr" if h else f"{r} min"


def _walk_text(leg) -> str:
    """leg: dict(minutes, known, miles, tight, spare)."""
    if not leg:
        return ""
    if not leg.get("known"):
        return "Walk time unknown · no address"
    mins = leg["minutes"]
    if mins == 0:
        return "Same building or next door"
    mi = leg.get("miles")
    dist = f" · {mi:.1f} mi" if mi is not None and mi >= 0.1 else ""
    return f"{mins} min walk{dist}"


def route_list(day_rows, origin: str = "", legs=None, badges=None, active=None) -> str:
    """Itinerary view of an already sorted day. day_rows: iterable of dict-like rows.

    legs: optional list of walking legs between consecutive items (start of day counts as an item).
    badges: optional dict client -> list of (label, kind) chips.
    active: optional index of the highlighted leg.
    """
    items = []
    origin = _clean(origin)
    if origin:
        items.append(f"""
        <div class="nn-stop is-start">
          <div class="nn-num">{icon('start', 16)}</div>
          <div><div class="nn-client">Start of day</div>
            <div class="nn-meta"><span>{icon('pin', 14)}{escape(origin)}</span></div></div>
          <div class="nn-when"></div>
        </div>""")
    for i, row in enumerate(day_rows, start=1):
        raw_client = _clean(row.get("Client"))
        client = escape(raw_client)
        address = escape(_clean(row.get("Address")))
        hood = escape(_clean(row.get("Neighborhood")))
        notes = escape(_clean(row.get("Notes")))
        start = escape(_pretty_time(_clean(row.get("Start"))))
        dur = escape(_pretty_duration(row.get("Duration (min)")))
        chip = f'<span class="nn-chip">{hood}</span>' if hood else ""
        addr_html = f'<span>{icon("pin", 14)}{address}</span>' if address else '<span class="nn-faint">No address</span>'
        note_html = f'<span>{icon("note", 14)}{notes}</span>' if notes else ""
        row_badges = badges[i - 1] if isinstance(badges, list) and i - 1 < len(badges) else (
            badges.get(raw_client, []) if isinstance(badges, dict) else [])
        tags = "".join(f'<span class="nn-tag nn-tag-{escape(kind)}">{escape(label)}</span>'
                       for label, kind in row_badges)
        items.append(f"""
        <div class="nn-stop">
          <div class="nn-num">{i}</div>
          <div>
            <div class="nn-client">{client}{tags}</div>
            <div class="nn-meta">{chip}{addr_html}{note_html}</div>
          </div>
          <div class="nn-when"><div class="nn-time">{start}</div><div class="nn-dur">{dur}</div></div>
        </div>""")
    parts = [f'<div class="nn-route{" has-legs" if legs else ""}">']
    for idx, item in enumerate(items):
        parts.append(item)
        if legs and idx < len(items) - 1 and idx < len(legs):
            leg = legs[idx]
            cls = "nn-leg"
            if leg.get("tight"):
                cls += " is-tight"
            if active is not None and idx == active:
                cls += " is-active"
            extra = ""
            if leg.get("tight"):
                extra = f'<span class="nn-leg-warn">Tight · {leg.get("spare", 0)} min between visits</span>'
            parts.append(f'<div class="{cls}"><span class="nn-leg-line"></span>'
                         f'<span class="nn-leg-text">{icon("walk", 14)}{escape(_walk_text(leg))}</span>{extra}</div>')
    parts.append("</div>")
    return _h("".join(parts))


def stage(map_svg: str, clock: str = "", ampm: str = "", day_label: str = "", live=False,
          now: dict | None = None, evening: bool = True) -> str:
    """The map as the star: a clock on top, the map, then one line on what's happening now.

    live: True or "LIVE" for the live badge, "PREVIEW" while looking ahead with the slider.
    """
    badge = "LIVE" if live is True else (live or "")
    live_html = (f'<span class="nn-live{" is-preview" if badge == "PREVIEW" else ""}"><i></i>{escape(badge)}</span>'
                 if badge else "")
    clock_html = (f'<div class="nn-clock">{escape(clock)}<small>{escape(ampm)}</small></div>' if clock else "")
    now_html = ""
    if now and now.get("title"):
        now_html = (f'<div class="nn-now" role="status"><div class="nn-now-kicker"><i></i>{escape(now["kicker"])}</div>'
                    f'<div class="nn-now-title">{escape(now["title"])}</div>'
                    f'<div class="nn-now-detail">{escape(now["detail"])}</div>'
                    f'<div class="nn-now-bar" aria-hidden="true"><span style="width:{int(now["pct"])}%"></span></div></div>')
    return _h(f"""
    <section class="nn-stage{'' if evening else ' is-day'}" aria-label="Map of your day">
      <div class="nn-stage-top">
        <div><div class="nn-stage-kicker">{escape(day_label.upper())}</div>{live_html}</div>
        {clock_html}
      </div>
      <div class="nn-map">{map_svg}</div>
      {now_html}
    </section>""")


def step_caption(step_no: int, total: int, frm: str, to: str, leg) -> str:
    return _h(f"""
    <div class="nn-stepcap">
      <span class="nn-step-count">Step {step_no} of {total}</span>
      <span class="nn-step-route">{escape(frm)} <span class="nn-arrow">→</span> {escape(to)}</span>
      <span class="nn-step-walk">{icon('walk', 14)}{escape(_walk_text(leg))}</span>
    </div>""")


def map_legend(has_inquiry: bool = False, evening: bool = True, live: bool = False) -> str:
    """Every color is also named, so the map never relies on color alone."""
    c = ({"next": "#FF8A65", "later": "#C4B5FD", "done": "#6B7096", "you": "#FF5CA8", "route": "#6FE3D3"}
         if evening else
         {"next": "#B4673F", "later": "#2E5A4C", "done": "#A9AFA9", "you": "#C2185B", "route": "#B4673F"})
    you = f'<span><i class="nn-dot" style="background:{c["you"]}"></i>You, right now</span>' if live else ""
    inquiry = (f'<span><i class="nn-dot" style="border:2px dashed {c["next"]}"></i>New inquiry</span>'
               if has_inquiry else "")
    return _h(f"""
    <div class="nn-legend">
      {you}
      <span><i class="nn-dot" style="background:{c['next']}"></i>Next</span>
      <span><i class="nn-dot" style="background:{c['later']}"></i>Later</span>
      <span><i class="nn-dot" style="background:{c['done']}"></i>Done ✓</span>
      <span><i class="nn-line" style="border-top-color:{c['route']}"></i>Walk you're on</span>{inquiry}
    </div>""")


def fit_cards(fits, place_label: str, approximate: bool, fmt_time) -> str:
    """Inquiry results. fits: list from nearnext_geo.find_fits."""
    if not fits:
        return empty("opening", "No room on this day",
                     "Even with the flexibility you've set, there isn't a gap long enough "
                     "for the visit plus walking. Try another day or a shorter visit.")
    cards = []
    for f in fits[:6]:
        if f["status"] == "fits":
            status = f'<span class="nn-status">{icon("opening", 12)}Fits</span>'
            if f["latest"] < f["earliest"] or f["earliest"] == f["latest"]:
                window = f"Start at {fmt_time(f['earliest'])}"
            else:
                window = f"Start {fmt_time(f['earliest'])} – {fmt_time(f['latest'])}"
            extra = ""
            cls = "nn-opening"
        else:
            status = f'<span class="nn-status nn-status-caution">{icon("clock", 12)}Fits with a shift</span>'
            window = f"Start at {fmt_time(f['earliest'])}"
            moves = []
            for client, mins, meta in f["shift"]:
                loyal = meta.get("loyalty")
                who = escape(client) + (f" ({escape(loyal)})" if loyal else "")
                moves.append(f"move {who} {abs(mins)} min {'earlier' if mins < 0 else 'later'}")
            extra = f'<div class="nn-shift">If you {"; ".join(moves)}</div>'
            cls = "nn-opening is-caution"
        between = f"After {escape(f['after'])} · before {escape(f['before'])}"
        if f.get("day_label"):
            window = f"{escape(f['day_label'])} · {window}"
        walking = (f"{f['walk_in']} min there · {f['walk_out']} min on"
                   if f["before"] != "End of day" else f"{f['walk_in']} min walk there")
        est = ' <span class="nn-faint">· estimate</span>' if f["estimate"] else ""
        cards.append(f"""
        <div class="{cls}">
          {status}
          <div class="nn-window">{window}</div>
          <div class="nn-where">{between}</div>
          <div class="nn-where">{icon('walk', 13)} {walking} · adds {f['detour']} min walking{est}</div>
          {extra}
        </div>""")
    note = ("Placed from the cross street on the Manhattan grid, so times are close estimates."
            if approximate else "")
    head = (f'<div class="nn-inq-place">{icon("pin", 14)}{escape(place_label)}'
            f'{f"<span class=nn-faint> · {escape(note)}</span>" if note else ""}</div>')
    return _h(head + '<div class="nn-openings">' + "".join(cards) + "</div>")


def opening_cards(gaps) -> str:
    """gaps: list of dicts with Date, Neighborhood, Opening, From, Until."""
    cards = []
    for g in gaps:
        cards.append(f"""
        <div class="nn-opening">
          <span class="nn-status">{icon('opening', 12)}Opening · {escape(str(g['Opening']))}</span>
          <div class="nn-window">{escape(str(g['From']))} – {escape(str(g['Until']))}</div>
          <div class="nn-where">{escape(str(g['Neighborhood']))} · {escape(str(g['Date']))}</div>
        </div>""")
    return _h('<div class="nn-openings">' + "".join(cards) + "</div>")


def how_to() -> str:
    steps = [
        ("import", "Bring in your schedule", "Upload a CSV or calendar file in the side panel, add one visit (it can repeat), or paste many at once."),
        ("start", "Set where you start", "Home, a temporary stay, or a cross street like E 80th &amp; York."),
        ("route", "Read your day", "The map shows every stop and walk. Drag the time slider to look ahead; tap Now to come back."),
        ("edit", "Change and save", "Fix or remove a visit under Find and change visits, then tap Save my work to keep a copy."),
        ("inquiry", "Check a new client", "Type their cross street in New client inquiry to see where a visit fits on foot."),
    ]
    items = "".join(f'<li><span class="nn-howto-ico">{icon(ic, 16)}</span><div><b>{t}</b><span>{d}</span></div></li>'
                    for ic, t, d in steps)
    return _h(f'<ol class="nn-howto">{items}</ol>')


def share_header(who: str, day: str) -> str:
    return _h(f"""
    <header class="nn-hero">
      <div>
        <div class="nn-descriptor">{DESCRIPTOR}</div>
        {wordmark()}
        <div class="nn-tagline">{escape(who)}'s day · {escape(day)}</div>
      </div>
    </header>""")


def share_timeline(rows, fmt_time, who: str) -> str:
    """rows: (kind 'busy'|'open', start, end, where)."""
    parts = ['<div class="nn-share">']
    for kind, a, b, where in rows:
        when = f"{fmt_time(a)} – {fmt_time(b)}"
        if kind == "open":
            mins = int((b - a).total_seconds() // 60)
            dur = f"{mins // 60} hr {mins % 60} min" if mins >= 60 and mins % 60 else (
                f"{mins // 60} hr" if mins >= 60 else f"{mins} min")
            parts.append(f'<div class="nn-share-row is-open"><span class="nn-status">{icon("opening", 12)}Open · {dur}</span>'
                         f'<div class="nn-share-when">{escape(when)}</div>'
                         f'<div class="nn-share-where">{escape(where)}</div></div>')
        else:
            parts.append(f'<div class="nn-share-row"><span class="nn-share-tag">Booked</span>'
                         f'<div class="nn-share-when">{escape(when)}</div>'
                         f'<div class="nn-share-where">{icon("pin", 13)} {escape(where)}</div></div>')
    parts.append(f'<p class="nn-share-ask">Want a visit in one of the open windows? Reply to {escape(who)} to book.</p></div>')
    return _h("".join(parts))


def maker_mark() -> str:
    """A quiet signature: NearNext is one of Amanda Paccha's apps."""
    try:
        from pathlib import Path
        data = (Path(__file__).parent / "assets" / "amanda-paccha-mark.png").read_bytes()
        img = ('<img src="data:image/png;base64,' + __import__("base64").b64encode(data).decode()
               + '" alt="Amanda Paccha logo" width="18" height="18">')
    except Exception:
        img = ""
    return (f'<a class="nn-maker" href="{MAKER_URL}" target="_blank" rel="noopener" '
            f'aria-label="NearNext is made by Amanda Paccha">{img}<span>by Amanda Paccha</span></a>')


def footer(note: str) -> str:
    return _h(f"""
    <footer class="nn-footer">
      {wordmark()}
      <p>{escape(note)}</p>
      {maker_mark()}
    </footer>""")
