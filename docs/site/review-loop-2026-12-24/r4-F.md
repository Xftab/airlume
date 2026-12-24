# r4-F: final independent review (lenses A, B and C)

- Scripts: `/home/claude/loop/work-F/`
- Shots: `/home/claude/loop/shots-r4-F/`
- Data: 24 Dec 06:00 PKT, AQI 268
- Rendering: SwiftShader, with the system font standing in for Archivo
- I gave my scores before reading r3.

## (a) Scores

| # | Category | Score | Why |
|---|---|---|---|
| 1 | Visual design and hierarchy | 8 | Calm, editorial and coherent in both themes. The hero shows the line "Tomorrow morning (06:00–06:00)". The flat-to-3D handoff shows labels twice. |
| 2 | Motion, transitions, hover | 8 | The count-up is tied to the marker. The forecast draws in on scroll and never rewinds. The Ask card eases in both directions. The language switch dips to 0.35 opacity and back. Camera moves hide labels. Reduced motion is clean. Pill labels still drop below 3:1 for 1–2 frames. |
| 3 | Data visualisation | 8 | The heat map is strong: one fill per band, hours per band, a peak column, a typical-hour row and band-position tooltips. The scorecard's Holm states are all correct. On the calibration chart the "100%" tick is clipped. Selecting a station drops the label of the worst one. |
| 4 | UX and task flow | 7.5 | All five resident tasks are answered on the first screen. 27 English and 22 Roman Urdu questions were mostly right, but there are window, tense and clock-time edge cases (defects 1, 4–6). |
| 5 | Accessibility | 8.5 | The tab order is logical, and every Show link puts focus inside the viewport at 1440 and 390. Text contrast passes in both themes. Reflow works at 200% and 400%. The Ask input's focus ring is weak. |
| 6 | Mobile | 8.5 | Page lengths: 8,579 and 8,841 px at 360; 8,449 and 8,795 px at 390. No overflow at any width. Phones get a flat map with a "Show in 3D" button. Touch targets are 44 px. |
| 7 | Content clarity and honesty | 8 | Every number traces to site-data.json. Three wording slips remain: "132 points higher" from a capped 500, a 3-hour-old reading called "current", and a 30-hour question answered at 24 h without saying so. |
| 8 | Performance and polish | 9 | CLS is 0 at 390 and 0.005 at 1440. At 4× throttle, interactions take at most 96 ms. Long tasks: 402 ms at phone load, 146 ms on the language switch. Heap is 3.5 MB on the phone and 12.6 MB at 1440. No page errors in any fixture. |
| | **Mean of 1–8** | **8.2** | |
| 9 | Overall against best-in-class | 8 | |

**Per-lens means:**

| Lens | Categories | Mean |
|---|---|---|
| A | 1–3 | 8.0 |
| B | 4–6 | 8.0 |
| C | 3, 7, 8 | 8.3 |

### Checks that passed

**Number trace.** Every number matches site-data.json:
- now 268 and yesterday 295 (27 lower);
- next 24 h 233–398;
- tonight, 21:00–02:00, averages 377 and peaks at 398 at 01:00;
- worst station "500+" for Shahdara, never 500 alone;
- week high 421 (Wed 23, 23:00) and low 116 (Thu 17, 16:00);
- today so far 347, against 294 over 42 hours on 6 days;
- band hours 9, 18, 87, 51 and 3;
- typical-hour row;
- trust line: 10 points, 15 days, p_holm 0;
- all 13 scorecard cells: ▲ only where p_holm < 0.05; △ for repeat-last at 24 h (0.398) and the 3 Dec version at 24 h (0.397);
- coverage 67–73% and 82%; widths 50 and 176;
- no-portal-input note 18.1 against 28.0, p 0.002, outside the adjusted tests;
- checks band 99.74%, 5,436, 464 of 464 and 40.3%.

**Robustness.** I ran 21 fixtures plus the live data, at 390 and 1440, in both languages: 88 loads. There were 0 page errors, 0 braces, NaN or "undefined" in text, and 0 overflow. The only console output was one warning, "no value for {k}", in the no-scores fixture.

**Ask box.** These all worked:
- Township: no distance or nearest-station claim, in both languages.
- Shahdara: "500 ya us se zyada".
- "2 hours ago": 323.
- "kal raat": 393 (368–421).
- Kids and school: correctly says it is outside the 24 hours.
- Grandmother and Safari Park.
- Injection attempts: no "20", no dialog.

**Project rules.**
- "Digital twin" appears nowhere.
- The formal title is in the footer.
- The claude:search meta exists.
- Nothing is hidden at load or after scrolling.
- The site never says "unseen" or "first chatbot".

## (b) Ranked defects

No blockers.

### Major

1. **Hero line reads "Tomorrow morning (06:00–06:00) about 292"** in English, and "Kal subah (06–06)" in Roman Urdu. This happens whenever the data hour is 06:00, so it is visible right now.
   - Where: `renderHeroNext`, l.1736–1741. Shot: `1440-light-en-now.jpg`.
   - Cause: the r3 single-hour rule was applied to Ask but not to the hero.
   - Fix: when `r.pts.length === 1`, use a new key `hero.next_one`, "{when} at {time}: about {v}", giving "Tomorrow 06:00 about 292". Add it in both languages.
2. **Compare uses a capped value as exact:** "Shahdara is 132 points higher than GT Road" (Urdu: "132 points zyada").
   - Where: l.2612.
   - Fix: use `capDiff(hi.aqi, lo.aqi)`. When it returns `least`, use a new key `ans.cmp_diff_least`, "{hi} is at least {d} points higher than {lo}." Add it in both languages.
3. **A 3-hour-old reading is called current.** The page says "11 of 11 stations current at 06:00 PKT", and Ask says "DHA Phase 6: AQI 196 at 03:00 PKT, number 9 of 11 current stations". The list row shows no time cue.
   - Where: l.1415, `dt > 3*HOUR`.
   - Fix: use `>=`, or keep the rule but add the late badge to any station whose `at` differs from the city hour. Change the meta line to "…; DHA Phase 6 from 03:00".

### Minor

4. **"AQI in 30 hours?" is answered at 24 h without saying so.** Fix: add the outside-the-24-hours prefix that the school answer already uses.
5. **Roman Urdu parsing slips:**
   - "kya kal se behtar hai?" is read as tomorrow. The present tense (hai/tha) should map to yesterday; hoga/hogi to tomorrow.
   - "shaam 6 baje" answers with the 17–20 window (334) instead of 18:00 (326). Fix: parse `(\d{1,2})\s*baje`, adding 12 after shaam or raat.
6. **"best time tomorrow?"** answers 292 at 06:00 without saying that tomorrow is covered only to 06:00. Fix: add that note.
7. **A main line starts in lower case:** "now (06:00) about 268…" (compare_time, English). Fix: capitalise it.
8. **The calibration "100%" tick is clipped by 7 px at every width.** It lies outside `#cal-svg`, which has `overflow: hidden`. Fix: give the last tick `text-anchor: end`, or add 20 px to the right margin.
9. **Test-day counts don't match the JSON.** `testDays()` (l.1532) prints 15 days at 1 h and 14 at 24 h, but the JSON `days` fields say 16 and 15. Fix: have the pipeline emit `days_12h`, or say "15 full-day equivalents".
10. **Pill labels drop below 3:1 for 1–2 frames:**
    - Dark, Portal → 3 Dec: 1.25:1.
    - Light, Portal → 3 Dec: 1.41:1.
    - Light, Overview: 1.8:1.
    Fix: a duplicate label layer clipped by the pill's own clip-path.
11. **The failure state still shows the 6 nav links**, which point at hidden sections. Fix: `.failed ~ header .links { display: none }`, or toggle them from `showFailure`.
12. **Selecting a station drops the worst station's label** (Shahdara 500+; `3d-sel.jpg`). Fix: always label the highest station and the selected one.
13. **Flat-to-3D handoff shows both label sets** ("Shahdara 500+" twice; `1440-light-en-ask.jpg`). Fix: fade the flat labels out over 100 ms before the 3D labels fade in.
14. **The Ask input's focus ring is a 1 px accent border plus the pale `--accent-soft` halo.** Fix: `box-shadow: 0 0 0 2px var(--accent)`.
15. **The flat-map caption on phones** says "Height is AQI… drag to turn" before any 3D is shown. Fix: a separate caption for the flat view.
16. **The station table shows "500"** while the rest of the page shows "500+". Fix: use `aqiStr`.
17. **The "80% range" chart label touches the band** at the 15:00 low (1440).
18. **Zoom edge cases:**
    - At 640 px, "range 164–302" runs 5 px past its column.
    - At 320×450, the sticky header is 143 px, 32% of the viewport.
    Fix: allow the range to wrap, and make the header non-sticky under `(max-height: 500px)`.

## (e) Re-check of r3 defects

**r3-A**

| # | Defect | Status |
|---|---|---|
| 1 | Forecast flash and rewind | Fixed: no rewind on jump scrolls; a wheel scroll shows about 600 of the 700 ms |
| 2 | Pill label | Mostly fixed (defect 10) |
| 3 | Ask card snap | Fixed: 280→511 and back over about 18 frames each way |
| 4 | Skyline seam | Fixed |
| 5 | Dark hovers | Fixed: rows use rgba(242,237,227,.09) |
| 7 | Marker's end frame | Fixed |
| 8 | Labels during camera moves | Partly: the others still hide for about 700 ms |
| 11 | Heat-map shading | Fixed: one fill per band |
| 13 | Desktop strip | Fixed: buttons and the hint |

**r3-B**

| # | Defect | Status |
|---|---|---|
| 1 | compare_time | Fixed in English; partly in Roman Urdu (defect 5) |
| 2 | Best time | Fixed (defect 6) |
| 3 | Show-link focus | Fixed at 1440 and 390 |
| 4 | Flat-map tab stops | Fixed |
| 5 | Mixed languages | Fixed |
| 6 | "150 kya hai" | Fixed |
| 7 | Single-hour windows | Fixed in Ask, not in the hero (defect 1) |
| 13 | Failure state | Partly: source and time added; nav links remain |
| 14 | Hero label | Fixed |
| 16 | Character counter | Fixed |

**r3-C**

| # | Defect | Status |
|---|---|---|
| 1 | "N hours ago" | Fixed |
| 2 | Null CI | Fixed |
| 3 | NaN | Fixed |
| 4 | Negative AQI | Fixed |
| 5 | Range per segment | Fixed |
| 6 | deck.gl cost | Fixed: phones opt in; taps at 1440 stay under 100 ms |
| 7 | No-scores lede | Fixed, but one warning remains |
| 8 | Desktop strip | Fixed |
| 9 | Test days | Fixed as asked, but it now diverges from the JSON (defect 9) |
| 12 | Tonight and New Year wording | Fixed |
| 15 | Week badges | Fixed |

## Verdict

**Ready to update the private artifact once majors 1 and 2 are fixed.** Each is a one-key change in both languages. Major 3 is a 10-minute fix.

There are no blockers. Every number traces, and every project rule holds. The fixtures, reduced motion, phone length and performance are all clean.

**Top 3 remaining improvements:**
1. **Time-window edge cases:** the single-hour hero line, requests past 24 hours, and Roman Urdu tense and "N baje".
2. **Cap- and freshness-aware station wording:** "at least", and the age badge.
3. **Motion and label polish:** the clipped pill label layer, the flat-to-3D handoff, label priority for the worst station, and the clipped calibration tick.

Fixing these would lift UX to about 8.5 and put the overall score near 8.5.
