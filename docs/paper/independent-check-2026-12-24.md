# Independent verification of Paper 1 draft (doc rev 23, 24 Dec 2026)

Data: repo `/home/claude/air2`, archive to 24 Dec 11:00 PKT, git history (752 archive commits). I wrote my own AQI function (`myaqi.py`), my own git parser (it reads every file version through `git cat-file`, not `git log -p`), and my own city, cap and US code. I used `airlume` only for the district-alias map. Scratch is in `/home/claude/verify/`.

## 1. Claim table

| Claim | Manuscript | Verifier | Verdict | Note |
|---|---|---|---|---|
| Lahore rows, at 500 | 6,727; 616 (9.2%) | 6,727; 616 (9.2%) | OK | |
| Dated function exact | 99.77% of 6,111 | 99.77% (6,097/6,111) | OK | Within 1 point 99.98%, MAE 0.007 |
| Day-block CI | 99.62 to 99.89 | 99.63 to 99.90 (other seed); Wilson 99.62 to 99.86 | OK | |
| Table-only | 99.23% | 99.23% | OK | |
| Decimal rounding | about 99.5% | 99.56% | OK | Round half up and half even give the same results |
| Days | 65 | 65 | OK | |
| Hold-out | 1,230, 99.76%, 6 decisive | 1,230, 99.76%, 6 decisive, all exact; table-only off by 1 to 64 | OK | The CI "99.46 to 100" is from the bootstrap. Wilson gives 99.29 to 99.92 |
| Outside Lahore | 5,717/5,734, 69 stations, **41 cities** | 5,717/5,734, 69 stations, **40 cities** | MISMATCH | "41" counts unmapped NET-036 as a city called "unknown". 5,734 is the below-cap count (5,853 archived, 119 at 500), but the Data table calls it the archived size |
| 3 Nov: old vs new table | 1,019/1,020; 973/975 | same | OK | |
| Fitted edges | 70.00 to 74.96; 149.98 / 149.87; R² ≥ 0.9995 | same | OK | |
| Top band | 125/125 at 500; 424/424 | same | OK | |
| "up to 7 points lower" | 7 | max(old − new) = 7 (at 69.7 µg/m³); never negative | OK | |
| Change timing "05:00 to 07:00 UTC, same hour" | 2 h | Top band: last capped 05:00 UTC, first opened **14:00 UTC**. PM2.5 edge: last old-only 1 Nov 08:00 UTC, first new-only 3 Nov 07:00 UTC | UNSUPPORTED | The 2 h window exists only if both changes happened at the same moment |
| AQI-200 edge 140 in reports | 140.3, reports 2021 to 2024 | 2022/23/24 each fit 140.0 to 140.4; 2021 is noisy (112.7, SD 19); pooled 2021 to 2024 gives 138.2; **no PM2.5 rows in 2025** | Partly | "before the portal launched" is unsupported |
| Gas rule counts | 165; 132 / 33; labels; same gas; 86/28/18 | identical | OK | |
| Understatement; hours; CO | median 18, max 69; 14 to 22 h; 19/33 | same (min 1) | OK | |
| Decisive definition | gas > PM on the table in force | Applied correctly; 0 missing labels; 4 ties excluded | OK, but incomplete | 72 rows have a gas above its last fitted band (refused). After 12 Nov at least 3 of these are decisive under any monotone continuation (LHR-BR, 25 Nov 19:00 to 21:00, NO2 180.3 to 252.9 µg/m³, PM index 184 to 199). All were published = PM. None contradicts the rule |
| "Gases still count when PM missing" | 12 Nov 23:00, LHR-EG | That hour lies **inside** the change window (11 Nov 18:00 to 13 Nov 19:00). No PM-missing hour exists after it, in Lahore or the network | UNSUPPORTED | |
| City rule | 514/514; 513; 21 (MAE 15.8, max 92); 14; 0; 0 | identical; one tie | OK | Wilson 99.26 to 100 OK |
| Ladder | 329, 185, 7/17, 1/9, 6/106; 211 blank | identical; 0 hours where we hold more than stated | OK | The "complete" set includes 26 hours where the portal states 10 and we hold 10. This assumes the same 10 stations |
| Network city | 2,882/2,909 (99.07%), 97.70% without | Same totals (project alias map); misses 27 = 13 + 14 | OK | **1,423 of 2,909 hours are single-station** (city = station, a trivial test). Multi-station: 1,463/1,486 (98.45%). The 13-miss window is 17 Dec 19:00 to 18 Dec 00:00 |
| NET-036 to Chakwal | by coordinates | 0.6 km from Chakwal's city point; next city Talagang 41 km; portal id 36 sits in the 32 to 39 "DC Office <district>" series | Justified but post hoc | It is checked on the same 40 hours that prompted it (52/92 to 92/92) |
| Cap | 201/514 (39.1%); median 4, p90 51, max 113; 84; 22; 23 | identical | Numbers OK, method flawed | **72 of the 201 hours fall before 3 Nov, where no estimate is attempted (lift fixed at 0).** Post-3-Nov hours: n=129, median 17, p90 62. Before 3 Nov, true table values show the old saturation **raised** the city figure in 37 of 72 hours (by up to 28) |
| Revisions | 243; 99; 144 (8.8%); 89 up / 55 down; median 6; 45 ≥10; max 69; 11 band | identical, once commits that share a timestamp are ordered topologically | OK | Station keys revised: 0 of 7,184 Lahore; 28 in the network |
| Which value | 488/488; 73/107; 38/107 | identical (485/488 first-published) | OK | "thus publishes the mean of the stations reported so far" leaves 34 of 107 hours unexplained |
| US 2024 | 4,189; 99.2%; +23 (12 to 72); 326/668 (48.8%); 60 µg/m³: 132 vs 154 | identical | OK | 132 applies to the post-3-Nov table only (136 before). The US value is capped at 500 in 233 rows |
| Coverage | 646/1,644 (39.3%); 13 to 16% at night; 62 to 72% at 19 to 21 h | 646 (39.3%); 13 to 16%; 61 to 72% | OK | |
| 8-h vs hourly "210-hour sample" | MAE 1.7 / 45.1 / 54.7 | Not in any listed script. Docs say 2,206 station-hours over 210 hours, 14 to 24 Oct, on the 16 Oct table | UNSUPPORTED by the code statement | |
| Calendar 62/63 | read 11 Dec | The 24 Dec JSON holds no calendar result | UNSUPPORTED by the 24 Dec run | |

## 2. Ranked problems and suggested rewording

1. **Cap effect: the median is diluted by construction (Section 5.4, Abstract).** Before 3 Nov no estimate is made, and the old table published 500 for values of 401 to 499, so it overstated the city figure as often as it understated it. Suggested wording: "In 201 of the 514 complete hours (39.1%) at least one station was published at 500. On the 129 such hours after the top band opened on 3 November, restoring the capped stations' estimated values would raise the city figure by a median of 17 points (90th percentile 62, maximum 113)." Recompute the ≥10, ≥50 and band-change counts on those 129 hours. Add: "Before 3 November the saturation at 400 also raised some city values."
2. **"Gases still count when particulates are missing" (5.2c) is unsupported.** The only PM-missing hour falls inside the 49-hour change window. Delete the sentence, or write: "We observed no post-change hour without particulate data, so the rule for that case is untested."
3. **The 3 November timing is overstated (5.2b, Limitations).** Suggested wording: "The top band opened between 05:00 and 14:00 UTC on 3 November. The 150 edge moved between 1 Nov 08:00 and 3 Nov 07:00 UTC. Both are consistent with one change at 05:00 to 07:00 UTC." Delete "The same hour" and "the 3 November change within two [hours]".
4. **"Each change lowers or hides the reading" (Discussion) is contradicted by the paper's own change (d).** The band-name change made labels stricter. The pre-3-Nov saturation also raised values. Suggested wording: "The three changes to the arithmetic each lower the index for some concentrations; the relabelling in (d) went the other way."
5. **Network city rate inflated by single-station cities (5.3, Contributions).** Lead with "1,463 of 1,486 multi-station city-hours (98.45%)", and give single-station hours separately. Keep the NET-036 disclosure. Add the evidence that it belongs to Chakwal (0.6 km from Chakwal; id in the DC-Office series) and state that the fix is confirmed only on the hours that prompted it.
6. **"41 other cities" should be 40** (Abstract, Contributions, Table 5.1, Discussion). In the Data table, write "5,853 station-hours (5,734 below the cap)".
7. **In-sample tuning is not disclosed (4.1, 4.8).** The O3 195 to 260 and NO2 130 to 180 bands (6 Nov), the PM2.5 401 to 500 band (fitted 2 Dec on 39 archive rows), both dated rules, and the binary-float rounding (99.77% against 99.56%) were all chosen on the scored archive. Suggested wording: "The Lahore rate is partly in-sample; the hold-out (1,230 hours) and the network (5,734) are the out-of-sample tests." Also say why O3 and NO2 above AQI 200 are refused when Annexure IV prints those bands.
8. **The split dates were found from the data.** The before/after counts for the gas rule and the 3 Nov change are descriptive, not tests. Strengthen with evidence the draft omits: **45 decisive network station-hours (11 to 24 Dec), all published at the PM index, with the label never a gas**, plus the 3 refused-NO2 hours from item 3 of the table. Suggested wording: "Out of sample, 6 Lahore and 45 network decisive hours all follow the rule."
9. **"before the portal launched" (5.2a, Contributions).** The reports hold no PM2.5 rows after 2024, and the dashboard existed in 2025. Suggested wording: "between the 2024 reports and the start of our archive (16 Oct 2026)". Report the fit as "140.0 to 140.4 in 2022 to 2024" (2021 rows are noisy).
10. **The code and data statements are inaccurate.** The 8-h/24-h comparison, the 62/63 calendar days, 140.3 and 99.5% do not come from the five scripts or the 24 Dec run. Either add them to `paper1_numbers` or say "from earlier runs (dates)". Rephrase the 210-hour sample as "2,206 station-hours, 14 to 24 Oct".
11. **The three "four" lists disagree** (Abstract "four features", Contributions "four changes", 5.2 (a) to (d)). Use one enumeration.
12. **Smaller points.**
    - Revisions: say "73 of 107 consistent with" rather than "thus".
    - The hold-out CI's upper bound of 100 is a bootstrap artefact; use Wilson (99.29 to 99.92).
    - Network "CI not computed": Wilson is 99.53 to 99.81.
    - The 60 µg/m³ example applies to the current table.
    - The 500-cap exclusion is harmless: 614 of 616 such rows are predicted 500. The other 2 are SO2-labelled rows above the SO2 table, which the function cannot score.
    - Order 355 is dated 1 Oct and effective 3 Oct; make the two mentions agree.
    - The hold-out claim is supported by git: the gas-rule script was committed 7 Dec 20:14 PKT (`3bfb5596`). Cite it.
