# Round 3 fix list (merged from r3-A, r3-B and r3-C)

**Scores (mean of 1–8), r2 → r3:**

| Lens | r2 | r3 |
|---|---|---|
| A | 6.9 | 7.4 |
| B | 7.9 | 7.9 |
| C | 7.1 | 7.5 |

Read `/home/claude/loop/r3-A.md`, `r3-B.md` and `r3-C.md` in full. Their fixtures are in `/home/claude/loop/work-C/r3/fx/`.

**Rules (unchanged):**
- Edit the sources and rebuild after each group.
- Keep the live site-data.json.
- Every new key gets both en and ur_roman.
- Phone pages stay ≤ 9,000 px with 60 px headroom (UR 360 is 8,931 today, so trim to pay for anything you add).

## Group 1: data hygiene and honesty (C)
1. **Bad numbers at load.**
   - Parse NaN and ±Infinity as null (`JSON.parse(t.replace(/\bNaN\b|-?\bInfinity\b/g,"null"))`).
   - Add `isAqi(v)` = `isNum(v) && v >= 0`, and use it for now, history, week, forecast and stations.
   - Also fix the Python side, so NaN can never be written: in `/home/claude/airlume/scripts/build_site_data_2026_12_18.py`, use `json.dump(..., allow_nan=False)` after converting NaN to None. Tell me in your report; I will copy it to the laptop.
2. **Null intervals or Holm values in scores.** The verdict becomes "na" ("?", "interval not available"). Draw the dot only, with no whisker. `coverage()` counts only rows with a numeric hi. Wrap the `setupReveal` draws in `safe()`. Set `overflow:hidden` on `#fp-box` and `#cal-box`.
3. **Range band.** Build it per contiguous segment, using the same 1.5 h rule as the lines. Drop null-range hours from the band.
4. **Missing scores.** Use an `accuracy_intro_na` key, and hide the limits that cite scores.
5. **Test-day count.** Count a day only when it has 12 or more scored hours ("15 days, 3–17 Dec"). Use the same rule everywhere the count appears.
6. **No-portal-input note.** Append "(daily-mean test p = 0.002, outside the 23 adjusted tests)", computed from the data.
7. **Wording.**
   - Singular forms ("1 point").
   - The all-stale count uses `stations.length`.
   - Remove the hard-coded "500 (the portal's cap)" in English.
   - Roman Urdu main lines start with a capital letter.
   - Accept `""` in `fill()` without warning.

## Group 2: Ask (B and C)
8. **Past offsets.** Add `ago|pehle|pehlay|before|earlier`. With past plus lead, use `clock = nowH − lead` (the day becomes yesterday if negative). Map weekday names to past ("Sunday", "itwar").
9. **`compare_time` intent**, checked before trend and accuracy: `/(better|worse|behtar|bura|kharab).*(than|se|today|aaj|now|abhi|yesterday)/`. Accuracy fires only with `forecast|portal|model|accura`. Answer with a verdict, e.g. "Tomorrow 00–19 about 334 against 287 today so far: worse". Also cover "better than yesterday" and "worse tonight".
10. **"Best time" / "kab" / "sab se kam" with a window.** Answer with the lowest expected hour and its 80% range and band.
11. **Explain a number.** "AQI 150 kya hai" goes to explain (`\b\d{2,3}\b.*\b(kya|matlab|mean)\b`).
12. **Single-hour windows.** With only one covered hour, say "At 20:00, the only evening hour left: about 346 (range 311–390)".
13. **One language per answer.**
    - Roman Urdu question → Roman Urdu.
    - English question → English.
    - Otherwise → the page language.
    - Meta lines follow the same choice.
    - Extend the `isRomanUrdu` word list (kahan, milega, chahiye, kyun, se, …).
14. **Township and other non-stations** get the nearest-station logic.
15. **Phone answers.** Fold the repeated calibration line into "More" on phones.
16. **Character limit.** Show a counter from 180 characters.

## Group 3: a11y and focus (B)
17. **Show-link focus.**
    - "Show the scores" focuses the pressed `.sc-c` cell, or scrolls `#sc-detail` to the centre.
    - "Show the station" centres the row.
    - Focus must land inside the viewport at 1440 and 390.
18. **Flat map.** Remove `tabindex` and `role` from the circles and give the svg a summary label. deck.gl must still initialise when focus is in the map.
19. **Heat-map grid keys.**
    - PageUp/PageDown move a row screen.
    - Ctrl+Home and Ctrl+End jump to the start and end.
    - Header aria-label "Wed 23 Dec".
    - aria-hidden on the gap spacer.
    - The tooltip flips below near the top edge.
20. **Arrow keys on the strip and scorecard** update the tooltip and `#sc-detail` on focus (live region debounced 250 ms).
21. **Failure state.**
    - Hide `#links`.
    - Add "Official figures: aqi.punjab.gov.pk" and "Last tried hh:mm".
    - Fix the `{n}` warning.
22. **Hero.**
    - Translate `hero.label`.
    - Use one clock style in English ("3 am" everywhere, or "03:00" everywhere; pick one).
    - "Tonight (9 pm–2 am) about 358, then up to 391 at 3 am".
    - At 00:00 the hero shows the coming morning as "This morning".
23. **Names.** `#answer` gets aria-labelledby; the `.tw` scroller gets `role="region"`, `tabindex="0"` and a name.

## Group 4: motion and visual (A)
24. **Forecast entrance.** Trigger with `rootMargin:"0px 0px 160px 0px", threshold:0`. If the chart is already visible when the observer first fires, skip the entrance. The chart must never show finished, then blank, then redraw.
25. **Segmented pill.** The label colour transitions with the pill (180 ms, io), or use a clipped second label layer. No label may become invisible during the slide, in either theme.
26. **Ask card height.** Ease in both directions: from the held height to the natural height over 320 ms with the out easing, using `overflow:clip`. No jump in the 3D section below.
27. **Skyline haze.** Gradient stops at 0 → opacity 0, .45 → haze×1.1, 1 → haze×0.55. No hard seam in either theme.
28. **Advice card at 1440.** Remove the roughly 110 px of dead space. Rebalance, for example by placing the trust line or the figures differently, or by matching heights without stretching empty space.
29. **`--hover` token.** `light-dark(#16140f0f, #f2ede317)`; press is twice that. Use it on rows, the strip, every disclosure summary and `#notes-tg` (chevron goes ink on hover).
30. **Scale marker.** Start it synchronously with `fill:"backwards"`, so there is no end-position frame.
31. **3D.**
    - During camera moves, keep the selected label and move it by transform; fade the others.
    - "From above": radius `400+aqi*2` m, alpha 255, and the selection shown by a ring.
    - Ellipsis on long label names, measured after truncation.
32. **Transitions.** Change every leftover `.15s ease-in-out` to the tokens. The forecast tooltip lags 60 ms.
33. **Heat map.**
    - One fill per band. Show where a value sits within its band only in the tooltip ("lower third of Unhealthy").
    - Update the legend text.
    - Phone day labels "Wed" over "23".
    - When values are shown, ▲▼ badges are 6 px in the top-left corner and must not cover the values.
34. **Desktop strip.** The right-edge mask at every width, plus 36 px prev/next buttons for `pointer:fine`, and the hint "Scroll for all 24 hours".
35. **3D init robustness.** Run `init3d` anyway after 3 idle timeouts.
36. **3D start-up cost.**
    - Construct Deck with `layers:[]`, then `await` a yield (`scheduler.yield` or `setTimeout 0`), then `setProps({layers})`.
    - `growColumns` runs on the next idle.
    - On `(pointer:coarse)` with `hardwareConcurrency<=4 || deviceMemory<=4`, keep the flat view and show a "Show in 3D" button.

## Done means
- **Matrix and fixtures.** Run the full matrix: all r2c and r3 fixtures plus your own, in both languages, at 360, 390, 768 and 1440, light and dark, with touch and with reduced motion.
- **Checks:**
  - page length, overflow and console errors;
  - contrast;
  - numcheck;
  - the per-chip and routing Ask tests, extended to every question in r3-B and r3-C;
  - the r3 task tests;
  - focus-in-viewport for every Show link;
  - frame captures showing no rewind, no invisible pill label and no height snap;
  - long tasks at 4× throttle around taps and typing.
- **Shots** go in `v3/shots/` with the prefix `r3f-`.
- **Report briefly** what changed, the measurements, and anything not done, with the reason.
