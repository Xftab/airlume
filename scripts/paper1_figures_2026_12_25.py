"""The four figures of Paper 1, drawn from the data at commit bc998b50 (25 Dec 2026).

    K:\\airlume\\.venv\\Scripts\\python.exe K:\\airlume\\scripts\\paper1_rerun_2026_12_25.py
    K:\\airlume\\.venv\\Scripts\\python.exe K:\\airlume\\scripts\\paper1_figures_2026_12_25.py

Points are read from the archive at the cut; the rates in Figures 3 and 4b are read from the
result files the first command writes, so a figure cannot disagree with the text. Writes
docs/paper/figures/fig1..fig4 as PNG at 400 dpi, 183 mm (a full page width), 7 pt or larger.
Needs git and matplotlib; no network, no keys.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from airlume import aqi as A  # noqa: E402
from scripts import paper1_numbers_2026_12_24 as P  # noqa: E402
from scripts import portal_revisions_2026_12_17 as PV  # noqa: E402
from scripts.paper1_rerun_2026_12_25 import TAG, at_cut  # noqa: E402

FIGS = ROOT / "docs" / "paper" / "figures"
EVAL = ROOT / "data" / "eval"
ORANGE, BLUE, PALE, GREY, DARK = "#C1691C", "#1F5FA8", "#9BB3D6", "#7A7A7A", "#333333"
PKT = "Asia/Karachi"

plt.rcParams.update({
    "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8, "xtick.labelsize": 7, "ytick.labelsize": 7,
    "legend.fontsize": 7, "legend.frameon": False, "axes.spines.top": False, "axes.spines.right": False,
    "xtick.direction": "out", "ytick.direction": "out", "savefig.dpi": 400, "axes.titlelocation": "left",
})


def letter(ax, s: str, dx: float = -0.16) -> None:
    ax.text(dx, 1.04, s, transform=ax.transAxes, fontsize=10, fontweight="bold", va="bottom")


def save(fig, name: str) -> None:
    FIGS.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGS / name, metadata={"Software": None})
    plt.close(fig)
    print(f"written docs/paper/figures/{name}")


def load(name: str) -> dict:
    return json.loads((EVAL / f"paper1_{name}_{TAG}.json").read_text(encoding="utf-8"))


# ---------------------------------------------------------------- data

def fig1_data(r: pd.DataFrame) -> dict:
    a = r[(r.portal_dominant == "PM25") & r.pm25.between(30, 160) & (r.aqi < 500)]
    top = r[r.pm25.notna() | r.pm10.notna()].copy()
    top["table"] = [max([v for v in (A.sub_index("pm25", P._f(x)), A.sub_index("pm10", P._f(y))) if v is not None],
                        default=np.nan) for x, y in zip(top.pm25, top.pm10)]
    top = top[(top.table > 400) & (top.table < 500)]
    change = pd.Timestamp(A.PK_PORTAL_V2_FROM)
    return {"a_before": a[a.ts < change], "a_after": a[a.ts >= change],
            "b_before": top[top.ts < change], "b_after": top[top.ts >= change]}


def annexure_pm25(c: np.ndarray) -> np.ndarray:
    """The 2022 annexure's PM2.5 line through its band edges (150 at 70, 200 at 140)."""
    return np.interp(c, [0, 15, 35, 70, 140, 250, 350], [0, 50, 100, 150, 200, 300, 400])


# ---------------------------------------------------------------- figures

def figure1(d: dict) -> None:
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(7.2, 3.2), layout="constrained",
                                 gridspec_kw={"width_ratios": [1.45, 1]})
    for key, colour, marker, label in (("a_before", ORANGE, "o", "Before 3 Nov 2026"),
                                       ("a_after", BLUE, "s", "From 3 Nov 2026")):
        g = d[key]
        ax.scatter(g.pm25, g.aqi, s=8, c=colour, marker=marker, alpha=0.55, linewidths=0,
                   label=f"{label} (n = {len(g):,})")
    c = np.linspace(24, 165, 600)
    ax.plot(c, annexure_pm25(c), "--", color=DARK, lw=1.2, label="Published table (Annexure IV, 2022)")
    ax.set_xlim(24, 165)
    ax.set_ylim(75, 235)
    ax.annotate("AQI 200 at 150, not 140", xy=(148.5, 199.5), xytext=(108, 219), fontsize=7, ha="center",
                arrowprops={"arrowstyle": "-", "color": DARK, "lw": 0.7})
    ax.annotate("AQI 150 at 70 \u2192 75 \u00b5g/m\u00b3", xy=(73, 149.5), xytext=(48, 193), fontsize=7,
                ha="center", arrowprops={"arrowstyle": "-", "color": DARK, "lw": 0.7})
    ax.set_xlabel("Hourly PM$_{2.5}$ (\u00b5g/m\u00b3)")
    ax.set_ylabel("Published station AQI")
    ax.set_title("PM$_{2.5}$-set hours, Lahore")
    ax.legend(loc="lower right", markerscale=1.8)
    letter(ax, "a", -0.13)

    for key, colour, marker, label in (("b_before", ORANGE, "o", "Before 3 Nov"), ("b_after", BLUE, "s", "From 3 Nov")):
        g = d[key]
        bx.scatter(g.table, g.aqi, s=9, c=colour, marker=marker, alpha=0.55, linewidths=0,
                   label=f"{label} (n = {len(g):,})")
    bx.plot([401, 499], [401, 499], "--", color=DARK, lw=0.9, label="Published = table", zorder=0)
    bx.set_xlim(395, 505)
    bx.set_ylim(394, 508)
    bx.set_xlabel("Particulate sub-index on the table")
    bx.set_ylabel("Published station AQI")
    bx.set_title("Top band (table value 401\u2013499)")
    bx.legend(loc="lower right", markerscale=1.8)
    letter(bx, "b")
    save(fig, "fig1_table_and_cap.png")


def figure2(d: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(7.2, 2.9), layout="constrained")
    t = d.ts.dt.tz_convert(PKT).dt.tz_localize(None)
    y = d.published - d.gas_index
    gas = d.portal_names_gas
    ax.axhline(0, color="#BBBBBB", lw=0.8, zorder=0)
    ax.scatter(t[gas], y[gas], s=20, c=BLUE, marker="o", label=f"Portal names a gas (n = {int(gas.sum())})")
    ax.scatter(t[~gas], y[~gas], s=26, facecolors="none", edgecolors=ORANGE, marker="^",
               label=f"Portal names PM$_{{2.5}}$ or PM$_{{10}}$ (n = {int((~gas).sum())})")
    change = pd.Timestamp("2026-11-12")
    ax.axvline(change, color=GREY, ls=":", lw=1)
    ax.text(change - pd.Timedelta(days=0.5), y.min() * 0.6, "12 Nov 2026", ha="right", color="#555555", fontsize=7)
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.MO))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.set_ylabel("Published AQI \u2212 gas sub-index")
    ax.set_title("Decisive station-hours: a gas out-reads PM on the published table (Lahore)")
    fig.legend(loc="outside lower center", ncols=2)
    save(fig, "fig2_gas_rule.png")


def figure3(control: dict, rules: dict) -> None:
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(7.2, 3.1), layout="constrained")
    ladder = (("stated_count_and_we_match", "Portal states a count;\nwe hold it", BLUE),
              ("blank_count_full_network", "No count stated;\nwe hold all 11", BLUE),
              ("blank_count_one_station_short", "No count stated;\none station short", PALE),
              ("blank_count_more_than_one_short", "No count stated;\n2 or more short", PALE),
              ("short_of_a_stated_count", "Portal states a count;\nwe are short", PALE))
    rows = [(label, round(control[k]["exact_pct"] * control[k]["n"] / 100), control[k]["n"], colour, None)
            for k, label, colour in ladder]
    names = (("rounded_mean_half_up", "Mean of station AQIs,\nrounded half up", BLUE),
             ("rounded_mean_bankers", "Mean, rounded\nhalf to even", GREY),
             ("aqi_of_mean_concentration", "AQI of mean\nconcentration", GREY),
             ("median", "Median of\nstation AQIs", GREY),
             ("max", "Highest station", GREY), ("min", "Lowest station", GREY))
    rows_b = [(label, rules[k]["exact"], rules[k]["n"], colour,
               None if k.startswith("rounded") else rules[k]["mae"]) for k, label, colour in names]
    for axis, data, title, s, dx in ((ax, rows, "By station completeness", "a", -0.44),
                                     (bx, rows_b, f"Six rules, {rows_b[0][2]} complete hours", "b", -0.52)):
        for i, (label, k, n, colour, mae) in enumerate(data):
            pct = 100 * k / n
            lo, hi = P.wilson(k, n)
            axis.barh(i, pct, color=colour, height=0.64)
            axis.errorbar(pct, i, xerr=[[max(pct - lo, 0)], [max(hi - pct, 0)]], color=DARK, capsize=2.5, lw=1)
            text = f"{k}/{n}" + (f"  (MAE {mae:.1f})" if mae is not None else "")
            if pct > 50:
                axis.text(3, i, text, va="center", color="white" if colour != PALE else "black", fontsize=7)
            else:
                axis.text(hi + 3, i, text, va="center", color=DARK, fontsize=7)
        axis.set_yticks(range(len(data)), [row[0] for row in data])
        axis.invert_yaxis()
        axis.set_xlim(0, 106)
        axis.set_xlabel("Hours reproduced exactly (%)")
        axis.set_title(title)
        letter(axis, s, dx)
    save(fig, "fig3_city_index.png")


def figure4(diff: pd.Series, total: int, which: dict) -> None:
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(7.2, 3.0), layout="constrained",
                                 gridspec_kw={"width_ratios": [1.1, 1]})
    edges = np.arange(4 * np.floor(diff.min() / 4), diff.max() + 4.1, 4)
    ax.hist(diff, bins=edges, color=BLUE, edgecolor="white", linewidth=0.6)
    ax.axvline(0, color=GREY, ls=":", lw=1)
    ax.text(0.98, 0.95, f"{int((diff > 0).sum())} up, {int((diff < 0).sum())} down\n"
                        f"median |change| {diff.abs().median():.0f}, max {diff.abs().max():.0f}",
            transform=ax.transAxes, ha="right", va="top", fontsize=7)
    ax.set_xlabel("Final \u2212 first-published city AQI")
    ax.set_ylabel("Lahore city-hours")
    ax.set_title(f"{len(diff)} of {total:,} hours revised")
    letter(ax, "a", -0.13)

    series = (("first_published_exact", "First published", PALE, "///"),
              ("same_read_exact", "Same read", BLUE, ""), ("archive_final_exact", "Final (archive)", GREY, ".."))
    held = ("11", "10")
    for j, (key, label, colour, hatch) in enumerate(series):
        for i, h in enumerate(held):
            n, k = which[h]["hours"], which[h][key]
            pct = 100 * k / n
            lo, hi = P.wilson(k, n)
            x = i + (j - 1) * 0.26
            bx.bar(x, pct, width=0.26, color=colour, hatch=hatch, edgecolor="white", linewidth=0,
                   label=label if i == 0 else None)
            bx.errorbar(x, pct, yerr=[[max(pct - lo, 0)], [max(hi - pct, 0)]], color=DARK, capsize=2.5, lw=1)
    bx.set_xticks(range(len(held)), [f"{h} stations held\n(n = {which[h]['hours']})" for h in held])
    bx.set_ylim(0, 108)
    bx.set_ylabel("Reproduced exactly (%)")
    bx.set_title("Which published value matches")
    fig.legend(*bx.get_legend_handles_labels(), loc="outside lower right", ncols=3)
    letter(bx, "b")
    save(fig, "fig4_revisions.png")


def main() -> int:
    numbers, w1, revisions = load("numbers"), load("w1_rescore"), load("portal_revisions")
    with at_cut():
        r = P.lahore_readings()
        figure1(fig1_data(r))
        figure2(P.decisive(r)[1])
        figure3(w1["city_index"]["completeness_control"], numbers["lahore_city_rules"])
        _, replaced = PV.parse(PV._history())
    lc = replaced[(replaced.table == "city_hourly") & (replaced.id == "PB-LHE")
                  & replaced.old.notna() & replaced.new.notna()].sort_values("commit")
    per = lc.groupby("ts").agg(first=("old", "first"), final=("new", "last"))
    per = per[(per.index >= PV.START) & (per["first"] != per.final)]
    rev = revisions["lahore_city_revisions"]
    assert len(per) == rev["net_changed"], (len(per), rev["net_changed"])
    figure4(per.final - per["first"], rev["lahore_city_hours_archived"],
            revisions["which_published_value_the_stations_reproduce"]["all"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
