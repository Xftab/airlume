"""Share a view: a safe query string and a plain-text summary.

Only whitelisted keys survive, values are length-limited and stripped of control
characters, and nothing is ever executed or interpolated into SQL (design rule 1 and 5):
a shared link only *pre-fills* the question box, and the normal form validation runs
on it as on anything typed.
"""

from __future__ import annotations

import re
from urllib.parse import urlencode

_ALLOWED = {"q": 200, "city": 40, "view": 30, "lang": 2}
_VIEWS = {"now", "forecast", "week", "stations", "compare"}
_LANGS = {"en", "ur"}
_CTRL = re.compile(r"[\x00-\x1f\x7f]")


def _clean(value, limit: int) -> str:
    return _CTRL.sub(" ", str(value)).strip()[:limit]


def share_params(question: str = "", city: str = "", view: str = "", lang: str = "") -> dict[str, str]:
    raw = {"q": question, "city": city, "view": view, "lang": lang}
    out = {k: _clean(v, _ALLOWED[k]) for k, v in raw.items() if v}
    if out.get("view") not in _VIEWS:
        out.pop("view", None)
    if out.get("lang") not in _LANGS:
        out.pop("lang", None)
    return out


def share_url(base: str, **kw) -> str:
    p = share_params(**kw)
    return base.rstrip("?") + ("?" + urlencode(p) if p else "")


def read_params(query: dict) -> dict[str, str]:
    """Sanitise incoming query parameters (Streamlit gives str or list values)."""
    out = {}
    for k, limit in _ALLOWED.items():
        v = query.get(k)
        if isinstance(v, (list, tuple)):
            v = v[0] if v else ""
        if v:
            out[k] = _clean(v, limit)
    if out.get("view") not in _VIEWS:
        out.pop("view", None)
    if out.get("lang") not in _LANGS:
        out.pop("lang", None)
    return out


def share_text(place: str, aqi: int | float | None, band: str, when: str, url: str = "") -> str:
    """WhatsApp-ready text. No claim beyond the number, the band and the time."""
    if aqi is None:
        return f"{place}: no current reading. Source: Punjab EPA stations, via Airlume. {url}".strip()
    return (f"{place}: AQI {int(round(float(aqi)))} ({band}) at {when}. "
            f"Source: Punjab EPA stations, via Airlume. {url}").strip()
