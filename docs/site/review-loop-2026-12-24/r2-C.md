# r2-C: data-visualisation, honesty and performance (round 2)

Scripts: `/home/claude/loop/work-C/r2/` (fixtures in `fx/`). Shots: `/home/claude/loop/shots-r2-C/`. Site unedited; line numbers are `v3/index.html`.

## (a) Scores

| # | Category | Score | Why |
|---|---|---|---|
| 1 | Visual design | 7 | Calm and editorial. At 1440 the hero's left column ends about 150 px above the advice card. |
| 2 | Motion | 7 | Compositor-only. Reduced motion is clean. deck.gl init blocks typing. |
| 3 | Data visualisation | 7.5 | Heat-map steps now ΔE about 7, with near-monotone L*. The Holm state is shown and the bars share one scale. The range fill is 1.18:1, and empty states are weak. |
| 4 | UX and task flow | 7 | The hero answers every top task. The Ask chip "Highest this week?" gets a non-answer. |
| 5 | Accessibility | 7 | Text passes (cells at least 4.79:1). The 80% range fails 3:1. |
| 6 | Mobile | 7.5 | No overflow. Roman Urdu at 360 px is 8,889 px (111 px headroom). |
| 7 | Honesty | 7.5 | All rules are kept and all numbers trace. There are Roman Urdu gaps and null-wording bugs. |
| 8 | Performance and polish | 6.5 | Station nulls are robust. Missing scores or an empty week break their sections, and every visit downloads 576 KB gz. |
| | **Mean of 1 to 8** | **7.1** | |
| 9 | Overall | 7 | |

**Number trace.**
- `numcheck_v3.scan` on the full English and Roman Urdu text: 0 unsourced numbers.
- Recomputed and matching: tonight 358, morning 363, school 345, window ranges, low 235 / high 391, +59, worst GT Road 474, "9 of 11 current", band hours, hour means, day peaks, 287 against 261, and coverage 66.6–73.0 (every upper CI below 80 at 1–12 h).
- Holm △ appears only at 24 h against repeat-last (p_holm 0.398) and against the 3 Dec version (0.397). Every ▲ has p_holm < 0.05. This is correct everywhere.

**Performance** (localhost, fonts aborted).

| Measure | Result |
|---|---|
| First contentful paint | 60–176 ms |
| LCP | ≤ 184 ms |
| CLS | 0.0095 at 1440 (`#figs`, at 133 ms); 0 at 768, 390 and 360 |
| Long tasks, 1× | 56–60, 70–76 and 170–296 ms. The last two are deck.gl; its canvas appears at 326–395 ms. |
| Long tasks, 4× at 390 while typing | 214, 297, **413**, 95 ms. A keydown got 263 ms input delay and a 672 ms duration (poor INP). |
| Heap after 30 s | 8.8 MB |
| Scroll at 4× | 47 fps cold at 1440 (p95 50 ms), 58 warm; 58–60 at 390 |
| Render-blocking | None. Fonts print→all; data and copy fetched in parallel. |
| Requests and innerHTML | jsdelivr and fonts.googleapis only; innerHTML static only |
| Sizes | HTML 67 KB gz; deck.gl 576 KB gz |

**Fixtures.**
- **Honest, 0 crashes:** sd-null, all stations null, AQI 612 ("500+") and 0, all stale, fetch failure (Retry panel), deck.gl blocked (flat view), 10 stations.
- **Defective:** no forecast, no scores, and now and week null (below).

## (b) Defects, ranked

1. **Major: a missing `scores` block leaks template tokens.**
   - Evidence: the lede reads "{days} test days, {from} to {to} ({pdays}…) … {k} tests". The scorecard, forest and calibration charts are empty, and the notes read "Notes (0)". There are 9 caught errors (:1874, :3071, :3238, :3280). Shot: `fx-noscores-accuracy.jpg`.
   - Fix:
     - when `!data.scores`, set `#accuracy.na`, hide `.acc-grid`, and show "Accuracy figures are not in this update" (en/ur);
     - make `fill()` blank unfilled `{x}`;
     - make the fc-note skip coverage.
2. **Major: the example chip "Highest this week?" answers "Airlume forecasts only the next 24 hours".**
   - Cause: the trend regex at :2076 runs before the week test at :2079.
   - Fix: map `(highest|peak|lowest|max|min).*(week|hafte)` to `week` first, which answers 404 on Sat 19 at 00:00. Limit trend to future words.
3. **Major: past questions get forecasts.** "What was the AQI yesterday at 10am?" returns "10:00 tomorrow … 388" with no "read as" note.
   - Fix: detect `yesterday|last night|was|tha|thi` and answer from the history ("10:00 yesterday was 272").
4. **Major: an empty forecast draws the portal and CAMS lines outside the card** and leaves an orphan "80% range" label. The hero says nothing, and `fcAria` throws at :1880 (`fx-nofc-forecast.jpg`).
   - Fix:
     - add a plot-rect `clipPath` on the series (:1753, :1755);
     - when `S.air` is empty, show "No Airlume forecast this hour" in the chart, `#finding` and the strip;
     - add a guard in `fcAria`.
5. **Major: "the same as the same hour yesterday" is printed when either value is null** (:2233, where `diff` defaults to 0).
   - Fix: omit the comparison when either value is not a number.
6. **Major: an empty week shows a blank card with only the switch** (`weekModel` reads `cells[0].t` at :2804).
   - Fix: add a guard and the text "No hourly readings for the last 7 days in this update".
7. **Major: deck.gl init hits user input, and every visit downloads 576 KB.**
   - Cause: the idle gate at :2790 checks only scroll. Round 1 loaded it on approach.
   - Fix:
     - track `lastInput` (pointerdown, keydown, input) and require `timeRemaining() > 40 && now - lastInput > 1000`;
     - fetch only when an IntersectionObserver on `#stations` fires (`rootMargin: "1000px"`);
     - add `fetchpriority="low"`.
8. **Major (Roman Urdu): missing keys.**
   - `acc.suggest` and `acc.suggest_w` are absent, so the 24 h table verdicts read in English. Add "adjustment se pehle behtar: ishara hai, pakki baat nahi".
   - `advisory_ur.source` is missing, so the attribution is English (:1505).
9. **Minor (honesty): `acc.sc_sub` omits Holm.** It reads "▲ only where the whole 95% interval is below zero", and on phones this is the only statement of the rule.
   - Fix: "…and it survives the adjustment for {k} tests; △ when only the interval does."
10. **Minor: the essential 80% range fill is 1.18:1 (light) and 1.38:1 (dark), with no edges.**
    - Fix: add 1 px hi and lo strokes in `color-mix(var(--muted) 70%, transparent)` (at least 3:1).
11. **Minor: the flat fallback at 390 drops the worst label (GT Road 474)** (`flat-390.jpg`).
    - Fix: place labels in AQI-descending order with the maximum forced.
12. **Minor: the AQI above 500 case shows "500+" but "▲ 350 higher"** (from the hidden 612), and the answer reads "about 500+".
    - Fix: "at least 238 higher" and "500 or more".
13. **Minor: the calibration headline "7 to 8 in 10" softens "about 7 in 10 at 1–12 h".** Generate "At 1–12 h about 7 in 10, not 8; at 24 h 8 in 10."
14. **Minor: "261 for the same hours across the week" includes today.** The previous six days average 257. Exclude today.
15. **Minor: "Tonight (21–02) about 358" hides the night peak, 391 at 03:00.**
    - Fix: append the peak when it falls between 21:00 and 06:00, and write "9 pm–2 am".
16. **Minor:** all-stale lists 10 identical times (collapse them); all-null leaves an empty 3D plate with no message.
17. **Minor: code.** Dead `void r80/r/lab/worst` (:1784, :1987, :3230, :3246); `key(html)` is always "" (:3057); the old CAMS fallback string remains in code; unused keys `acc.note_noportal`, `ans.health_public` and `wk.outside`; a document-wide MutationObserver at :867.
18. **Minor: the phone hour strip shows 4 of 25 cards with no fade.** Add a 24 px right-edge `mask-image` and a "Swipe for all 24 hours" hint.

## (c) Top 5 changes

1. Empty states for missing scores, an empty forecast and an empty week; `fill()` never prints braces; clip the forecast series (defects 1, 4, 6).
2. Ask routing: week extremes before trend, and a past-tense intent (defects 2, 3).
3. Gate deck.gl on approach and on input-idle (defect 7).
4. Null- and cap-safe wording, and the missing Roman Urdu keys (defects 5, 8, 12).
5. Honest encodings: range edges at 3:1, Holm in the scorecard rule, the calibration headline, and the night peak (defects 9, 10, 13, 15).

## (e) r1 defects re-checked

| # | r1 defect | Status | Evidence |
|---|---|---|---|
| 1 | Null crash | Fixed | 0 errors in the null fixtures |
| 2 | Null shown as 0 | Fixed | "–", "No reading", "sent no reading" |
| 3 | Formal title | Fixed | In the footer in both languages |
| 4–5 | Bar scale, invisible values | Fixed | 474→190, 230→92 px on a 200 px track; values outside |
| 6 | Stale shown as now | Fixed | Out of the ranks; "yesterday 21:00"; 35% column |
| 7 | CAMS claim | Fixed | Remains only as a code fallback |
| 8 | Suggestive state | Fixed | The rule line is incomplete (defect 9) |
| 9 | Coverage wording | Fixed | The headline softens (defect 13) |
| 10 | deck.gl freeze | Partly | Moved to idle, but 297 and 413 ms tasks hit typing, and it now loads on every visit |
| 11 | Data failure | Fixed | Retry panel; 0 skeletons left |
| 12 | Flat label overlap | Partly | Fine at 1440; the worst label is dropped at 390 |
| 13–15 | Not-yet key, markers, axis break | Fixed | |
| 16 | Hard-coded counts | Fixed | The 10-station fixture reads "10" |
| 17 | Code and network | Mostly | 3 unused keys; new dead `void` lines |
