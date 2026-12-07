"""Portal forecast against the CAMS relay, hour by hour, on the same target hours (D1).

Only pairs both sources forecast for the *same target hour at the same lead time* are
compared, so neither side is scored on easier hours. The difference in mean absolute
error (EPA Punjab minus CAMS; negative means the portal is better) gets a bootstrap 95%
interval that resamples whole target days, because hours within a day are not
independent. Skill against same-hour-yesterday is reported for each source on its own
matched rows. Nothing here says which is "right" beyond these rows: the archive is one
autumn-winter season, and the test hours are the heaviest smog.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

EPA = "punjab_epa_forecast"
CAMS = "open_meteo_cams_forecast"
BUCKETS = [(1, 6), (7, 12), (13, 24)]


def matched(err: pd.DataFrame) -> pd.DataFrame:
    """One row per (target hour, lead time) forecast by both sources."""
    if err is None or err.empty or not {"forecast", "actual", "source"} <= set(err.columns):
        return pd.DataFrame()
    e = err.dropna(subset=["forecast", "actual"]).copy()
    e["target_ts"] = pd.to_datetime(e["target_ts"], utc=True)
    keep = e[e["source"].isin([EPA, CAMS])]
    # the latest issue per source, target hour and lead time
    keep = keep.sort_values("issued_at").drop_duplicates(["source", "target_ts", "horizon_h"], keep="last")
    w = keep.pivot(index=["target_ts", "horizon_h"], columns="source", values=["forecast", "actual", "persist_24h"])
    if EPA not in w["forecast"].columns or CAMS not in w["forecast"].columns:
        return pd.DataFrame()
    out = pd.DataFrame({
        "epa": w["forecast"][EPA], "cams": w["forecast"][CAMS],
        "actual": w["actual"][EPA].fillna(w["actual"][CAMS]),
        "yesterday": w["persist_24h"][EPA].fillna(w["persist_24h"][CAMS]),
    }).dropna(subset=["epa", "cams", "actual"]).reset_index()
    out["day"] = out["target_ts"].dt.tz_convert("Asia/Karachi").dt.date
    return out


def _boot_diff(m: pd.DataFrame, n_boot: int, seed: int) -> tuple[float, float, float]:
    d = (m["epa"] - m["actual"]).abs() - (m["cams"] - m["actual"]).abs()
    by_day = d.groupby(m["day"]).agg(["sum", "count"])
    point = float(d.mean())
    if len(by_day) < 5:
        return point, float("nan"), float("nan")
    rng = np.random.default_rng(seed)
    s, c = by_day["sum"].to_numpy(), by_day["count"].to_numpy()
    idx = rng.integers(0, len(by_day), size=(n_boot, len(by_day)))
    means = s[idx].sum(1) / c[idx].sum(1)
    return point, float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def compare(err: pd.DataFrame, n_boot: int = 2000, seed: int = 0) -> pd.DataFrame:
    """Rows: all horizons and each lead-time bucket. Columns: n, n_days, MAE of each,
    paired difference with its interval, skill of each against same-hour-yesterday."""
    m = matched(err)
    if m.empty:
        return pd.DataFrame()
    rows = []
    parts = [("all", m)] + [(f"{lo}-{hi} h", m[(m["horizon_h"] >= lo) & (m["horizon_h"] <= hi)]) for lo, hi in BUCKETS]
    for label, g in parts:
        if len(g) < 10:
            continue
        mae_e = float((g["epa"] - g["actual"]).abs().mean())
        mae_c = float((g["cams"] - g["actual"]).abs().mean())
        diff, lo, hi = _boot_diff(g, n_boot, seed)
        y = g.dropna(subset=["yesterday"])
        mae_y = float((y["yesterday"] - y["actual"]).abs().mean()) if len(y) >= 10 else float("nan")
        rows.append({
            "lead time": label, "n": len(g), "days": int(g["day"].nunique()),
            "EPA MAE": mae_e, "CAMS MAE": mae_c,
            "EPA minus CAMS": diff, "ci low": lo, "ci high": hi,
            "EPA skill vs yesterday": (1 - float((y["epa"] - y["actual"]).abs().mean()) / mae_y) if mae_y == mae_y and mae_y > 0 else float("nan"),
            "CAMS skill vs yesterday": (1 - float((y["cams"] - y["actual"]).abs().mean()) / mae_y) if mae_y == mae_y and mae_y > 0 else float("nan"),
        })
    return pd.DataFrame(rows)
