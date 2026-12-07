"""Alert rules: when should someone be told? (C3, the decision logic only)

This module decides *whether* a subscriber should be notified, from the previous and the
current AQI. It sends nothing and stores nothing: a delivery channel (email, Telegram,
WhatsApp) needs a provider, secrets in `.env`, consent and an unsubscribe route, and is
not built. Rules that keep an alert from becoming spam:

- fires once when the AQI crosses the threshold upward, not on every hour above it;
- re-arms only after the AQI has fallen `HYSTERESIS` points below the threshold;
- ignores missing readings (a gap is not an improvement);
- never fires for a stale reading.
"""

from __future__ import annotations

from dataclasses import dataclass

HYSTERESIS = 10
MIN_THRESHOLD, MAX_THRESHOLD = 50, 500


@dataclass(frozen=True)
class AlertState:
    armed: bool = True            # may fire on the next upward crossing


def valid_threshold(value) -> bool:
    try:
        v = int(value)
    except (TypeError, ValueError):
        return False
    return MIN_THRESHOLD <= v <= MAX_THRESHOLD and v == float(value)


def step(state: AlertState, aqi: float | None, threshold: int, stale: bool = False) -> tuple[AlertState, bool]:
    """Advance one hour. Returns (new state, fire?)."""
    if aqi is None or aqi != aqi or stale or not valid_threshold(threshold):
        return state, False
    if state.armed and aqi >= threshold:
        return AlertState(armed=False), True
    if not state.armed and aqi <= threshold - HYSTERESIS:
        return AlertState(armed=True), False
    return state, False


def alert_text(place: str, aqi: float, band: str, threshold: int, when: str) -> str:
    return (f"{place}: AQI {aqi:.0f} ({band}) at {when}, above your alert level of {threshold}. "
            "General information, not medical advice. Source: Punjab EPA stations, via Airlume.")
