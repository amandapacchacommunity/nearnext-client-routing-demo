"""NearNext's own Manhattan map, drawn as SVG.

No map service, no API key, no graphics acceleration: the street grid, Central Park,
the rivers, the stops and the walking route are drawn from the same grid model that
nearnext_geo uses for walking times. Works in any browser, including iPhone Safari.
"""

from __future__ import annotations

import contextvars
import math
from html import escape

import nearnext_geo as geo

W, H = 460, 320  # viewBox; scales to the container width

THEMES = {
    # Daylight: the original paper map.
    "daylight": {
        "paper": "#FBF8F2", "street": "#E4DACA", "major": "#D8CCB8", "label": "#6F716B",
        "park": "#DCE7D8", "park_label": "#4E7350", "water": "#DDE5E6", "water_label": "#5E7579",
        "route": "#2E5A4C", "route_done": "#9AA29D", "route_active": "#B4673F", "start": "#B4673F",
        "later": "#2E5A4C", "later_ink": "#FFFFFF", "next": "#B4673F", "next_ink": "#FFFFFF",
        "now": "#1E2A27", "now_ink": "#FFFFFF", "done": "#A9AFA9", "done_ink": "#FFFFFF",
        "you": "#C2185B", "name": "#1E2A27", "spot_later": None, "spot_next": "#B4673F", "spot_now": "#2E5A4C",
        "inquiry": "#B4673F", "compass": "#2E5A4C",
    },
    # Evening stage: a dark, quiet city so clients and the route glow. All pins/routes ≥3:1, text ≥4.5:1.
    "evening": {
        "paper": "#141829", "street": "#22274A", "major": "#2E3459", "label": "#8C90B3",
        "park": "#1C3A3D", "park_label": "#8FD3C1", "water": "#0F2135", "water_label": "#8EA6C8",
        "route": "#C4B5FD", "route_done": "#6B7096", "route_active": "#6FE3D3", "start": "#FF8A65",
        "later": "#C4B5FD", "later_ink": "#141829", "next": "#FF8A65", "next_ink": "#141829",
        "now": "#F4EFE6", "now_ink": "#141829", "done": "#6B7096", "done_ink": "#F4EFE6",
        "you": "#FF5CA8", "name": "#F4EFE6", "spot_later": "#C4B5FD", "spot_next": "#FF8A65", "spot_now": "#F4EFE6",
        "inquiry": "#FF8A65", "compass": "#F4EFE6",
    },
}
C = dict(THEMES["daylight"])  # module default; render() uses its own copy
_PAPER = contextvars.ContextVar("nn_paper", default=THEMES["daylight"]["paper"])

UPPER_AVES = [(1450, "East End"), (1300, "York"), (1080, "1st"), (820, "2nd"), (560, "3rd"),
              (400, "Lex"), (270, "Park"), (130, "Madison"), (0, "5th"), (-800, "CPW"),
              (-1080, "Columbus"), (-1360, "Amsterdam"), (-1520, "Bway"), (-1700, "West End"),
              (-1900, "Riverside")]
MIDTOWN_AVES = [(1080, "1st"), (820, "2nd"), (560, "3rd"), (400, "Lex"), (270, "Park"),
                (130, "Madison"), (0, "5th"), (-280, "6th"), (-560, "7th"), (-800, "8th"),
                (-1080, "9th"), (-1360, "10th"), (-1700, "11th")]
MAJOR_STREETS = {14, 23, 34, 42, 57, 59, 72, 79, 86, 96, 106, 110, 116, 125}
PARK = (-800, 0, 59, 110)  # across min/max, street min/max
EAST_SHORE, WEST_SHORE = 1560, -2030
FONT = "DM Sans, -apple-system, BlinkMacSystemFont, sans-serif"
SERIF = "Fraunces, Georgia, serif"


def _street_y(n: float) -> float:
    return (n - 59) * geo.STREET_M


def _street_n(up: float) -> float:
    return up / geo.STREET_M + 59


def frame(items, active=None, inquiry=None):
    """The map's viewport: (x0, y1, scale, center x, center y, span x, span y) in grid meters."""
    placed = [(i, geo.to_grid(*it["point"])) for i, it in enumerate(items) if it.get("point")]
    if active is not None:
        focus = [g for i, g in placed if i in (active, active + 1)]
    else:
        focus = [g for _, g in placed] + ([geo.to_grid(*inquiry["point"])] if inquiry else [])
    if not focus:
        focus = [geo.to_grid(40.776, -73.955)]
    # Frame the focus points, keep the aspect ratio, never zoom in past ~6 blocks.
    xs, ys = [p[0] for p in focus], [p[1] for p in focus]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    span_x = max(max(xs) - min(xs), 450) * 1.45 + 260
    span_y = max(max(ys) - min(ys), 200) * 1.45 + 200
    if span_x / span_y < W / H:
        span_x = span_y * W / H
    else:
        span_y = span_x * H / W
    s = W / span_x
    return cx - span_x / 2, cy + span_y / 2, s, cx, cy, span_x, span_y


def project(fr, point):
    """(lat, lon) → (x, y) in the map's 460×320 viewBox, for a frame from frame()."""
    x0, y1, s = fr[0], fr[1], fr[2]
    gx, gy = geo.to_grid(*point)
    return (gx - x0) * s, (y1 - gy) * s


def render(items, active=None, inquiry=None, pace: float = 80.0, theme: str = "evening",
           states=None, walker=None, width: int = 460, height: int = 320, base_only: bool = False,
           layout: dict | None = None) -> str:
    """items: dicts with point (lat, lon) or None, kind 'start'|'stop', num, name.

    states: optional per-item 'done' | 'now' | 'next' | 'later' (today's live view).
    walker: optional (lat, lon) of where you are right now.
    base_only: draw only the city (streets, park, water, labels, compass, scale, inquiry);
      `layout` is then filled with stop positions and route paths for a browser to draw on top.
    """
    W, H = width, height
    C = dict(THEMES.get(theme, THEMES["evening"]))
    _PAPER.set(C["paper"])
    states = states or ["later"] * len(items)
    placed = [(i, it, geo.to_grid(*it["point"])) for i, it in enumerate(items) if it.get("point")]
    inq = geo.to_grid(*inquiry["point"]) if inquiry else None
    x0, y1, s, cx, cy, span_x, span_y = frame(items, active, inquiry)

    def X(x):
        return (x - x0) * s

    def Y(y):
        return (y1 - y) * s

    out = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Map of the day" '
           f'xmlns="http://www.w3.org/2000/svg" style="display:block;font-family:{FONT}">',
           f'<defs><clipPath id="nnclip"><rect width="{W}" height="{H}" rx="14"/></clipPath></defs>',
           f'<g clip-path="url(#nnclip)"><rect width="{W}" height="{H}" fill="{C["paper"]}"/>']

    lo_n, hi_n = _street_n(cy - span_y / 2), _street_n(y1)
    upper = (lo_n + hi_n) / 2 >= 57
    aves = UPPER_AVES if upper else MIDTOWN_AVES
    side = "E" if cx > 0 else "W"
    if X(0) > 40 and X(-800) < W - 40 and upper:
        side = ""

    # Water
    if X(EAST_SHORE) < W:
        out.append(f'<rect x="{X(EAST_SHORE):.1f}" y="0" width="{W:.1f}" height="{H}" fill="{C["water"]}"/>')
    if X(WEST_SHORE) > 0:
        out.append(f'<rect x="0" y="0" width="{X(WEST_SHORE):.1f}" height="{H}" fill="{C["water"]}"/>')

    # Streets (horizontal) and avenues (vertical)
    n_first, n_last = max(1, math.floor(lo_n)), min(220, math.ceil(hi_n))
    count = n_last - n_first + 1
    every = 1 if count <= 12 else 2 if count <= 26 else 5
    x_left = max(0.0, X(WEST_SHORE)) if X(WEST_SHORE) > 0 else 0.0
    x_right = min(float(W), X(EAST_SHORE))
    for n in range(n_first, n_last + 1):
        y = Y(_street_y(n))
        major = n in MAJOR_STREETS
        out.append(f'<line x1="{x_left:.1f}" y1="{y:.1f}" x2="{x_right:.1f}" y2="{y:.1f}" '
                   f'stroke="{C["major"] if major else C["street"]}" stroke-width="{2.6 if major else 1.1}"/>')
    for off, _ in aves:
        if 0 <= X(off) <= W:
            out.append(f'<line x1="{X(off):.1f}" y1="0" x2="{X(off):.1f}" y2="{H}" '
                       f'stroke="{C["major"]}" stroke-width="2.4"/>')

    # Central Park sits on top of the grid
    px0, px1 = X(PARK[0]), X(PARK[1])
    py0, py1 = Y(_street_y(PARK[3])), Y(_street_y(PARK[2]))
    if px1 > 0 and px0 < W and py1 > 0 and py0 < H:
        out.append(f'<rect x="{px0 + 3:.1f}" y="{py0:.1f}" width="{px1 - px0 - 6:.1f}" height="{py1 - py0:.1f}" '
                   f'rx="6" fill="{C["park"]}"/>')
        lx = (max(px0, 0) + min(px1, W)) / 2
        ly = (max(py0, 0) + min(py1, H)) / 2
        if min(px1, W) - max(px0, 0) > 70:
            out.append(f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="middle" font-family="{SERIF}" '
                       f'font-style="italic" font-size="12" fill="{C["park_label"]}">Central Park</text>')

    # Labels
    if X(EAST_SHORE) < W - 40:
        out.append(_vlabel((X(EAST_SHORE) + W) / 2, H / 2, "East River", C["water_label"]))
    if X(WEST_SHORE) > 40:
        out.append(_vlabel(X(WEST_SHORE) / 2, H / 2, "Hudson River", C["water_label"]))
    used_y: list[float] = []
    label_x = x_left + 6
    if X(PARK[0]) <= 8 and X(PARK[1]) > 8:  # park fills the left edge: number streets just east of it
        label_x = X(PARK[1]) + 6
    candidates = sorted(range(n_first, n_last + 1),
                        key=lambda n: (n not in MAJOR_STREETS, n % every != 0, n))
    for n in candidates:
        if not (n % every == 0 or n in MAJOR_STREETS):
            continue
        y = Y(_street_y(n))
        if 22 < y < H - 30 and all(abs(y - u) >= 13 for u in used_y):
            used_y.append(y)
            out.append(_halo(label_x, y - 3, f"{side} {n}".strip(), 7.5, C["label"], anchor="start"))
    used_x: list[tuple[float, float]] = []
    priority = ["York", "1st", "2nd", "3rd", "Lex", "Park", "5th", "CPW", "Columbus", "Amsterdam",
                "Bway", "West End", "Riverside", "Madison", "East End", "6th", "7th", "8th", "9th",
                "10th", "11th"]
    for off, name in sorted(aves, key=lambda a: priority.index(a[1]) if a[1] in priority else 99):
        x = X(off)
        half = len(name) * 2.6 + 4
        if 18 < x < W - 18 and all(abs(x - ux) > half + uh for ux, uh in used_x):
            used_x.append((x, half))
            out.append(_halo(x, 11, name.upper(), 6.8, C["label"], spacing=0.6))

    # Route
    pts = {i: (X(g[0]), Y(g[1])) for i, _, g in placed}
    order = [i for i in range(len(items) - 1) if i != active] + ([active] if active is not None else [])
    if layout is not None:
        layout["legs"] = {}
        layout["size"] = [W, H]
    for i in order:
        if i in pts and i + 1 in pts:
            (ax, ay), (bx, by) = pts[i], pts[i + 1]
            d = f"M{ax:.1f},{ay:.1f} L{ax:.1f},{by:.1f} L{bx:.1f},{by:.1f}"
            if layout is not None:
                layout["legs"][i] = [[round(ax, 1), round(ay, 1)], [round(ax, 1), round(by, 1)],
                                     [round(bx, 1), round(by, 1)]]
            if base_only:
                continue
            is_active = active is not None and i == active
            dim = active is not None and not is_active
            walked = states[i + 1] == "done"
            walking = walker is not None and states[i] == "done" and states[i + 1] in ("next", "now") and active is None
            color = C["route_active"] if (is_active or walking) else (C["route_done"] if walked else C["route"])
            width = 4 if (is_active or walking) else (2 if walked else 2.6)
            dash = ' stroke-dasharray="3 5"' if walked and not is_active else ""
            out.append(f'<path d="{d}" fill="none" stroke="{C["paper"]}" stroke-width="{width + 4}" '
                       f'stroke-linecap="round" stroke-linejoin="round"/>')
            out.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}"{dash} '
                       f'stroke-linecap="round" stroke-linejoin="round" opacity="{0.3 if dim else 1}"/>')

    # Inquiry
    if inq:
        ix, iy = X(inq[0]), Y(inq[1])
        out.append(f'<circle cx="{ix:.1f}" cy="{iy:.1f}" r="10" fill="{C["paper"]}" fill-opacity=".7" '
                   f'stroke="{C["inquiry"]}" stroke-width="2.4" stroke-dasharray="3 2.5"/>')
        out.append(_halo(ix + 14, iy + 3.5, "Inquiry", 9.5, C["inquiry"], anchor="start", weight=600))

    # Stops (later items on top; nudge stops that share a building)
    drawn: list[tuple[float, float]] = []
    spots_used: set = set()
    spot_at = len(out)
    show_names = active is not None or len(placed) <= 6
    for i, it, _ in placed:
        x, y = pts[i]
        k = 0
        while any(math.hypot(x - dx, y - dy) < 19 for dx, dy in drawn) and k < 6:
            k += 1
            x = pts[i][0] - 21 * k if pts[i][0] > W - 120 else pts[i][0] + 21 * k
        drawn.append((x, y))
        if layout is not None:
            layout.setdefault("stops", {})[i] = {"x": round(x, 1), "y": round(y, 1),
                                                 "ax": round(pts[i][0], 1), "ay": round(pts[i][1], 1),
                                                 "left": x > W - 110}
        if base_only:
            continue
        in_focus = active is None or i in (active, active + 1)
        state = states[i] if i < len(states) else "later"
        op = 1 if in_focus else 0.35
        if it["kind"] == "start":
            fill, ink = (C["done"], C["done_ink"]) if state == "done" else (C["start"], C["next_ink"])
        else:
            fill, ink = C[state], C[state + "_ink"]
        spot = {"next": C["spot_next"], "now": C["spot_now"], "later": C["spot_later"]}.get(state)
        if spot and in_focus and it["kind"] == "stop":
            rr = {"next": 34, "now": 30, "later": 22}[state]
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rr}" fill="url(#nnspot-{state})"/>')
            spots_used.add((state, spot))
        r = 11 if state in ("next", "now") else (8.5 if state == "done" else 10)
        tip = " · ".join(p for p in (str(it.get("name", "")), str(it.get("sub", "")),
                                     {"done": "Done", "now": "Now", "next": "Next", "later": "Later"}.get(state, ""))
                         if p)
        out.append(f'<g opacity="{op}"><title>{escape(tip)}</title><circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" '
                   f'fill="{fill}" stroke="{C["paper"]}" stroke-width="2.5"/>')
        if it["kind"] == "start":
            out.append(f'<path d="M{x - 4.5:.1f},{y + 0.5:.1f} L{x:.1f},{y - 4:.1f} L{x + 4.5:.1f},{y + 0.5:.1f} '
                       f'M{x - 3:.1f},{y - 0.5:.1f} V{y + 4:.1f} H{x + 3:.1f} V{y - 0.5:.1f}" fill="none" '
                       f'stroke="{ink}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>')
        elif state == "done":
            out.append(f'<path d="M{x - 3.5:.1f},{y + 0.2:.1f} l2.4,2.4 l4.6,-4.8" fill="none" stroke="{ink}" '
                       f'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>')
        else:
            out.append(f'<text x="{x:.1f}" y="{y + 3.6:.1f}" text-anchor="middle" font-size="10" '
                       f'font-weight="600" fill="{ink}">{escape(str(it["num"]))}</text>')
        out.append("</g>")
        if show_names and in_focus:
            name = str(it["name"])
            name = name if len(name) <= 18 else name[:17] + "…"
            left = x > W - 110
            out.append(_halo(x - 14 if left else x + 14, y + 3.5, name, 9.5, C["name"],
                             anchor="end" if left else "start", weight=600))

    if spots_used:
        defs = "".join(f'<radialGradient id="nnspot-{st}"><stop offset="0" stop-color="{col}" stop-opacity=".5"/>'
                       f'<stop offset="1" stop-color="{col}" stop-opacity="0"/></radialGradient>'
                       for st, col in sorted(spots_used))
        out.insert(spot_at, f"<defs>{defs}</defs>")

    # You are here
    if walker is not None and active is None and not base_only:
        wx, wy = X(geo.to_grid(*walker)[0]), Y(geo.to_grid(*walker)[1])
        out.append(f'<circle class="nn-you-pulse" cx="{wx:.1f}" cy="{wy:.1f}" r="10" fill="none" '
                   f'stroke="{C["you"]}" stroke-width="2"/>')
        out.append(f'<circle cx="{wx:.1f}" cy="{wy:.1f}" r="7" fill="{C["you"]}" stroke="{C["paper"]}" '
                   f'stroke-width="2.5"><title>You, at this time</title></circle>')

    # Compass (true north is 29° left of the grid's "up") and a 5-minute walking scale
    out.append(f'<g transform="translate({W - 22},{H - 24}) rotate(-29)">'
               f'<circle r="11" fill="{C["paper"]}" stroke="{C["major"]}"/>'
               f'<path d="M0,-7 L3.2,3 L0,1 L-3.2,3 Z" fill="{C["compass"]}"/></g>'
               f'<text x="{W - 22}" y="{H - 40}" text-anchor="middle" font-size="7.5" font-weight="600" '
               f'fill="{C["label"]}">N</text>')
    bar = pace * 5 * s
    if 20 < bar < W / 2:
        out.append(f'<g transform="translate(12,{H - 16})"><line x1="0" y1="0" x2="{bar:.1f}" y2="0" '
                   f'stroke="{C["label"]}" stroke-width="1.6" stroke-linecap="round"/>'
                   f'<line x1="0" y1="-3" x2="0" y2="3" stroke="{C["label"]}" stroke-width="1.2"/>'
                   f'<line x1="{bar:.1f}" y1="-3" x2="{bar:.1f}" y2="3" stroke="{C["label"]}" stroke-width="1.2"/>'
                   + _halo(0, -6, "5 min walk", 8, C["label"], anchor="start") + "</g>")
    out.append("</g></svg>")
    return "".join(out)


def _halo(x, y, text, size, color, anchor="middle", weight=500, spacing=0.0, paper=None) -> str:
    paper = paper or _PAPER.get()
    return (f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" '
            f'letter-spacing="{spacing}" fill="{color}" stroke="{paper}" stroke-width="3" '
            f'stroke-linejoin="round" paint-order="stroke">{escape(text)}</text>')


def _vlabel(x, y, text, color) -> str:
    return (f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="middle" font-family="{SERIF}" font-style="italic" '
            f'font-size="11" fill="{color}" transform="rotate(-90 {x:.1f} {y:.1f})">{escape(text)}</text>')
