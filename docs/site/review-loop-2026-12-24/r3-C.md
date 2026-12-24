# r3-C: data visualisation, honesty and performance (round 3)

Scripts are in `/home/claude/loop/work-C/r3/`. My 11 new fixtures are in `fx/c3_*`; the r2c fixtures are in `fx/`. Shots are in `/home/claude/loop/shots-r3-C/`. I did not edit the site. Line numbers refer to `v3/index.html` (dated 23 Dec, 22:00).

## (a) Scores (given before I read r2-C)

| # | Category | Score | Why |
|---|---|---|---|
| 1 | Visual design | 7.5 | Calm and editorial, with a clear hierarchy. On desktop the hour strip hides 10 of its 25 hours. The advice card has about 110 px of dead space at 1440. |
| 2 | Motion | 7.5 | Under reduced motion nothing runs and nothing is hidden (0 animations, 0 `.reveal-pre`). deck.gl start-up is still one 380–490 ms block at 4× CPU. |
| 3 | Data visualisation | 7.5 | Charts answer their questions at a glance; the heat-map shading and the scorecard Holm states are correct. Missing data is drawn dishonestly: the range bridges gaps, null CIs draw stray marks. |
| 4 | UX and task flow | 7.5 | All five resident tasks are answered on the first screen. Past-tense questions now work, except "N hours ago". |
| 5 | Accessibility | 7.5 | Range edges are now 3.61:1 (light) and 3.53:1 (dark), and focus is roving. Mixed-language answers appear in the Roman Urdu view. |
| 6 | Mobile | 8 | No overflow at any width. Roman Urdu is 8,931 px at 360 and 8,925 px at 390, which leaves only 69 and 75 px of headroom. |
| 7 | Honesty | 7.5 | Every live number traces. But "2 hours ago" is answered with a forecast, "16 test days" counts a one-hour day, and a null CI is printed as "0.0 to 0.0". |
| 8 | Performance and polish | 7 | FCP is under 200 ms, CLS is about 0, and scrolling runs at 58–60 fps at 4×. A single NaN in the data blanks the whole site, and the no-scores lede has holes in it. |
| | **Mean of 1 to 8** | **7.5** | |
| 9 | Overall | 7.5 | |

### Number trace

All numbers below were recomputed from `site-data.json`, and all match.
- **Tonight line.** 21:00–02:00 averages 358. The night peak is 391 at 03:00. Tomorrow morning averages 362.5, shown as 363.
- **Forecast extremes.** The low is 235 at 15:00 and the high is 391 at 03:00. Now is 59 above yesterday.
- **Stations.** The worst is GT Road at 474; the lowest is Multan Road at 230. 9 of 11 are current.
- **Today so far.** Today averages 287 over 20 hours. The same hours on the previous 6 days average 257, with today left out.
- **Band hours.** Moderate 9, USG 18, Unhealthy 87, Very unhealthy 53, Hazardous 1.
- **Trust line.** "10 points … 15 test days" matches vs_portal at 1 h: −10.0, 15 days, p_holm 0.0.
- **Calibration headline.** At 1–12 h the mean coverage is 70.5%, which reads as "about 7 in 10". At 24 h it is 82.2%, "about 8 in 10". Every CI upper bound at 1–12 h is below 80.
- **Holm states.** There are 13 cells, all correct. Every ▲ has p_holm < 0.05. The two △ cells are repeat-last at 24 h (0.398) and the 3 Dec version at 24 h (0.397).
- **Past-intent answers.**

  | Question | Answer |
  |---|---|
  | 10:00 yesterday | 272 |
  | Last night | 296 (range 288–306) |
  | 03:00 today | 310 |
  | Yesterday morning | 216 |
  | Yesterday evening | 244 |
  | "kal raat … thi" | 296 |

  The dates and figures in the coverage text, scorecard detail and accuracy table also match.

### Performance

Measured on localhost with fonts aborted.

| Measure | Result |
|---|---|
| First contentful paint | 60–100 ms at 1×; 192 ms at 4×. LCP ≤ 188 ms. |
| CLS | 0.0002 at 1440, 0.0004 at 768, 0 at 390 and 360 |
| Long tasks, 1× | One task of 56–105 ms (the first render) |
| Typing at 4× | The first render is a 293 ms task, so a key pressed 400 ms after load takes 360 ms. deck.gl's script evaluation (215 ms) and its start-up (359 ms) both landed more than 1 s after the last key. |
| Taps at 4×, around deck.gl start | Taps 1.05 s apart reached an interaction of **312 ms** (it landed on the 207 ms evaluation) and another of 208 ms. The start-up task was 380–492 ms. At 1.3 s spacing the worst was 216 ms. |
| Heap after 30 s | 8.8–8.9 MB; about 4,030 nodes; 200–205 listeners |
| Scrolling at 4× | 58.0 / 59.4 fps cold and 59.7 warm. p95 frame 16.8 ms, worst 67 ms. |
| Sizes, raw / gzip | HTML 280 KB / 77 KB. copy 15 KB gz. data 6.7 KB gz. deck.gl 2.08 MB / 576 KB, fetched only near `#stations`. |
| Render-blocking resources | None |
| Requests | `site-data.json`, `copy.json`, fonts.googleapis, and jsdelivr deck.gl (requested twice: once by the prefetch, once by the script tag; check it is a cache hit on a real CDN) |
| innerHTML | Only the static `MASK_SVG`; `key("")` is always called with an empty string |
| Unused or untranslated keys | None |

## (b) Defects, ranked

1. **Major (honesty): "N hours ago" is answered with a forecast.**
   - "What was it 2 hours ago?" and "2 ghante pehle AQI kya tha?" both give "2 h ahead (21:00 today) … 349".
   - Cause: `pastW` at :2206 lacks `ago|pehle|before`, and :2213 needs a window or a clock time.
   - Fix:
     - add `ago|pehle|pehlay|before|earlier` to `pastW`;
     - when `past` and `lead` are both set, set `clock = nowH − lead` (day: yesterday if negative) and route to `past`.
2. **Major: scores with null CIs or null Holm values produce invented numbers and stray marks** (fixture `c3_nullci`, shot `fx-c3_nullci-accuracy-1440.jpg`).
   - The detail reads "95% interval 0.0 to 0.0 … About the same" (`f1(null)` at :1357). `verdict()` (:1379) takes null as "same".
   - `coverage()` treats `null < 80` as true (:2010), so it says "1–24 h … too narrow", which includes 24 h at 82%.
   - `drawCal` throws on `toFixed` (:3650). The call from `setupReveal` (:3796) has no `safe()` wrapper, so the error reaches the page.
   - The forest dots escape into the scorecard, and a calibration line runs out of the card to x = 0.
   - Fix:
     - when `!isNum(lo) || !isNum(hi)`, set the verdict to `"na"`, show the symbol "?" and the text "interval not available", and draw the dot only, with no whisker;
     - in `coverage`, count only rows where `isNum(r.hi)`;
     - wrap the `setupReveal` draws in `safe()`;
     - set `overflow:hidden` on `#fp-box` and `#cal-box`.
3. **Major: one literal `NaN` in `site-data.json` blanks the whole site** (fixture `c3_negnan`, which shows the failure panel). Python's `json.dump` writes `NaN` by default.
   - Fix at :3945: `r.text().then(t => JSON.parse(t.replace(/\bNaN\b|-?\bInfinity\b/g, "null")))`.
4. **Major: negative AQI is accepted as a reading** (fixture `c3_negstr`).
   - The page shows "City AQI -5 · Good", "Forecast low -20", and "Lowest: GT Road (-1)". The y-axis runs to −100. The flat map logs 6 SVG NaN console errors.
   - Fix: make the validity test `isNum(v) && v >= 0` (`isAqi`) and use it for now, history, week, forecast and stations. Optionally flag an AQI of 0 during the smog season as "check".
5. **Major (dataviz): the 80% range bridges forecast gaps and pinches to zero width where `lo` or `hi` is null** (fixture `c3_fcgap`, :1898–1901, :1783).
   - Fix:
     - build the band per contiguous segment, using the same 1.5 h rule as `linePath`;
     - drop `noRange` points from the band and mark those hours with a hatched slot.
6. **Major (performance): deck.gl start-up is one 380–490 ms task at 4×, and its evaluation is 200–360 ms.**
   - The 1 s quiet gate stops collisions with typing but not with taps (312 ms interaction).
   - Fix:
     - construct `Deck` with `layers: []`, then `setProps({ layers })` after `await scheduler.yield()` (fall back to `setTimeout(0)`);
     - start `growColumns` on the next idle;
     - on `(pointer: coarse)` with `hardwareConcurrency <= 4 || deviceMemory <= 4`, keep the flat view and offer a "Show in 3D" button.
7. **Major: missing scores leave holes in the accuracy lede.** It reads "over  test days,  to  ( of them …) … running  tests." (`noscores`, :1125 via :1491). The limit "At 24 h a daily profile did about as well" also stays, with nothing behind it.
   - Fix: when `!hasScores()`, swap in an `accuracy_intro_na` key and hide limits that cite scores.
8. **Minor, close to major: on desktop the hour strip shows 15 of 25 cards and hides the 15:00 low.** There is no fade, hint or button (`fitStrip` :2107; the mask applies only at ≤ 600 px).
   - Fix: at every width, add the right-edge mask plus 36 px prev/next buttons, and the hint "Scroll for all 24 hours" when `pointer: fine`.
9. **Minor (honesty): "16 test days, 3 Dec to 18 Dec" counts a one-hour day.** The 1 h sample is n = 361 = 15 × 24 + 1.
   - Fix: count a day only when it has 12 or more scored hours, and say "15 days, 3–17 Dec".
10. **Minor: in the Roman Urdu view, questions with no Urdu words are answered in English** under a Roman Urdu "read as" line (for example "asdfgh" and "Safari Park air"; :2258).
    - Fix: answer in Roman Urdu when the question is Roman Urdu, in English when it is English, and otherwise in the page language (`state.lang`).
11. **Minor: 3D labels drop a station with a long name** (Shahdara 412 is unlabelled in `fx-c3_huge_long-ask-390.jpg`; :2919).
    - Fix: label text `max-width: 150px; text-overflow: ellipsis`, and measure after truncating.
12. **Minor: the tonight and next-morning wording.**
    - "Tonight (9 pm–2 am) about 358, night peak 391 at 3 am" names a peak outside the stated span. Write "…, then up to 391 at 3 am".
    - At 00:00 (`c3_newyear`), the hero drops the coming morning. Pick the next upcoming window and call it "This morning".
13. **Minor: wording.**
    - "1 points lower" (`c3_edge50`); add singular keys.
    - All-stale says "None of the 10 stations" when there are 11 (:2704). Use `d.stations.length`.
    - "was it worse yesterday?" gives the value but not the comparison. Add "(59 lower than now)".
    - "What was the AQI on Sunday?" falls back to the current reading. Map weekday names to `past`.
14. **Minor: false console warnings.**
    - "no value for {old}" appears on every compare answer, because `fill` treats `""` as missing (:1384). Accept `""`.
    - The no-scores state logs 5 more warnings.
15. **Minor: on phones the week high and low badges cover the values** (▲ on 404, ▼ on 116; `360-dark-week.jpg`).
    - Fix: with `.vals` on, set the badge to 6 px in the top-left corner and pad the value 3 px.
16. **Minor: the no-portal-input note claims "also beat the portal" on an unadjusted p_daily of 0.0018** (:3666). Append "(daily-mean test p = 0.002, outside the 23 adjusted tests)".
17. **Minor: small language and code issues.**
    - Hard-coded English "500 (the portal's cap)" in the explain answer (:2494).
    - Roman Urdu main lines start in lower case ("aaj 21:00:").
    - The unused `html` parameter in `key()` (:3399).
    - The 3D ground stroke `--line-strong` is 1.5:1.

## (c) Top 5 changes

1. Data hygiene at load:
   - turn NaN and Infinity into null;
   - add `isAqi` (≥ 0) everywhere;
   - handle null CIs and null Holm values as "not available" (defects 2, 3, 4).
2. Past offsets ("ago", "pehle") and the answer language falling back to the page language (defects 1, 10).
3. Draw the range per segment, and drop null-range hours from the band (defect 5).
4. Split deck.gl start-up, and make 3D opt-in on low-end touch devices (defect 6).
5. Fix the no-scores lede and limits, and the desktop hour-strip affordance (defects 7, 8).

## (e) r2 defects re-checked

| # | r2-C defect | Status | Evidence |
|---|---|---|---|
| 1 | No scores leaked braces | Partly | `#accuracy.na` and its message work, but the lede has blank holes and the console shows 5 warnings |
| 2 | "Highest this week?" chip | Fixed | Answers 404 on Sat 19 at 00:00 |
| 3 | Past questions given forecasts | Mostly | "10:00 yesterday" gives 272 and last night gives 296. "2 hours ago" is still a forecast (defect 1). |
| 4 | Empty forecast | Fixed | "No Airlume forecast this hour" in the chart, `#finding`, the note and the strip; 0 errors |
| 5 | "Same as yesterday" when a value is null | Fixed | `nownull` shows "– · no reading" |
| 6 | Empty week | Fixed | Shows the empty-state sentence |
| 7 | deck.gl blocking input | Mostly | It loads on approach and waits for quiet input, and typing is clear. A 380–490 ms start-up can still meet a tap (312 ms interaction). |
| 8 | Missing Roman Urdu keys | Fixed | Verdicts and the advisory source are in Roman Urdu |
| 9 | Holm missing from the scorecard rule | Fixed | "▲ when … survives the adjustment for 23 tests; △ when only the interval does" |
| 10 | Range fill at 1.18:1 | Fixed | Edges are 3.61:1 (light) and 3.53:1 (dark) on the future tint |
| 11 | Flat view at 390 dropped the worst label | Fixed | GT Road 474 is labelled first (`flat-390.jpg`) |
| 12 | Above-500 wording | Fixed | "at least 238 higher" and "500 or more" |
| 13 | Calibration headline | Fixed | Generated from the data |
| 14 | "Today so far" included today | Fixed | 287 against 257 over 6 days |
| 15 | Night peak missing | Fixed | The peak now shows; its wording sits outside the stated span (defect 12) |
| 16 | All-stale and all-null states | Fixed | One line and an overlay; the count reads 10 instead of 11 (defect 13) |
| 17 | Code | Fixed | The `void` lines, the CAMS fallback and the unused keys are gone. The observer is now scoped to `.seg`. |
| 18 | Phone strip fade | Fixed | Mask and "Swipe for all 24 hours" at 390; the desktop strip is still unaddressed (defect 8) |
