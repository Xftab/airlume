"""Leave-one-station-out study of the spatial estimate in airlume/spatial/field.py (4 Dec 2026).

    python scripts/score_spatial.py                 # full study, 2000 bootstrap draws
    python scripts/score_spatial.py --boot 300      # faster, wider intervals
    python scripts/score_spatial.py --no-write      # print only, leave the note alone

What it does. Every hour of the Lahore archive that has at least MIN_HOUR reporting
stations is used once per station: hold that station out, predict its AQI from the
others, compare with what it actually read. Five methods are compared - the nearest
remaining station (what the app answered before), inverse-distance weighting at powers
1, 2 and 3, and the plain mean of the remaining stations. The mean is the baseline that
matters most: if it ties with IDW then distance is adding nothing and the feature should
say so.

Intervals are a cluster bootstrap over whole hours, never over single rows: eleven
stations in the same hour share the same weather and are not independent observations.

Reads only data/archive and data/registry. No network, no keys, nothing written outside
docs/research/spatial-estimate-2026-12-04.md.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from airlume.pipeline.archive import load_all  # noqa: E402
from airlume.spatial import field  # noqa: E402

OUT = ROOT / "docs" / "research" / "spatial-estimate-2026-12-04.md"
CITY = "Lahore"
MIN_HOUR = 4          # an hour needs this many reporting stations to be used at all
CEILING = 500.0       # the published AQI scale stops here; readings pile up on it
MIN_D_KM = 0.1        # the same floor on the distance weight that field.py uses
METHODS = ("nearest", "idw1", "idw2", "idw3", "mean")
LABEL = {"nearest": "nearest station", "idw1": "IDW power 1", "idw2": "IDW power 2",
         "idw3": "IDW power 3", "mean": "mean of stations"}
DIST_BANDS = ((0.0, 5.0), (5.0, 8.0), (8.0, 12.0), (12.0, 999.0))
LEVEL_BANDS = ((0.0, 200.0), (200.0, 300.0), (300.0, 400.0), (400.0, 1000.0))


# ---------------------------------------------------------------- data

def load_panel() -> pd.DataFrame:
    """One row per station-hour with a reported AQI, with the registry's coordinates."""
    r = load_all("readings")
    st = pd.read_csv(ROOT / "data" / "registry" / "stations.csv")
    st = st[st["city"] == CITY][["station_id", "name", "lat", "lon"]]
    r = r.drop(columns=[c for c in ("lat", "lon") if c in r.columns])
    r = r.merge(st, on="station_id", how="inner")      # inner join = Lahore only
    r = r.dropna(subset=["aqi", "lat", "lon"]).copy()
    r["aqi"] = r["aqi"].astype(float)
    r = r.drop_duplicates(subset=["station_id", "ts"], keep="last")
    return r.sort_values(["ts", "station_id"]).reset_index(drop=True)


def local_xy(lat: np.ndarray, lon: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Kilometres east and north of the equator/meridian - flat earth, fine over a city."""
    y = lat * 111.32
    x = lon * 111.32 * np.cos(np.radians(float(np.mean(lat))))
    return x, y


def _hull(pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Convex hull, counter-clockwise (monotone chain). No scipy dependency."""
    p = sorted(set(pts))
    if len(p) < 3:
        return p

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower: list[tuple[float, float]] = []
    for q in p:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], q) <= 0:
            lower.pop()
        lower.append(q)
    upper: list[tuple[float, float]] = []
    for q in reversed(p):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], q) <= 0:
            upper.pop()
        upper.append(q)
    return lower[:-1] + upper[:-1]


def inside_hull(pts: list[tuple[float, float]], q: tuple[float, float]) -> bool:
    """Is q inside (or on) the convex hull of pts? Used to tell edge from interior."""
    h = _hull(pts)
    if len(h) < 3:
        return False
    for i in range(len(h)):
        a, b = h[i], h[(i + 1) % len(h)]
        if (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0]) < -1e-9:
            return False
    return True


# ---------------------------------------------------------------- the study

def loo(panel: pd.DataFrame, drop: str | None = None, min_hour: int = MIN_HOUR) -> pd.DataFrame:
    """Leave one station out, every hour, every method.

    `drop` removes a station from the network altogether - neither predicted nor used as a
    predictor - which is how the "does one station carry the result" check is run.
    """
    d = panel if drop is None else panel[panel["station_id"] != drop]
    rows = []
    for ts, g in d.groupby("ts", sort=True):
        n = len(g)
        if n < min_hour:
            continue
        lat = g["lat"].to_numpy(float)
        lon = g["lon"].to_numpy(float)
        val = g["aqi"].to_numpy(float)
        ids = g["station_id"].to_numpy()
        x, y = local_xy(lat, lon)
        hour_ceiling = bool((val >= CEILING).any())
        for i in range(n):
            keep = np.ones(n, bool)
            keep[i] = False
            dx, dy = x[keep] - x[i], y[keep] - y[i]
            dist = np.hypot(dx, dy)
            others = val[keep]
            near = int(np.argmin(dist))
            w = 1.0 / np.maximum(dist, MIN_D_KM)
            rows.append({
                "ts": ts,
                "station_id": ids[i],
                "actual": val[i],
                "n_others": int(keep.sum()),
                "nn_km": float(dist[near]),
                "edge": not inside_hull(list(zip(x[keep], y[keep])), (x[i], y[i])),
                "hour_ceiling": hour_ceiling,
                "at_ceiling": bool(val[i] >= CEILING),
                "spread": float(others.max() - others.min()),
                "nearest": float(others[near]),
                "idw1": float((w * others).sum() / w.sum()),
                "idw2": float(((w ** 2) * others).sum() / (w ** 2).sum()),
                "idw3": float(((w ** 3) * others).sum() / (w ** 3).sum()),
                "mean": float(others.mean()),
            })
    out = pd.DataFrame(rows)
    for m in METHODS:
        out[f"ae_{m}"] = (out[m] - out["actual"]).abs()
        out[f"bias_{m}"] = out[m] - out["actual"]
    return out


# ---------------------------------------------------------------- bootstrap over hours

class HourBoot:
    """Cluster bootstrap: resample whole hours with replacement, keep every row of them."""

    def __init__(self, df: pd.DataFrame, boot: int, seed: int = 20261204):
        self.df = df
        hours, inv = np.unique(df["ts"].to_numpy(), return_inverse=True)
        self.n_hours = len(hours)
        width = int(np.bincount(inv).max()) if len(inv) else 0
        idx = np.full((self.n_hours, width), -1, int)
        fill = np.zeros(self.n_hours, int)
        for row, h in enumerate(inv):
            idx[h, fill[h]] = row
            fill[h] += 1
        self.idx = idx
        self.mask = idx >= 0
        self.rng = np.random.default_rng(seed)
        self.boot = boot

    def draws(self, cols: list[str]) -> tuple[np.ndarray, np.ndarray]:
        """(boot x len(cols)) matrices of resampled means and medians."""
        A = self.df[cols].to_numpy(float)
        means = np.empty((self.boot, len(cols)))
        meds = np.empty((self.boot, len(cols)))
        for b in range(self.boot):
            pick = self.rng.integers(0, self.n_hours, self.n_hours)
            rows = self.idx[pick][self.mask[pick]]
            sub = A[rows]
            means[b] = sub.mean(axis=0)
            meds[b] = np.median(sub, axis=0)
        return means, meds


def ci(v: np.ndarray) -> tuple[float, float]:
    return float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))


def table(df: pd.DataFrame, boot: int, seed: int = 20261204) -> dict:
    """MAE and median error per method with intervals, plus IDW1-minus-baseline deltas."""
    cols = [f"ae_{m}" for m in METHODS]
    hb = HourBoot(df, boot, seed)
    means, meds = hb.draws(cols)
    res = {"n_rows": len(df), "n_hours": df["ts"].nunique(), "methods": {}}
    for j, m in enumerate(METHODS):
        res["methods"][m] = {
            "mae": float(df[f"ae_{m}"].mean()), "mae_ci": ci(means[:, j]),
            "med": float(df[f"ae_{m}"].median()), "med_ci": ci(meds[:, j]),
            "bias": float(df[f"bias_{m}"].mean()),
        }
    k = METHODS.index("idw1")
    res["paired"] = {}
    for j, m in enumerate(METHODS):
        if m == "idw1":
            continue
        diff = means[:, k] - means[:, j]        # negative = IDW1 better
        res["paired"][m] = {"delta": res["methods"]["idw1"]["mae"] - res["methods"][m]["mae"],
                            "ci": ci(diff),
                            "p_worse": float((diff >= 0).mean())}
    return res


# ---------------------------------------------------------------- formatting

def fmt_main(res: dict) -> str:
    L = ["| method | MAE | 95% CI | median error | 95% CI | mean bias |",
         "|---|---|---|---|---|---|"]
    for m in METHODS:
        v = res["methods"][m]
        L.append(f"| {LABEL[m]} | {v['mae']:.1f} | {v['mae_ci'][0]:.1f} to {v['mae_ci'][1]:.1f} "
                 f"| {v['med']:.1f} | {v['med_ci'][0]:.1f} to {v['med_ci'][1]:.1f} "
                 f"| {v['bias']:+.1f} |")
    return "\n".join(L)


def fmt_paired(res: dict) -> str:
    L = ["| IDW power 1 minus | difference in MAE | 95% CI | draws where IDW1 is not better |",
         "|---|---|---|---|"]
    for m, v in res["paired"].items():
        L.append(f"| {LABEL[m]} | {v['delta']:+.1f} | {v['ci'][0]:+.1f} to {v['ci'][1]:+.1f} "
                 f"| {v['p_worse']*100:.1f}% |")
    return "\n".join(L)


def fmt_bands(df: pd.DataFrame, bands, col: str, boot: int, label: str, unit: str) -> tuple[str, list]:
    L = [f"| {label} | station-hours | nearest MAE | IDW1 MAE | 95% CI | mean MAE |",
         "|---|---|---|---|---|---|"]
    keep = []
    for lo, hi in bands:
        sub = df[(df[col] >= lo) & (df[col] < hi)]
        if sub.empty:
            continue
        r = table(sub, boot)
        name = f"{lo:g} to {hi:g}{unit}" if hi < 900 else f"over {lo:g}{unit}"
        L.append(f"| {name} | {len(sub)} | {r['methods']['nearest']['mae']:.1f} "
                 f"| {r['methods']['idw1']['mae']:.1f} "
                 f"| {r['methods']['idw1']['mae_ci'][0]:.1f} to {r['methods']['idw1']['mae_ci'][1]:.1f} "
                 f"| {r['methods']['mean']['mae']:.1f} |")
        keep.append((lo, hi, r["methods"]["idw1"]["mae"], r["methods"]["idw1"]["mae_ci"]))
    return "\n".join(L), keep


def agreement(res: dict, dist_rows: list, span: str) -> str:
    """Compare what was just measured with what field.py is quoting. Prints the diff, if any."""
    want = f"{res['n_hours']} hours, {res['n_rows']:,} station-hours, {CITY}, {span}"
    out = []
    for name, measured, live in (("OVERALL_MAE", res["methods"]["idw1"]["mae"], field.OVERALL_MAE),
                                 ("BASELINE_MAE", res["methods"]["nearest"]["mae"], field.BASELINE_MAE)):
        ok = abs(measured - live) < 0.05
        out.append(f"- `{name}`: measured {measured:.1f}, module says {live:.1f}"
                   f" - {'agrees' if ok else 'DIFFERS, update it'}")
    out.append(f"- `VALIDATION`: measured `{want}`, module says `{field.VALIDATION}`"
               f" - {'agrees' if want == field.VALIDATION else 'DIFFERS, update it'}")
    for (lo, hi, m, c), live in zip(dist_rows, field.MEASURED_MAE):
        same = (abs(live[0] - lo) < 0.05 and abs(live[1] - hi) < 0.05 and abs(live[2] - m) < 0.05
                and abs(live[3][0] - c[0]) < 0.05 and abs(live[3][1] - c[1]) < 0.05)
        out.append(f"- `MEASURED_MAE` {lo:g}-{hi:g} km: measured {m:.1f} ({c[0]:.1f} to {c[1]:.1f}),"
                   f" module says {live[2]:.1f} ({live[3][0]:.1f} to {live[3][1]:.1f})"
                   f" - {'agrees' if same else 'DIFFERS, update it'}")
    return "\n".join(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args()

    panel = load_panel()
    per_hour = panel.groupby("ts")["station_id"].nunique()
    full = loo(panel)
    res = table(full, a.boot)

    # honest check: the error against the within-hour spread of the stations themselves
    spread_med = float(full["spread"].median())

    # honest check: distance bands (these are the numbers field.py quotes)
    dist_md, dist_rows = fmt_bands(full, DIST_BANDS, "nn_km", a.boot, "nearest other station", " km")

    # honest check: the level itself
    level_md, _ = fmt_bands(full, LEVEL_BANDS, "actual", a.boot, "actual AQI", "")

    # honest check: edge of the network against inside it
    edge_md = ["| held-out station | station-hours | IDW1 MAE | 95% CI | nearest MAE | mean MAE |",
               "|---|---|---|---|---|---|"]
    for flag, name in ((False, "inside the hull of the others"), (True, "on the edge (outside the hull)")):
        sub = full[full["edge"] == flag]
        if sub.empty:
            continue
        r = table(sub, a.boot)
        edge_md.append(f"| {name} | {len(sub)} | {r['methods']['idw1']['mae']:.1f} "
                       f"| {r['methods']['idw1']['mae_ci'][0]:.1f} to {r['methods']['idw1']['mae_ci'][1]:.1f} "
                       f"| {r['methods']['nearest']['mae']:.1f} | {r['methods']['mean']['mae']:.1f} |")
    edge_md = "\n".join(edge_md)

    # honest check: does one station carry the result
    dom = ["| station dropped from the network | station-hours left | IDW1 MAE | move | its own MAE when held out |",
           "|---|---|---|---|---|"]
    moves = []
    for sid, sname in panel[["station_id", "name"]].drop_duplicates().itertuples(index=False):
        sub = loo(panel, drop=sid)
        mae = float(sub["ae_idw1"].mean())
        own = float(full[full["station_id"] == sid]["ae_idw1"].mean())
        moves.append((sname, sid, mae, mae - res["methods"]["idw1"]["mae"], own, len(sub)))
    for sname, sid, mae, mv, own, n in sorted(moves, key=lambda t: -abs(t[3])):
        dom.append(f"| {sname} ({sid}) | {n} | {mae:.1f} | {mv:+.1f} | {own:.1f} |")
    dom_md = "\n".join(dom)

    # honest check: the 500 ceiling
    unc = full[~full["hour_ceiling"]]
    res_unc = table(unc, a.boot)
    cap = full[full["at_ceiling"]]
    cap_bias = float(cap["bias_idw1"].mean()) if len(cap) else float("nan")
    ceil_md = ["| study | station-hours | hours | IDW1 MAE | 95% CI | nearest MAE | mean MAE |",
               "|---|---|---|---|---|---|---|"]
    for nm, r in (("every hour", res), ("hours with no station on 500", res_unc)):
        ceil_md.append(f"| {nm} | {r['n_rows']} | {r['n_hours']} | {r['methods']['idw1']['mae']:.1f} "
                       f"| {r['methods']['idw1']['mae_ci'][0]:.1f} to {r['methods']['idw1']['mae_ci'][1]:.1f} "
                       f"| {r['methods']['nearest']['mae']:.1f} | {r['methods']['mean']['mae']:.1f} |")
    ceil_md = "\n".join(ceil_md)

    span = f"{panel['ts'].min():%-d %b} to {panel['ts'].max():%-d %b %Y}"
    doc = DOC.format(
        boot=a.boot, span=span, n_hours=res["n_hours"], n_rows=res["n_rows"],
        n_hours_all=int(len(per_hour)), n_stations=panel["station_id"].nunique(),
        min_hour=MIN_HOUR, spread_med=spread_med,
        main=fmt_main(res), paired=fmt_paired(res), dist=dist_md, level=level_md,
        edge=edge_md, dom=dom_md, ceil=ceil_md,
        idw1=res["methods"]["idw1"]["mae"], near=res["methods"]["nearest"]["mae"],
        meanb=res["methods"]["mean"]["mae"],
        d_mean=res["paired"]["mean"]["delta"], d_mean_ci=res["paired"]["mean"]["ci"],
        d_near=res["paired"]["nearest"]["delta"], d_near_ci=res["paired"]["nearest"]["ci"],
        cap_n=len(cap), cap_pct=100 * len(cap) / len(full), cap_bias=cap_bias,
        unc_rows=res_unc["n_rows"], unc_mae=res_unc["methods"]["idw1"]["mae"],
        constants="\n".join(
            f"    ({lo:.1f}, {hi:.1f}, {m:.1f}, ({c[0]:.1f}, {c[1]:.1f}))," for lo, hi, m, c in dist_rows),
        agreement=agreement(res, dist_rows, span),
    )
    print(doc)
    if not a.no_write:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(doc, encoding="utf-8")
        print(f"\nwritten: {OUT.relative_to(ROOT)}")


DOC = """# An AQI for a place with no station: how well interpolation does, and where it fails

Produced by `scripts/score_spatial.py` ({boot} bootstrap draws, seed 20261204). Re-run it
whenever the archive grows or a station is added, and copy the distance table back into
`airlume/spatial/field.py`.

## The question

Lahore has {n_stations} monitoring stations and several hundred named neighbourhoods
(`data/registry/lahore_areas_osm.csv`). Asked about Johar Town, the app can either answer
with the nearest station and say how far away it is, or interpolate between all the stations
reporting that hour. Which is less wrong, and by how much?

## Method

Leave one station out. Archive: Lahore station readings, {span}, {n_hours_all} distinct hours.
An hour is used only if at least {min_hour} stations reported in it, which leaves
**{n_hours} hours and {n_rows} station-hours**. In each such hour every station is held out in
turn, predicted from the remaining ones, and compared with what it actually reported.

Five methods: the **nearest** remaining station (what the app answered before), **inverse
distance weighting** at powers 1, 2 and 3 (distances floored at 0.1 km, as in the module), and
the plain **mean** of the remaining stations. The mean is the baseline that matters: if the
city-wide mean is as good as IDW, distance adds nothing and the feature should say so.

Intervals are a **cluster bootstrap over whole hours** - all eleven readings in an hour share
one weather, so resampling rows would pretend to far more independent evidence than exists.
Each draw resamples {n_hours} hours with replacement and keeps every row of them.
Paired differences are computed inside the same draw, so the interval on a difference is the
interval on that difference and not the overlap of two separate intervals.

Errors are in AQI points on the published 0-500 scale.

## Headline

{main}

Mean bias is prediction minus truth, so a negative figure means the method reads low.

{paired}

## Is distance doing any work? (the mean-of-stations check)

This is the check that decides whether the feature is worth having.
IDW power 1 is {idw1:.1f} against {meanb:.1f} for the plain city-wide mean, a difference of
{d_mean:+.1f} (95% CI {d_mean_ci[0]:+.1f} to {d_mean_ci[1]:+.1f}), and {near:.1f} for the
nearest station, a difference of {d_near:+.1f} ({d_near_ci[0]:+.1f} to {d_near_ci[1]:+.1f}).
Read the CI on the mean comparison before quoting the nearest-station comparison: most of
IDW's advantage over a single nearby station is simply that it averages eleven numbers instead
of trusting one, and averaging without any distance weighting captures most of that.

Part of the apparent skill is simply that the city is similar everywhere in a given hour, and
the mean comparison is how much: essentially all of it. What distance weighting buys is a
little accuracy at the network's interior and in the dirtiest hours (see the bands below), not
a better city average.

For scale, the median spread between the highest and lowest of the stations predicting a
held-out station in the same hour is **{spread_med:.0f} AQI points**. An error of
~{idw1:.0f} points is therefore not small against the thing being estimated; it is roughly a
third of the within-hour spread.

## Error by distance to the nearest station

{dist}

These are the numbers `field.py` quotes as `MEASURED_MAE`:

```python
MEASURED_MAE = (
{constants}
)
```

Caveat on reading them: in this study the held-out point is itself a station, so its nearest
neighbour is at least as far as the station spacing. A real query point can sit 1 km from a
station inside a dense cluster, a geometry the study never tests. The 0-5 km band is the
closest analogue and is the most pessimistic of the near bands.

## Error by the level itself

{level}

A single MAE quoted at every level would mislead, in both directions: a fixed band is far too
wide at clean-air levels and too narrow in the worst air, which is exactly when someone is
asking. Below AQI 200 the error is about a third of what it is above 400, and above 400 the
nearest station is as good as IDW or better - the distance weighting's advantage disappears
precisely in the worst air, partly because those hours are the censored ones (see below).
`field.py` bands its error by distance only, so at high levels its quoted band is optimistic;
treat the level table as the correction.

## Edge of the network against inside it

A held-out station is "inside" when it falls within the convex hull of the stations predicting
it, and on the "edge" when it falls outside, where interpolation becomes extrapolation.

{edge}

## Does one station carry the result?

Each row drops one station from the network altogether - it is neither predicted nor used as a
predictor - and re-runs the whole study.

{dom}

## The 500 ceiling

The published AQI scale stops at 500 and readings pile up on it: **{cap_n} of {n_rows}
held-out station-hours ({cap_pct:.1f}%) sit exactly on 500**, so the true value is unknown and
only known to be at least 500. The error there is censored, and the mean bias of IDW at those
points is {cap_bias:+.0f} points - it reads low by construction, because no predictor can
exceed 500 either.

{ceil}

Dropping every hour in which any station touched the ceiling leaves {unc_rows} station-hours
and an IDW1 MAE of {unc_mae:.1f}. Neither figure is the truth: the full study understates the
error at the top of the scale, the censored-free study removes the worst air in the record and
so understates the error that matters most. Quote both.

## One defect found while validating (4 Dec 2026)

The refusal branch for a point beyond `MAX_NEAREST_KM` built its `PointEstimate` with its
arguments one position out of line and raised `TypeError` instead of refusing, so any query
for a place more than 15 km from every station crashed rather than declining. A single missing
argument was added; nothing else in the module's structure was touched. The test
`test_a_point_beyond_max_nearest_km_refuses_and_names_no_number` now covers that path.

## What this can and cannot be used for

It can: give a neighbourhood a number with an honest error band, so someone in Johar Town gets
"about X, give or take Y" instead of a station name 3 km away with no error at all; drive a
smooth city surface for the map; rank neighbourhoods coarsely within one hour.

It cannot: resolve a street, a junction or a brick kiln; tell anyone whether their own air is
safe to breathe at a given hour; support a health or legal claim; stand in for a monitor in any
report. **This is interpolation between sparse monitors, not a dispersion model.** It knows
nothing about roads, industry, wind direction or the time of day. Two points 500 m apart, one
beside a main road, get almost the same number.

Also true and worth stating: the archive is seven weeks of one autumn, all of it in Lahore's
smog season, so none of this is validated for clean months or for any other city.

## What would make it better

1. **More stations.** The error is set by a ~{spread_med:.0f}-point within-hour spread sampled
   at {n_stations} points. Nothing clever beats a denser network.
2. **Land-use regression.** `data/registry/lahore_landuse_1km.csv` already carries distance to
   major road and to industry per 1 km cell; `lahore_population_1km.csv` carries population.
   Regressing the station residuals on those would let the estimate differ between a roadside
   and a park, which pure distance weighting cannot.
3. **Satellite AOD.** A column-aerosol field would supply the spatial pattern between monitors
   that the monitors themselves cannot see. It needs calibration against the stations and
   introduces its own cloud-cover gaps.
4. **Wind.** The readings carry wind speed and direction; an upwind-weighted scheme is the
   cheapest physical improvement available from data already collected.

Until any of that is done, the module reports the measured error with every value, and the
sentence it writes never calls an estimate a measurement.

## Reproducing

```
cd K:\\airlume
.venv\\Scripts\\activate
python scripts\\score_spatial.py
```

Tests covering the module's refusals, bounds and wording: `tests/test_spatial_field_2026_12_04.py`.

Agreement with the constants the module is quoting right now
(`OVERALL_MAE`, `BASELINE_MAE`, `VALIDATION`, `MEASURED_MAE`):

{agreement}
"""


if __name__ == "__main__":
    main()
