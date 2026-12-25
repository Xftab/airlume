"""Check the numbers in the Paper 1 draft against the result files of the 25 Dec rerun.

    K:\\airlume\\.venv\\Scripts\\python.exe K:\\airlume\\scripts\\paper1_check_draft_2026_12_25.py

Each entry builds the words the draft should contain from data/eval/paper1_*_2026-12-25.json
and requires them to be there. A number changed in the text, or a result file made on a
different cut, shows up as a MISSING line. Exit code 1 if anything is missing. It checks
the numbers listed here; it cannot vouch for a sentence that is not listed.
"""
from __future__ import annotations

import json
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DRAFT = ROOT / "docs" / "paper" / "paper1-draft-2026-12-24.md"
EVAL = ROOT / "data" / "eval"
TAG = "2026-12-25"


def load() -> dict:
    names = ("numbers", "robustness", "extras", "w1_rescore", "portal_revisions", "portal_reconstruction")
    return {n: json.loads((EVAL / f"paper1_{n}_{TAG}.json").read_text(encoding="utf-8")) for n in names}


def one_dp(v: float) -> str:
    """One decimal, half up, from a value the result file holds to two (11.95 is shown as 12.0)."""
    return str(Decimal(str(v)).quantize(Decimal("0.1"), ROUND_HALF_UP))


def expected(j: dict) -> list[str]:
    n, rob, x, w = j["numbers"], j["robustness"], j["extras"], j["w1_rescore"]
    rv, rec = j["portal_revisions"]["lahore_city_revisions"], j["portal_reconstruction"]
    which = j["portal_revisions"]["which_published_value_the_stations_reproduce"]["all"]
    d, c, s, cov = rob["day_clustered"], w["city_index"], x["series"], x["coverage"]
    st, hold, net = d["station_lahore"], d["station_lahore_holdout"], d["station_network"]
    multi, by_city = d["city_rule_network_multi"], d["city_rule_network_multi_by_city"]
    rules, cap, us = n["lahore_city_rules"], n["cap_after_3nov"], n["us_2024_comparison"]
    ctl, capd, rvd = c["completeness_control"], d["hours_with_capped_station"], d["city_hours_revised"]
    ties, ck, tc = rob["half_ties"]["network"], x["chakwal"], n["table_change_3nov"]
    top, epd, av = n["top_of_scale"], x["epd_fits"], x["averaging_windows_14_to_24_oct"]
    nocorr = n["network_city_index"]["registry_as_of_2_dec"]
    t0, to = w["W1_portal_rule"], w["table_only"]
    l500, n500 = rob["confusion_500"]["lahore"]["all"], rob["confusion_500"]["network"]["all"]
    dec = x["decimal_rounding"]
    nd = n["network_decisive"]

    def ci(v):
        return f"{v['day_bootstrap95'][0]:.2f} to {v['day_bootstrap95'][1]:.2f}".replace("100.00", "100")

    def pct(k, m):
        return round(100 * k / m)

    out = [
        # station function
        f"in {st['pct']:.2f}% of {st['n']:,} Lahore station-hours below the 500 cap",
        f"in {net['pct']:.2f}% of {net['n']:,} station-hours in 40 other cities",
        f"| Dated function, Lahore, 17 Oct to 25 Dec 2026 | {st['n']:,} | {st['pct']:.2f}% | {ci(st)} (day-block bootstrap) | {t0['within1_pct']}% | {t0['mae']:.3f} |",
        f"| {to['n']:,} | {to['exact_pct']}% | {to['exact_ci95'][0]:.2f} to {to['exact_ci95'][1]} (bootstrap) | {to['within1_pct']}% | {to['mae']:.3f} |",
        f"| {hold['n']:,} | {hold['pct']}% | {ci(hold)} (day bootstrap, {hold['days']} days)",
        f"| {net['n']:,} | {net['pct']}% | {ci(net)} (day bootstrap, {net['days']} days)",
        f"| Lahore, published 500 | {l500['published_500']['predicted_500']} | {l500['published_500']['predicted_below_500']} |",
        f"| Lahore, published below 500 | 0 | {l500['published_below_500']['predicted_below_500']:,} |",
        f"| Other cities, published 500 | {n500['published_500']['predicted_500']} | 0 |",
        f"Another {w['rows_portal_500_excluded']} Lahore station-hours ({w['pct_excluded']}%)",
        f"scores {dec['half_up']['pct']}% to {dec['half_even']['pct']}%",
        f"On {av['station_hours']:,} station-hours from 14 to 24 October",
        f"against {av['mae_8h']:.1f} for 8-hour and {av['mae_24h']:.1f} for 24-hour means",
        f"({x['pm10_top_band']['exact']} of {x['pm10_top_band']['n']} PM10-set hours",
        # data
        f"| {n['lahore_station_hours']:,} station-hours, {cov['stations']} stations |",
        f"| {cov['lahore_city_hours']:,} city-hours |",
        f"{s['network_station_hours']:,} station-hours, {s['network_below_500']:,} below the cap ({s['network_stations']} stations)",
        f"{rec['network_city_index_current_hour_rule']['all']['n']:,} city-hours with station rows",
        f"Of {cov['calendar_hours']:,} calendar hours from 17 October, {cov['hours_with_a_lahore_station']} ({cov['pct']}%)",
        f"{cov['night_02_to_05_pct_range'][0]:.0f}% to {cov['night_02_to_05_pct_range'][1]:.0f}% of hours between 02:00 and 05:00",
        f"({cov['matched_with_blank_station_count']} of {cov['matched_city_hours']} matched hours)",
        f"{s['epd_readings']:,} readings, {s['epd_with_both']:,} with both",
        # changes
        f"{tc['before']['match_old_table']:,} of {tc['before']['hours']:,} before the change match the old table",
        f"{tc['after']['match_new_table']:,} of {tc['after']['hours']:,} after it match the new one",
        f"all {top['before']['published_500']} station-hours whose table value was 401 to 499",
        f"{top['after']['published_equals_table']} of {top['after']['hours']} were published at their table value",
        f"up to {x['change_timing_3nov']['max_points_lower']} points lower",
        f"fit {min(epd[y]['conc_at_200'] for y in ('2022', '2023', '2024')):.1f} to {max(epd[y]['conc_at_200'] for y in ('2022', '2023', '2024')):.1f}",
        f"Over the {n['gas_rule']['before_12nov']['hours'] + n['gas_rule']['from_12nov']['hours']} decisive station-hours",
        f"a median {n['gas_rule']['from_12nov']['understatement_median']:.0f} points below the agency’s own table, up to {n['gas_rule']['from_12nov']['understatement_max']:.0f}",
        f"all {nd['published_equals_pm_index']} decisive station-hours ({nd['stations']} stations",
        f"a median {nd['understatement_median']:.0f} points below the agency’s table, up to {nd['understatement_max']:.0f}",
        # city rule
        f"exact in {d['city_rule_lahore']['k']} of {d['city_rule_lahore']['n']} Lahore hours",
        f"Every one of the {d['city_rule_lahore']['days']} days is exact",
        f"{multi['pct']:.2f}% of {multi['n']:,} multi-station hours in {by_city['days']} other cities",
        f"{ties['ties']} of their {ties['multi_station_hours']:,} multi-station hours",
        f"on {ties['ties_that_test']} of which",
        f"half-up value in {ties['testing_published_half_up']}, the half-even value in none, and neither in {ties['ties_that_test'] - ties['testing_published_half_up']}",
        f"{multi['k']:,} of {multi['n']:,} multi-station city-hours in {by_city['days']} cities",
        f"day-clustered {multi['day_bootstrap95'][0]:.1f} to {multi['day_bootstrap95'][1]:.1f} over {multi['days']} days, city-clustered {by_city['day_bootstrap95'][0]:.1f} to {by_city['day_bootstrap95'][1]:.1f}",
        f"{ck['single_hours']:,} single-station hours",
        f"and {ck['single_exact']:,} of them are exact",
        f"Chakwal’s {multi['k'] - nocorr['multi_exact']} misses vanish ({ck['chakwal_exact']} of {ck['chakwal_hours']}",
        f"{nocorr['multi_exact']:,} of the {multi['n']:,} multi-station hours are exact ({100 * nocorr['multi_exact'] / multi['n']:.2f}%)",
        f"Of the remaining {ck['multi_misses'] + ck['single_hours'] - ck['single_exact']} misses",
        f"{ck['misses_17dec_window']} fall in one six-hour window",
        f"100% on {ctl['stated_count_and_we_match']['n']} hours",
        f"on {ctl['blank_count_full_network']['n']} where it states none",
        f"and {ctl['short_of_a_stated_count']['exact_pct']:.0f}% (6 of {ctl['short_of_a_stated_count']['n']})",
    ]
    r = rules["rounded_mean_half_up"]
    out.append(f"| Mean of station AQIs, rounded half up | {r['exact']} (100%) |")
    out.append(f"| {rules['rounded_mean_bankers']['exact']} ({rules['rounded_mean_bankers']['exact_pct']:.1f}%) |")
    for k in ("aqi_of_mean_concentration", "median", "max", "min"):
        v = rules[k]
        share = f" ({v['exact_pct']:.1f}%)" if v["exact"] else ""
        out.append(f"| {v['exact']}{share} | {v['mae']:.1f} | {v['max']:.0f} |")
    out += [
        f"interval {r['exact_wilson95'][0]}% to 100%",
        # cap
        f"all {cap['rule_exact']} complete Lahore hours, and in {cap['hours_with_a_capped_station']} of them ({cap['pct']}%; day-clustered {capd['day_bootstrap95'][0]:.1f} to {capd['day_bootstrap95'][1]:.1f}, {capd['days']} days)",
        f"median of {cap['lift_median']:.0f} points (upper quartile {cap['lift_p75']:.0f}, 90th percentile {cap['lift_p90']:.0f}, maximum {cap['lift_max']:.0f})",
        f"in {cap['lift_ge_10']} hours, at least 50 higher in {cap['lift_ge_50']}, and in a higher band in {cap['band_changes']}",
        f"Since 3 November, {cap['pct']}% (day-clustered 95% interval {capd['day_bootstrap95'][0]:.0f} to {capd['day_bootstrap95'][1]:.0f})",
        # revisions
        f"Of {rv['lahore_city_hours_archived']:,} Lahore city-hours, {rv['changed_at_least_once']} changed",
        f"in {rv['net_changed']} ({rv['net_changed_pct']}%; day-clustered {one_dp(rvd['day_bootstrap95'][0])} to {one_dp(rvd['day_bootstrap95'][1])}, {rvd['days']} days)",
        f"{rv['net_up']} up and {rv['net_down']} down, median change {rv['abs_change_median']:.0f} points, {rv['abs_change_ge_10']} by 10 or more, at most {rv['abs_change_max']:.0f}, and {rv['published_band_changed']} that change band",
        f"in {which['11']['same_read_exact']} of {which['11']['hours']} hours",
        f"in {which['10']['first_published_exact']} of {which['10']['hours']} hours but the final value in only {which['10']['archive_final_exact']}",
        # US table
        f"in {us['us_higher_pct']}% of {us['hours']:,} PM2.5-set",
        f"by a median of {us['us_minus_portal_median']:.0f} points (10th to 90th percentile {us['us_minus_portal_p10_p90'][0]:.0f} to {us['us_minus_portal_p10_p90'][1]:.0f})",
        f"Of the {us['portal_moderate_or_better_hours']} hours",
        f"{us['portal_moderate_or_better_but_us_unhealthy_or_worse']} ({us['share_of_portal_moderate_or_better_hours']}%) would",
        # limitations
        f"holds {cov['pct']}% of calendar hours",
        f"The hold-out ({hold['n']:,} hours, 6 decisive) and the 40 other cities ({net['n']:,} hours, {nd['hours']} decisive)",
    ]
    return out


def missing(text: str, phrases: list[str]) -> list[str]:
    return [p for p in phrases if p not in text]


def main() -> int:
    phrases = expected(load())
    gone = missing(DRAFT.read_text(encoding="utf-8"), phrases)
    for p in gone:
        print("MISSING:", p)
    print(f"{len(phrases) - len(gone)} of {len(phrases)} checked phrases found in the draft")
    return 1 if gone else 0


if __name__ == "__main__":
    raise SystemExit(main())
