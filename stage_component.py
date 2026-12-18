"""The live map panel that follows your finger.

Streamlit's own slider only reports where you let go, so this panel runs in the browser:
every minute of the day is worked out here in Python ahead of time (where you are, what's
happening, the weather), and a small script just looks up the minute under the slider.
No extra packages; it uses Streamlit's built-in components.html.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from html import escape

import map_svg
import nearnext_geo as geo

CHROME = {
    "evening": {"bg": "#141829", "text": "#F4EFE6", "muted": "#A6A9C8", "panel": "#1D2240", "line": "#2E3459",
                "accent": "#FF8A65", "you": "#FF5CA8", "track": "#2E3459", "fill": "#6FE3D3", "rain": "#6FE3D3",
                "preview": "#6FE3D3"},
    "daylight": {"bg": "#FBF8F2", "text": "#1E2A27", "muted": "#55615C", "panel": "#FFFDF9", "line": "#E3DACB",
                 "accent": "#B4673F", "you": "#C2185B", "track": "#E3DACB", "fill": "#2E5A4C", "rain": "#4A7FA0",
                 "preview": "#2E5A4C"},
}


def _clock(dt: datetime) -> tuple[str, str]:
    return dt.strftime("%I:%M").lstrip("0"), dt.strftime("%p")


def build(items, day, lo: datetime, hi: datetime, pace: float, theme: str, inquiry=None,
          weather: dict | None = None, is_today: bool = False, follow: bool = True,
          now: datetime | None = None, day_label: str = "", rest_states=None, live_label: str = "LIVE") -> str:
    fr = map_svg.frame(items, None, inquiry)
    svgs, svg_index = [], {}

    def svg_for(states):
        key = tuple(states)
        if key not in svg_index:
            svg_index[key] = len(svgs)
            svgs.append(map_svg.render(items, None, inquiry, pace, theme, list(states), None))
        return svg_index[key]

    weather = weather or {}
    cards, card_index, minutes = [], {}, []
    t = lo
    while t <= hi:
        ns = geo.now_state(items, t, pace)
        k = svg_for(ns["states"])
        w = weather.get(t.hour)
        detail = ns["detail"]
        if w and w.get("rain", 0) >= 50 and ns.get("phase") in ("walk", "free", "home"):
            detail += " · rain likely, bring an umbrella"
        card = (ns["kicker"], ns["title"], detail, ns["pct"])
        if card not in card_index:
            card_index[card] = len(cards)
            cards.append(card)
        if ns["walker"]:
            x, y = map_svg.project(fr, ns["walker"])
            xy = [round(x, 1), round(y, 1)]
        else:
            xy = None
        c, ap = _clock(t)
        wx = (f"{w['temp']}° · {w['rain']}% rain" + (f" · {w['humidity']}% humid" if w.get("humidity") is not None else "")
              if w and w.get("temp") is not None else "")
        minutes.append([k, xy, c, ap, card_index[card], wx, (w or {}).get("sky", "")])
        t += timedelta(minutes=1)

    rest_k = svg_for(rest_states) if rest_states is not None else None
    now_index = None
    if is_today and now is not None:
        now_index = max(0, min(len(minutes) - 1, int((now - lo).total_seconds() // 60)))

    # Hourly rain strip under the slider
    total = max(1, (hi - lo).total_seconds() / 60)
    bars, temps = [], []
    h = lo.replace(minute=0)
    while h <= hi:
        w = weather.get(h.hour) if h.date() == day else None
        x0 = max(0.0, (h - lo).total_seconds() / 60 / total * 100)
        x1 = min(100.0, (h + timedelta(hours=1) - lo).total_seconds() / 60 / total * 100)
        if w and x1 > x0:
            rain = max(0, min(100, w.get("rain", 0)))
            bars.append(f'<div class="bar" style="left:{x0:.2f}%;width:{max(0.3, x1 - x0 - 0.4):.2f}%;'
                        f'height:{max(2, rain * 0.26):.1f}px;opacity:{0.35 + rain / 160:.2f}" '
                        f'title="{h:%-I %p}: {w.get("temp", "")}°, {rain}% rain, {escape(w.get("sky", ""))}"></div>')
            if h.hour % 3 == 0 and w.get("temp") is not None and 4 < x0 < 92:
                temps.append(f'<span class="temp" style="left:{x0:.2f}%">{w["temp"]}°</span>')
        h += timedelta(hours=1)
    has_weather = bool(bars)

    C = CHROME.get(theme, CHROME["evening"])
    data = {"svgs": svgs, "m": minutes, "cards": cards, "rest": rest_k, "now": now_index,
            "live": bool(is_today and follow), "today": bool(is_today), "liveLabel": live_label}
    lo_label, hi_label = _clock(lo), _clock(hi)
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,400;0,9..144,500;1,9..144,400&family=DM+Sans:opsz,wght@9..40,400;9..40,500;9..40,600&display=swap">
<style>
*{{box-sizing:border-box}}
body{{margin:0;font-family:'DM Sans',-apple-system,BlinkMacSystemFont,sans-serif;background:transparent;color:{C['text']}}}
.stage{{background:{C['bg']};border:1px solid {C['line']};border-radius:20px;overflow:hidden}}
.top{{display:flex;justify-content:space-between;align-items:flex-end;padding:14px 16px 8px;gap:12px}}
.kick{{font-size:10.5px;font-weight:600;letter-spacing:.2em;color:{C['muted']};text-transform:uppercase}}
.badge{{display:inline-flex;align-items:center;gap:6px;font-size:10.5px;font-weight:600;letter-spacing:.18em;color:{C['accent']};margin-top:4px;min-height:14px}}
.badge i{{width:7px;height:7px;border-radius:50%;background:{C['you']};display:inline-block}}
.badge.preview{{color:{C['preview']}}}.badge.preview i{{background:transparent;border:2px solid {C['preview']};width:5px;height:5px}}
.clock{{font-family:Fraunces,Georgia,serif;font-size:34px;line-height:1;letter-spacing:-.02em;text-align:right}}
.clock small{{font-family:'DM Sans',sans-serif;font-size:11px;font-weight:600;letter-spacing:.1em;color:{C['accent']};margin-left:3px}}
.wx{{font-size:11.5px;color:{C['muted']};text-align:right;margin-top:4px;min-height:14px}}
.map{{position:relative;width:100%;aspect-ratio:460/320;max-height:440px;margin:0 auto;background:{C['bg']}}}
.map>div,.map>svg{{position:absolute;inset:0;width:100%;height:100%}}
.map{{max-width:calc(440px * 460 / 320)}}
.map svg{{width:100%;height:100%}}
.you-pulse{{animation:pulse 1.8s ease-out infinite;transform-box:fill-box;transform-origin:center}}
@keyframes pulse{{0%{{r:8;opacity:.85}}100%{{r:22;opacity:0}}}}
@media (prefers-reduced-motion:reduce){{.you-pulse{{animation:none;opacity:0}}}}
.ctrl{{padding:10px 16px 4px}}
.row{{display:flex;align-items:center;gap:10px}}
label.sl{{font-size:12px;font-weight:500;color:{C['muted']};display:block;margin-bottom:2px}}
input[type=range]{{flex:1;width:100%;height:44px;background:transparent;accent-color:{C['fill']};cursor:pointer;margin:0}}
input[type=range]:focus-visible{{outline:2px solid {C['fill']};outline-offset:2px;border-radius:6px}}
button{{min-width:64px;height:44px;border-radius:22px;border:1px solid {C['line']};background:{C['panel']};color:{C['text']};
  font:600 13px 'DM Sans',sans-serif;cursor:pointer;padding:0 16px}}
button:disabled{{opacity:.45;cursor:default}}
button:focus-visible{{outline:2px solid {C['fill']};outline-offset:2px}}
.strip{{position:relative;height:40px;margin:0 2px}}
.strip .bar{{position:absolute;bottom:14px;background:{C['rain']};border-radius:2px 2px 0 0}}
.strip .temp{{position:absolute;bottom:0;font-size:10px;color:{C['muted']};transform:translateX(-50%)}}
.strip .base{{position:absolute;left:0;right:0;bottom:14px;border-top:1px solid {C['line']}}}
.ends{{display:flex;justify-content:space-between;font-size:10.5px;color:{C['muted']};margin-top:-6px}}
.now{{margin:10px 12px 12px;padding:12px 14px;border-radius:16px;background:{C['panel']};border:1px solid {C['line']};min-height:96px}}
.nk{{display:flex;align-items:center;gap:7px;font-size:10.5px;font-weight:600;letter-spacing:.18em;color:{C['accent']}}}
.nk i{{width:8px;height:8px;border-radius:50%;background:{C['you']};display:inline-block}}
.nt{{font-family:Fraunces,Georgia,serif;font-size:19px;line-height:1.2;margin-top:4px}}
.nd{{font-size:13px;color:{C['muted']};margin-top:2px;line-height:1.4}}
.bar2{{height:4px;border-radius:2px;background:{C['track']};margin-top:9px;overflow:hidden}}.bar2 span{{display:block;height:4px;background:{C['fill']}}}
.legend{{font-size:11px;color:{C['muted']};padding:0 16px 12px}}
</style></head><body>
<section class="stage" aria-label="Map of your day">
  <div class="top">
    <div><div class="kick">{escape(day_label)}</div><div class="badge" id="badge"></div></div>
    <div><div class="clock" id="clock" aria-live="off"></div><div class="wx" id="wx"></div></div>
  </div>
  <div class="map"><div id="base"></div>
    <svg viewBox="0 0 460 320" preserveAspectRatio="xMidYMid meet" aria-hidden="true">
      <circle id="pulse" class="you-pulse" r="8" fill="none" stroke="{C['you']}" stroke-width="2" style="display:none"/>
      <circle id="you" r="7" fill="{C['you']}" stroke="{C['bg']}" stroke-width="2.5" style="display:none"><title>You, at this time</title></circle>
    </svg>
  </div>
  <div class="ctrl">
    <label class="sl" for="t">Drag through the day to see where you’ll be{' · bars show rain chance by hour (National Weather Service)' if has_weather else ''}</label>
    <div class="row">
      <input id="t" type="range" min="0" max="{len(minutes) - 1}" step="1" value="0" aria-label="Time of day">
      <button id="back" type="button">{'Now' if is_today else 'Reset'}</button>
    </div>
    <div class="strip" aria-hidden="true"><div class="base"></div>{''.join(bars)}{''.join(temps)}</div>
    <div class="ends"><span>{lo_label[0]} {lo_label[1]}</span><span>{hi_label[0]} {hi_label[1]}</span></div>
  </div>
  <div class="now" role="status" id="card"><div class="nk"><i></i><span id="nk"></span></div><div class="nt" id="nt"></div><div class="nd" id="nd"></div><div class="bar2"><span id="np" style="width:0"></span></div></div>
</section>
<script>
const D = {json.dumps(data, separators=(",", ":"))};
const $ = (id) => document.getElementById(id);
const base = $("base"), you = $("you"), pulse = $("pulse"), slider = $("t"), back = $("back");
let mode = D.today ? (D.live ? "live" : "today") : "rest";
const t0 = Date.now();
let shownSvg = -1;
function setSvg(k) {{ if (k !== shownSvg && k !== null && k !== undefined) {{ base.innerHTML = D.svgs[k]; shownSvg = k; }} }}
function showMinute(i, withWalker) {{
  const m = D.m[i]; if (!m) return;
  setSvg(m[0]);
  if (withWalker && m[1]) {{
    for (const el of [you, pulse]) {{ el.setAttribute("cx", m[1][0]); el.setAttribute("cy", m[1][1]); el.style.display = ""; }}
  }} else {{ you.style.display = "none"; pulse.style.display = "none"; }}
  $("clock").innerHTML = m[2] + "<small>" + m[3] + "</small>";
  $("wx").textContent = m[5] + (m[6] ? " · " + m[6] : "");
  const c = D.cards[m[4]];
  $("nk").textContent = c[0]; $("nt").textContent = c[1]; $("nd").textContent = c[2];
  $("np").style.width = Math.max(0, Math.min(100, c[3])) + "%";
  $("card").style.visibility = c[1] ? "visible" : "hidden";
  slider.value = i; slider.setAttribute("aria-valuetext", m[2] + " " + m[3] + (c[1] ? ", " + c[1] : ""));
}}
function badge(text, cls) {{ const b = $("badge"); b.className = "badge " + (cls || ""); b.innerHTML = text ? "<i></i>" + text : ""; }}
function rest() {{
  if (D.today) {{
    const i = Math.max(0, Math.min(D.m.length - 1, D.now + Math.floor((Date.now() - t0) / 60000)));
    showMinute(i, mode === "live");
    badge(mode === "live" ? D.liveLabel : "", "");
  }} else {{
    if (D.rest !== null) setSvg(D.rest);
    you.style.display = "none"; pulse.style.display = "none";
    $("clock").innerHTML = ""; $("wx").textContent = ""; $("card").style.visibility = "hidden";
    slider.value = 0; badge("WHOLE DAY", "preview");
  }}
  back.disabled = true;
}}
slider.addEventListener("input", () => {{
  mode = "preview"; back.disabled = false; badge("PREVIEW", "preview");
  showMinute(parseInt(slider.value, 10), true);
}});
back.addEventListener("click", () => {{ mode = D.today ? (D.live ? "live" : "today") : "rest"; rest(); }});
setInterval(() => {{ if (mode === "live") rest(); }}, 15000);
rest();
</script></body></html>"""
