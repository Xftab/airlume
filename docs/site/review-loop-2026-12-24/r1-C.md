# r1-C: data-visualisation, honesty and performance review

Screenshots are in `/home/claude/loop/shots-r1-C/` and scripts in `/home/claude/loop/work-C/`. The site is unedited.

**Read this first.** Today's site-data.json breaks the live page. Safari Park has `aqi: null`, and `band(null).color` throws at index.html:2102 inside `renderStationList`. That stops `renderText()` at its 5th step, so none of these run: the week text, the accuracy text, the method, the checks, every chart, the count-up and every event listener. The language switch does nothing. See `broken-1440-full-small.jpg`. To review the rest of the design I served a copy with a three-line null guard (`work-C/v3p/index.html`). Unless marked "as served", everything below is from that copy.

## (a) Scores

| # | Category | As served | With the null guard | Why |
|---|---|---|---|---|
| 1 | Visual design and hierarchy | 3 | 7 | Calm and editorial. As served, the hero number is a blank skeleton. |
| 2 | Motion and feedback | 3 | 6 | No listeners are attached as served. With the guard, the deck.gl first load freezes a frame for 0.87 to 1.0 s at 4× CPU throttle. |
| 3 | Data visualisation | 1 | 6 | Heat map and forest plot are good. Station bars are not on a common scale, the top 2 values are invisible, and the CAMS label is contradicted by the chart. |
| 4 | UX and task flow | 2 | 6 | "Tonight" and "tomorrow morning" are answered well. "Which area is worst" uses a reading 22 h old. |
| 5 | Accessibility | 3 | 6 | Labels at 1.04:1 contrast. |
| 6 | Mobile and responsive | 3 | 7 | The transposed heat map works. 360 px in Roman Urdu is 8,973 px, 27 px under the limit. |
| 7 | Content clarity and honesty | 3 | 5 | Formal title missing. "AQI 0" is invented. Coverage is understated. |
| 8 | Performance and polish | 2 | 6 | CLS near 0 and heap 7.8 MB. Freeze on deck init. A data failure leaves skeletons on screen. |
| | **Mean of 1 to 8** | **2.5** | **6.1** | |
| 9 | Overall against best-in-class | 2 | 6 | |

**Number trace.** I adapted `numcheck_v3.py` and `numcheck_run.py` (port 8803, plus the patched route).
- **Targeted checks: 0 failures.** I also recomputed these independently and all match:
  - week high 404 (Sat 19, 00:00) and week low 116 (Thu 17, 16:00);
  - band counts 9, 18, 87, 53 and 1 h, totalling 168;
  - all 24 typical-hour means (306 … 307), averaged over 7 values each;
  - today so far 287 against 261 for the same hours;
  - forecast low 235 at 15:00 (range 173–304) and high 391 at 03:00 (range 252–435);
  - +59 against yesterday;
  - tomorrow morning mean 363 and tonight mean 358 in the Ask answers;
  - the scorecard and its p-values.
- **The checker's "unsourced" hits are all false positives.** They are 3- and 4-decimal p-values, axis ticks (450, 60%, 90%) and per-band counts. Its sets need `.3f` and `.4f` formatting and derived band counts and hour means added.
- **Real unsourced numbers:**
  - "AQI 0" for Safari Park;
  - the hard-coded "11" stations in copy.json.

## (b) Defects, ranked

1. **Blocker: a null station AQI crashes the page.**
   - Where: index.html:2102 and :2105 (`band(s.aqi).color` and `.text`). The flat fallback at :2339 crashes the same way, so the deck.gl-failure path is also dead with today's data.
   - Evidence: `pageerror: Cannot read properties of null (reading 'color')`. `#now-num` is "", `#fc-svg` has 0 paths and `#wk` has 0 rows. Shot: `broken-1440-full-small.jpg`.
   - Fix:
     - Add `const NOB = {color:"var(--soft)", text:"var(--muted)", label:""}` and use `(band(v)||NOB)` at every call site.
     - Wrap each `render*` step in `renderText` and `drawAll` in its own try/catch, so one section cannot blank the page.
     - Add a fixture test with a null station.
2. **Blocker: null shown as 0.** `aqiStr(null)` gives "0" (index.html:1157).
   - Evidence:
     - the list row reads "Safari Park 0";
     - its aria-label reads "AQI 0";
     - the Ask answer reads "Safari Park: … AQI 0 (), 11 stations mein number 0 par".
   - Fix: `aqiStr = v => v == null ? "–" : …`. Give the station row the text "no reading" and no bar. In the Ask answer, say "Safari Park sent no reading at 19:00", and make the rank count only reporting stations ("10 of 11 reporting").
3. **Blocker: the formal project title is absent.** It is not in index.html or copy.json (grep finds 0 hits).
   - Fix: add a `footer.title` key, "An Intelligent 3D Air Quality Monitoring and Prediction System with a Conversational AI Interface", above the team line in `#footer`, in both languages.
4. **Blocker: station bars are not on a common scale.**
   - Where: `.st-row .bar` (CSS lines 436–446).
   - Evidence: the track width varies from 122 to 237 px because the trailing `.pol` text ("PM2.5 · 18:00 PKT") shrinks it. DHA Phase 6 at 231 draws 56 px while Wagha Border at 231 draws 94 px. Egerton at 375 draws 155 px, the same as GT Road at 474 (`stations-1440-light.jpg`).
   - Fix: give the bar a fixed grid column (`grid-template-columns: minmax(0,1fr) 200px 7ch 20px`). Move the pollutant and time to a second line under the name.
5. **Major: the top-2 station values are invisible.**
   - Where: `.st-row .bar b` (line 446, with the `w > 78` branch at :2105).
   - Evidence: GT Road "474" and Shahdara "412" are white text on `var(--bg)` at **1.04:1**. The same happens at 390 px (`fail-deck-390.jpg`).
   - Fix: when the label sits inside the bar, set `background: transparent`. Or always put the value to the right of a bar scaled to at most 85% of the track.
6. **Major: a stale reading is presented as "now".**
   - Gulberg III's reading is from **22 Dec 21:00**, 22 h old. It still:
     - ranks 3rd in "Most polluted stations now";
     - gets a full-height 3D column and a label;
     - shows only "21:00 PKT" with no day.
   - Fix:
     - Leave readings older than 3 h out of "now" rankings, or mark them "(yesterday 21:00)".
     - Draw stale columns at 35% opacity with a dashed outline and add "old" to the label.
     - Always print the day when it differs.
7. **Major: the CAMS label is contradicted by today's data.**
   - Where: `fc.cams_long` and `fc.note_cams` (copy.json:232 and :235).
   - Evidence: today CAMS averages **343 against Airlume's 335**, and is higher in 10 of 24 hours. The tooltip at 07:00 shows CAMS 354 against Airlume 346 (`fc-tip-1440.jpg`). No number in site-data.json supports "well below".
   - Fix: drop the qualifier, or compute it from a stored CAMS bias field ("CAMS read X points below the stations over the test days").
8. **Major: the scorecard says "measurably better" at 24 h, where the rule says "suggestive".**
   - Evidence: at 24 h, against both repeat-last and the 3 Dec version, the Holm-adjusted p is 0.398 and 0.397. Yet the solid-teal ▲ cells read "measurably better" (`accuracy-1440-light.jpg`).
   - Fix: add a 4th state, "better before adjustment (suggestive)": an outline ▲ on a teal 12% tint, using `p_holm ≥ 0.05` from `dm_holdout`. Add the same state to the forest plot and the table verdicts.
9. **Major: the coverage wording understates the miss.**
   - Evidence: at 1, 3, 6 and 12 h the whole 95% interval lies below 80% (for example 53.7–78.1 at 12 h). The page and the Ask box still say "somewhat too narrow" and "a little narrow".
   - Fix: "At 1–12 h the range caught about 2 in 3 hours, not 8 in 10: read it as too narrow. At 24 h it held (82%)."
10. **Major: the deck.gl first load freezes a frame for 0.87 to 1.0 s** at 4× throttle (293 ms unthrottled) while the user scrolls into Ask.
    - Fix: either show the flat SVG first and run `init3d()` from `requestIdleCallback` after 2 s idle, or init on a "Turn in 3D" tap on touch devices. Add `fetchpriority="low"`.
11. **Major: a site-data.json failure leaves shimmer skeletons on screen for good.**
    - Evidence: only `#hero-label` changes, and the map still says "loads as you reach it" (`fail-data-390-top.jpg`).
    - Fix: add a `main.failed` class that hides `.sk`, and put one panel with a Retry button (`location.reload()`) after the h1. Failures of copy.json (English fallbacks) and deck.gl (flat view plus a note) are handled well.
12. **Minor: flat fallback labels overlap.** "GT Road 474" sits over Gulberg III, and "Multan Road 23…" is cut off (`fail-deck-390.jpg`). Fix: run the same `placeLabel` collision pass, and cap the circle radius at `6 + sqrt(aqi)*0.6`.
13. **Minor: future hours on the heat map are labelled "Outside the last 7 days".** This covers today's 20:00–23:00. Fix: add a second key, "Not yet", with a lighter hatch.
14. **Minor: the week high and low markers cover the cell values** (404 and 116) at 390 px. Fix: put the triangle at the cell's corner with `top: -3px; right: -3px`, sized 6 px.
15. **Minor: the forecast y-axis starts at 150**, so the band rail begins mid-USG. That is acceptable for a line chart, but add a fixed floor of `min(100, data_min−50)` and print a "150" break mark.
16. **Minor: hard-coded counts and day ranges.**
    - "11" is fixed in `stations_title` and `st.show_all`. Fix: use `{n}` from `stations.length` and `{k}` reporting.
    - "3 to 17 Dec" against `holdout_days` 16 (the series runs to 18 Dec 01:00 PKT). Fix: show "16 days; 15 with portal forecasts".
17. **Minor: code and network.**
    - 14 copy keys are unused (`accuracy_vs_*` ×6, `hero_sub`, `hero_title_template`, `footer_team`, `stations_intro`, `week_intro`, `nav.stations`, `lang_label.*`).
    - `innerHTML` is used only for static SVG constants (:1386, :2623). That is safe.
    - The page requests only localhost, jsdelivr and Google Fonts (the accounts.google.com traffic came from Chrome itself).
    - The Google Fonts CSS is render-blocking. Fix: `media="print" onload="this.media='all'"`.
    - copy.json is fetched after site-data.json in series. Fix: `Promise.all`, and drop `no-store` for copy.json.

**Performance as measured (with the null guard).**

| Measure | Result |
|---|---|
| First contentful paint | 64–96 ms (skeleton) |
| CLS at 360, 390, 768 and 1440 | 0, 0, 0.0015 and 0.0008 |
| Long tasks at load | one of 51–56 ms (render) |
| Long tasks on deck.gl load | 68–72 ms and 171–293 ms |
| JS heap after 30 s | 7.8 MB |
| Idle script time | 44–51 ms per 5 s |
| Steady-state scroll at 4× throttle | 52–55 fps; paint 230–310 ms, style 70–90 ms and layout 10 ms per 3.6 s |
| Sticky header | backdrop blur on `.top.scrolled` adds to paint cost |

| Resource | Raw | Gzipped |
|---|---|---|
| index.html | 200 KB | 54 KB |
| copy.json | 48 KB | 13 KB |
| site-data.json | 33 KB | 7 KB |
| deck.gl | 2.08 MB | 576 KB |

deck.gl loads lazily: it is not requested at load and is requested on approach.

**Charts at a glance.**
- **Heat map:** strong. The colour order is right, empty cells are hatched, it transposes on phones, and there is a peak column and a typical row. The three shade steps (ΔL 0.045) are barely visible.
- **Forecast:** clear line hierarchy, with the range label on the band and a now rule. Fix the CAMS wording.
- **Scale bar:** honest, though it could show the 80% range faintly.
- **Forest plot:** excellent.
- **Calibration chart:** clear, though the development dots have no intervals.
- **3D view:** columns are readable with 4 labels. Safari Park is missing with no note, and there is no staleness cue.

## (c) Top 5 changes

1. Null-safe rendering (`band()`, `aqiStr()`, and a try/catch per section), plus a fixture test with a null station and a stale station.
2. Add the formal project title to the footer in both languages.
3. Rebuild the station bars on a fixed track with readable values. Treat stale and missing stations honestly in the list, the 3D view and the Ask answers.
4. Make the accuracy verdicts match the rules: a Holm-aware "suggestive" state, and stronger coverage wording.
5. Defer the deck.gl init to idle time or a tap. Add a whole-page data-failure panel with Retry.
