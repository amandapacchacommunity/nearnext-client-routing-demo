"""Shareable availability links that keep client details private.

Everything a client sees is packed into the link itself (no server storage), and only
block-level places and times go in: no client names, no addresses, no notes.
"""

from __future__ import annotations

import base64
import json
import re
import zlib
from datetime import date

MAX_LEN = 6000


def encode(payload: dict) -> str:
    raw = json.dumps(payload, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(zlib.compress(raw, 9)).decode().rstrip("=")


def decode(token: str) -> dict | None:
    """Untrusted input: validate everything, return None if anything is off."""
    try:
        if not token or len(token) > MAX_LEN or not re.fullmatch(r"[A-Za-z0-9_-]+", token):
            return None
        raw = zlib.decompress(base64.urlsafe_b64decode(token + "=" * (-len(token) % 4)), bufsize=65536)
        if len(raw) > 60000:
            return None
        data = json.loads(raw)
        d = date.fromisoformat(str(data["d"]))
        name = str(data.get("n", ""))[:40]
        visits = []
        for v in data.get("v", [])[:40]:
            start = str(v[0])
            if not re.fullmatch(r"\d{1,2}:\d{2}", start):
                continue
            visits.append({"start": start, "mins": max(5, min(720, int(v[1]))),
                           "where": str(v[2])[:80], "lat": float(v[3]), "lon": float(v[4])})
        return {"date": d, "name": name, "visits": visits,
                "from": str(data.get("f", "07:00"))[:5], "to": str(data.get("t", "21:00"))[:5]}
    except Exception:
        return None
