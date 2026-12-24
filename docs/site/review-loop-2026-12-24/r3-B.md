# r3 lens B: UX, accessibility (WCAG 2.2 AA), mobile

Work: `/home/claude/loop/work-B/r3/`; shots: `/home/claude/loop/shots-r3-B/`. Fonts blocked (system fallback). Console: only the font error.

## (a) Scores (given before reading r2-B)

| # | Category | Score | Why |
|---|---|---|---|
| 1 | Visual design | 8 | Clear hierarchy; 120 px dead space in the 1440 advice card |
| 2 | Motion | 7.5 | Not my depth; reduced motion is clean |
| 3 | Data visualisation | 8 | Honest scorecard, distinct heat-map rings; clipped tooltip |
| 4 | UX and task flow | 8 | All 5 tasks answered in the hero. Comparison and "best time" questions fail; two Show links land off-screen |
| 5 | Accessibility | 8 | Strong base; flat-map stops and focus placement remain |
| 6 | Mobile | 8 | No overflow; 8,488–8,931 px; answers up to 784 px tall |
| 7 | Content and honesty | 8 | Range caveats are honest; answers mix languages; "20:00–20:00, 346 to 346" |
| 8 | Performance and polish | 7.5 | Retry reloads cleanly, but dead nav links remain; a `{n}` warning |
| | **Mean 1–8** | **7.9** | |
| 9 | Overall | **7.5** | IQAir-level on the first screen; the reader's edges and focus placement keep it from 9 |

**Resident tasks** (scrolls/taps; EN and UR equal):

| Task | 390 touch | 360 | 1440 |
|---|---|---|---|
| Safe now? | 0 (y 226) | 0 | 0 |
| Tonight / tomorrow | 0 (y 450) | 0 | 0 |
| Child / elderly | 1 short; +1 tap "2 more" | 1 | 0 |
| Worst area | 0 (hero); list 4.0 screens | 0; 4.6 | 0 |
| Trust | 0 (y 545); 1 tap to `#acc-title` | 0 | 0 |

**Ask box:** 36 questions (26 in each UI, plus 10 extra in English). 25 good, 7 weak, 4 wrong.
- **Good:** kids/school, aaj raat walk, kal raat tha (296), kal subah hogi (363), 321, typo, grandmother, Safari Park, stale Gulberg, highest week (404), yesterday 10 am (272), 24 h reliability, empty input, HTML injection (text, 0 dialogs).
- **Wrong and weak:** defects 1, 2 and 5–9.

## (b) Ranked defects

**Major**

1. **Comparison questions are misrouted.**
   - "Will tomorrow be better than today?" gets the accuracy answer, because `better than|behtar` is in the accuracy regex (l.2243). "Kya kal aaj se behtar hogi?" gets "only the next 24 hours", although tomorrow is in the window (l.2242). Evidence: `ask2.json`.
   - Fix: a `compare_time` intent before trend and accuracy, `/(better|worse|behtar|bura|kharab).*(than|se|today|aaj|now|abhi|yesterday)/`; accuracy only with `forecast|portal|model|accura`. Answer: "Tomorrow 00–19 averages about 334, against 287 today so far: worse."
2. **"Best time" is not answered.** "When is the best time to go out tomorrow?" gets the 00–19 average.
   - Fix: when `/(best time|kab|sab se kam|lowest|cleanest|least)/` appears with a forecast window, say: "Lowest expected: 235 at 15:00 tomorrow (80% range 173–304), still Unhealthy."
3. **Show links land focus off-screen.**
   - "Show the scores" focuses `#sc-detail` at top 913 (viewport 900) at 1440, and at top 925 (viewport 844) at 390. Cause: l.2558 scrolls to `#accuracy`, and `focusTo` uses `preventScroll` (l.2573). Evidence: `show-scores-390.jpg`.
   - "Show the station" at 390 focuses the GT Road row at 834–878 of 844 px, so 10 px are visible (`show-station-390.jpg`).
   - Fix: focus the pressed `.sc-c` cell (its label carries the verdict), or `scrollToEl($("#sc-detail"),"center")`. For the station row, `row.scrollIntoView({block:"center"})` after the map scroll.
4. **Flat map before 3D loads.**
   - `#map-flat` circles (l.3016) have `tabindex=0 role=button` inside `svg role="img"` (l.3005), so they are focusable but presentational (nameless). They add 10 stops in ascending AQI order (Multan Road first), duplicating the list. With focus in the map, deck.gl never initialises (still flat after 10 s, `flat.py`).
   - Fix: drop `tabindex` and `role` from the circles (`#st-list` is the equivalent), and give the svg a summary label.

**Minor**

5. **Mixed languages.** The main line follows the question, the meta lines follow the UI ("Main ne ise yun samjha" under an English main, `ask-ur-13.jpg`). `isRomanUrdu` (l.2195) lacks `kahan|milega|chahiye|kyun|se`, so "N95 kahan se milega?" is answered in English. Fix: one language per answer; extend the list.
6. **"AQI 150 kya hai" gets the current reading.** Fix: add `\b\d{2,3}\b.*\b(kya|matlab)\b` to the explain regex (l.2236).
7. **"This evening (20:00–20:00) … 346 to 346."** Fix: for 1 covered hour, "At 20:00, the only evening hour left: about 346 (range 311–390)."
8. **Phone answers run 733–784 px;** the calibration line repeats in every forecast answer. Fix: fold it into "More" on phones.
9. **No verdicts.** "Is it better than yesterday?" and "Will it be worse tonight?" give only numbers; add "Worse: 59 higher". Township gets no nearest station; reuse the Safari Park logic.
10. **Heat-map grid keys** (`keys.json`):
    - PageDown scrolls the page (cell top 564 to −160) without moving the cell; Ctrl+End stays in the row; at 390 the headers read "We 23"; the `.gapc` spacer is an empty header and cell.
    - Fix: handle PageUp/PageDown and Ctrl+Home/End; `aria-label="Wed 23 Dec"` on headers; `aria-hidden` on the spacer.
11. **Strip and scorecard arrows don't update the tooltip or `#sc-detail`** (Enter needed); the heat map does. Fix: update on focus, live region debounced 250 ms.
12. **Heat-map tooltip clipped above the top row** (`focus-wk-1440.jpg`). Fix: flip below near the top.
13. **Failure state.**
    - Retry (`location.reload`, l.3892) works, but the 6 nav links point at hidden sections, there is no alternative source, and the console warns "no value for {n}". Fix: hide `#links` when failed; add "Official figures: aqi.punjab.gov.pk" and "Last tried hh:mm".
14. **Hero label stays English in Roman Urdu** (l.1531). Translate `hero.label`.
15. **Hero times:** "night peak 391 at 3 am" beside "391 at 03:00 tomorrow", and "Tonight (9 pm–2 am)" excludes its own peak. Fix: one clock style, "9 pm–3 am".
16. **300 characters cut silently to 200** (`maxlength`). Add a counter from 180.
17. **Unnamed containers:**
    - `#answer` (article) and the `.tw` scroller in `#wk-more` (a Tab stop) have no name. Fix: `aria-labelledby`, plus `role="region" tabindex="0"` on `.tw`.
18. **Phone length:** Roman Urdu at 360 is 8,931 px (69 px headroom). Any addition needs a trim.

**Passed:** skip link, landmarks, headings; single-stop strip and scorecard; quiet live regions (0 announcements in 60 s, silent language switch); text contrast ≥ 4.9:1 in both themes (seg-pill 1.04:1 flags are false positives); buttons ≥ 44 px on touch; reflow at 200% and 400%; text spacing; reduced motion.

## (c) Top 5 changes

1. A `compare_time` intent and a "best hour" answer (#1, #2, #9).
2. Show-link focus targets inside the viewport (#3).
3. Take the flat-map circles out of the tab order and out of `role=img` (#4).
4. One language per answer, a larger Roman Urdu word list, and number explain (#5, #6, #14).
5. Shorter phone answers and clearer single-hour wording (#7, #8), within the 9,000 px budget.

## (e) r2 defects re-checked

| r2 # | Status | Evidence |
|---|---|---|
| 1 Canvas tab stop | Fixed | `tabIndex -1` after load |
| 2 Week chip | Fixed | 404, Sat 19 00:00 |
| 3 Station + time | Fixed | City forecast plus stale note |
| 4 Show scores, phone | Partly | Focus off-screen (#3) |
| 5 `#fresh` repeats | Fixed | 0 mutations in 60 s |
| 6 30×16 cells | Partly | Table equivalent added; cells still 16 px |
| 7 "Try" buttons | Fixed | 44 px chips |
| 8 Enter on phones | Fixed | Blur; `#a-main` y 263 |
| 9 360 range wrap | Fixed | 0 overflow |
| 10 Language marking | Mostly | Hero label, meta lines (#5, #14) |
| 11 Desktop method | Fixed | 0 stops |
| 12 Latest-hour ring | Fixed | Distinct from focus |
| 13 Live at load | Fixed | Added at 717 ms |
| 14 Safari Park | Fixed | Multan Road, 9 km |
| 15 Trust line | Fixed | y 545 |
| 16 Length | Holds | 8,931 px |
