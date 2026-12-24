# Round 2 fix list: merged from r2-A, r2-B and r2-C, with the main session's decisions

**Scores (mean of categories 1–8).** r1 patched to r2:
- A: 6.4 → 6.9
- B: 6.3 → 7.9
- C: 6.1 → 7.1

Target: 9 or more from every lens.

Read the three reports in full first: `/home/claude/loop/r2-A.md`, `r2-B.md`, `r2-C.md`. Line numbers there refer to the current `v3/index.html`.

The ground rules are the same as in round 1 (`/home/claude/loop/r1-FIXES.md`):
- Edit the sources and build with build_v3.py.
- Keep the live site-data.json.
- Every new copy key needs both en and ur_roman.
- Save and rebuild after each group.
- **Phone length budget:** ≤ 9,000 px at 360 and 390 in both languages, with at least 60 px of headroom. Roman Urdu at 360 is now 8,889 px and several items below add height, so plan the trims. Suggested trims: collapse long Ask health answers on phones to the verdict plus 2 lines and a "More advice" disclosure; also tighten paddings.

## Group 1: robustness and empty states
1. **`fill()` never prints braces.** Any `{x}` it cannot fill is blanked and logged.
2. **Missing `scores` block.** Show an `#accuracy.na` state: hide the charts and notes, and show the message "Accuracy figures are not in this update" in both languages. The forecast note skips the coverage sentence.
3. **Empty forecast:**
   - put a clipPath on every forecast series;
   - remove the orphan band label;
   - show "No Airlume forecast this hour" in the chart, the hero finding and the strip;
   - null-guard `fcAria`.
4. **Null `now` or `yesterday`.** Never print "same as yesterday": leave the comparison out, or say "No reading for the same hour yesterday".
5. **Empty week.** Guard `weekModel` and show an empty state.
6. **AQI above 500.** Work only from the capped value: "500 or more", "at least N higher".
7. **All stations stale.** Collapse to "All last reported <time day>".
8. **All stations null.** Overlay "No station readings this hour" on the 3D view and the flat view.
9. **Code cleanup:**
   - remove the dead `void ...` lines (r80 is a crash path);
   - remove the code fallback "reads well below ground stations";
   - remove the unused keys `acc.note_noportal`, `ans.health_public` and `wk.outside`;
   - scope the document-wide MutationObserver.

## Group 2: Ask routing and accessibility
10. **Week superlatives route before trend.** `/(highest|peak|lowest|max|min|worst|best).*(week|hafte|7 din)|(week|hafte).*(highest|peak|lowest)/` maps to the `week` intent. Trend is only for future words. The chip "Highest this week?" must answer with 404, Sat 19 at 00:00.
11. **Station plus a time or window goes to the city forecast.** The answer adds the station's last reading, with its age.
12. **Past intent** ("yesterday", "last night", "was", "tha", "thi", "pichli raat", "kal raat tha"): answer from history or the week cells, e.g. "10:00 yesterday was 272 (Unhealthy)". Say so when the hour is not stored.
    - Note that "kal" means both yesterday and tomorrow. Decide using tense words ("tha/thi/the" mean past; "hogi/hoga/gi" mean future). If it is still unclear, assume future and say "I read 'kal' as tomorrow".
13. **A no-reading station (Safari Park)** gets a next step: the nearest current station and the city figure.
14. **Add a test per example chip** (both languages) to your test scripts, and check that each gives the intended intent.
15. **3D canvas:** use `controller:{...,keyboard:false}` and set tabIndex -1 in onLoad, so it is out of the tab order. The station list is the accessible equivalent.
16. **"Show the scores" on phones:** set `state.scTapped=true` before `selectScore`, so focus lands on a visible target.
17. **`#fresh`:** only write when the text changes. Add aria-live to the regions after the first render.
18. **`.a-read` "Try" buttons:** styled like the chips, 44 px on coarse pointers.
19. **Enter on a coarse pointer:** blur the input and scroll the answer into view, with scroll-margin-top equal to the header height.
20. **Language marking:**
    - `#a-q` gets lang "en" for English;
    - English fragments inside ur-Latn blocks get lang="en";
    - translate the aria-labels "Forecast hour by hour", "City AQI" and "Flat map";
    - translate the Retry text;
    - add the missing ur keys `acc.suggest`, `acc.suggest_w` and `advisory_ur.source`.
21. **Desktop method steps:** plain h3 headings, not inert buttons with aria-expanded.
22. **Heat map:** the latest-hour marker is a 2 px inset ink ring, visibly different from the focus ring.
23. **Scorecard:** a single tab stop with roving tabindex and arrow keys, as on the strip.

## Group 3: honesty and data visualisation
24. **Scorecard rule line** (`acc.sc_sub`): "▲ when the whole 95% interval is below zero and it survives the adjustment for {k} tests; △ when only the interval does."
25. **80% range edges:** 1 px upper and lower strokes at ≥ 3:1 against the panel. Fill alpha about 0.10. Dark `--range` is `#f2ede314`.
26. **Calibration headline is generated:** "At 1–12 h about 7 in 10, not 8; at 24 h about 8 in 10." Take the values from the data.
27. **"Today so far" compares with the previous six days,** computed without today. Fix the wording.
28. **Tonight line:**
    - when the 24 h peak falls between 21:00 and 06:00, append "peak 391 at 03:00";
    - in English write "9 pm–2 am" and "6–9 am"; Roman Urdu may keep the 24 h times with the words.
29. **Heat map shading:** 2 steps per band, with lightness strictly decreasing across all 14 shades, so no two bands share a lightness. Update the legend text to match. Week high/low badges are 10 px.
30. **Heat-map values are 13 px.** On coarse pointers, rows are at least 24 px tall (WCAG 2.5.8), or add a `<details>` "All 7 days as a table". Choose by the length budget, and say which you chose.
31. **Hazardous in dark mode:**
    - outline `inset 0 0 0 1.5px #f2ede399` on cells and bars;
    - in 3D, ColumnLayer `stroked:true` with `getLineColor [242,237,227,150]`.
32. **Forest plot domain:** the data range padded by 5, rounded to 5.
33. **Flat fallback at 390:** place labels in AQI-descending order, always show the worst station, and add leader lines.
34. **Phone forecast tooltip:** reserve space below the axis while the tooltip shows, so it never covers the note. Keep the end label inside the plot.
35. **Hour strip on phones:** a right-edge mask fade and a "Swipe for all 24 hours" hint.
36. **"From above" camera:** pitch 0.

## Group 4: motion (r2-A §d is the spec)
37. **deck.gl loading.** Fetch it only when an IntersectionObserver on `#stations` fires with rootMargin 1000px, using fetchpriority low. Initialise it only after the hero count has ended plus 300 ms, and only when `deadline.timeRemaining() > 40` and there has been no pointer, key or input event for 1 s. No long task may land on user input.
38. **Count-up:** drive the number from the marker animation's progress, so the two stay in sync with no stall.
39. **Language switch:**
    - dip `main` to opacity .35, never 0 (100 ms on the in curve, then 180 ms on the out curve);
    - skip chart redraws whose labels did not change;
    - the EN/UR pressed state is one pill that slides with translateX over 180 ms (io curve).
40. **Forecast entrance:** the band first (0 ms, 320 ms long), observed line at 0 ms, forecast line at 200 ms (500 ms each), portal and CAMS at 450 ms (180 ms long). Everything is done by 700 ms.
41. **3D labels:** fade out over 100 ms when a camera move starts; re-place them on transition end and fade in over 180 ms. Cache label sizes, with no layout reads per frame.
42. **Ask card:**
    - hide `.a-q` while busy;
    - hold min-height and release it over 320 ms;
    - shorten the artificial wait to 180 ms;
    - the dots never overlap the label.
43. **Scorecard:** press scale works (`.sc-c:not(.none):hover:active{transform:scale(.97)}`). Hover is a 1 px line-strong ring with a lift; selected is a 2 px panel ring plus a 4 px ink ring.
44. **Nav indicator:** lock the scroll-spy during a click-scroll.
45. **Small motion fixes:** the header backdrop blur is 10 px; fix the `--ease-in` alias to `cubic-bezier(.4,0,1,1)`.

## Group 5: visual design
46. **Hero at 1440:** remove the roughly 150 px empty gap under the left column. Rebalance by moving the figures row up into the left column, or by matching heights. Make the tonight/morning line at least as prominent as the low/high sentence (they are the same kind of information); consider merging them into one clear block.
47. **Hero trust line,** compact, on all widths if the budget allows, otherwise desktop only: "1 h ahead: 10 points less error than the Punjab portal on 15 test days · How we test". Compute it from the data and link it to `#accuracy`.
48. **Hero figure ranges** wrap at 360 with no overflow (`.fig .s .nw{white-space:normal}`).

## Done means
- Run the full matrix you used in round 1: widths, both themes, both languages, touch, and reduced motion. Include the r2-C fixtures in `/home/claude/loop/work-C/r2/fx/` (copy them; do not edit them), plus your own.
- Check length, overflow, console errors, contrast including the new strokes and outlines, numcheck, the interactions, the per-chip Ask tests, and the r2 task tests.
- Measure long tasks during typing at 4× CPU throttle: none over 50 ms within 1 s of input.
- Shots go in `v3/shots/` with the prefix `r2f-`.
- Report briefly: what changed, the measured numbers, and anything you did not do, with the reason.
