# Round 1 fix list: merged from r1-A, r1-B and r1-C, with the main session's decisions

Scores on the patched page: A 6.4, B 6.3, C 6.1. As served with today's data, every reviewer scored it about 2 to 3, because the page crashes. Target: every lens at 9 or above, with no blockers.

Read all three reports in full first: `/home/claude/loop/r1-A.md`, `r1-B.md` and `r1-C.md`. Line numbers there refer to the current `v3/index.html`.

## Ground rules
- Edit the sources in `/home/claude/tools/v3src/` and build with `/home/claude/tools/build_v3.py`. Never hand-edit `v3/index.html`.
- `v3/site-data.json` is now TODAY's live data: AQI 321, Very unhealthy, and Safari Park has `aqi: null`. Do not replace it.
- `copy.json`: add new keys with both en and ur_roman text. Existing values may now be changed where a fix below says so.
- Keep every honesty rule and hosting rule. Phone length must stay ≤ 9,000 px at 360 and 390 in both languages. Budget it.
- Save and rebuild after each group, so partial work is kept.

## Group 1: robustness (blockers)
1. **Null-safe rendering everywhere.**
   - `band(null)` or a non-finite value returns a NO_DATA band: label "No reading" / "Koi reading nahi", a soft fill and ink text.
   - `aqiStr(null)` returns "–".
   - Station rows show "No reading" on a dashed track. They are left out of 3D columns and rankings, with a note such as "10 of 11 stations reporting" (computed).
   - Apply this in the list, 3D, the flat fallback, Ask answers, the station table export and aria-labels.
2. **Bind all listeners before rendering, and wrap each `render*`/`draw*` in try/catch** (console.error), so one failure cannot blank the page.
3. **Ask form:** it must never fall back to a native GET (`?q=` leaks health questions into the URL and logs). Use `onsubmit="return false"` inline plus the JS handler.
4. **site-data.json load failure:** add a `main.failed` state that hides skeletons and shows one clear panel with a Retry button, in both languages.
5. **Stale readings.** A station whose reading is more than 3 h older or newer than the city hour is "not current":
   - it is left out of the "now" rankings;
   - it shows the day and time, e.g. "yesterday 21:00";
   - its 3D column is drawn at 35% opacity;
   - Ask answers say so.

   The Gulberg row overlap goes away: the late time moves to a small amber dot plus the detail row.
6. **Fixed project title** in the footer, both languages: "An Intelligent 3D Air Quality Monitoring and Prediction System with a Conversational AI Interface". Never use "digital twin".
7. **Station count from the data.** "11" is hard-coded in copy keys; take the count from `stations.length`. Likewise take hold-out day ranges from the data where a field exists.

## Group 2: honesty and data-visualisation
8. **Scorecard, forest plot and table get a 4th state: "suggestive".** Use it where the 95% interval excludes zero but Holm `p_holm ≥ 0.05`. Show an outline ▲ and the words "suggestive, not settled". Only `p_holm < 0.05` with the interval below zero is "measurably better". Update the legend and the Ask accuracy answer.
9. **CAMS wording.** Remove "reads well below ground stations" everywhere (copy keys `fc.cams_long`, `fc.note_cams`, `hero_sub`), because today's data contradicts it. Use "CAMS (global model)" with no claim.
10. **Coverage wording is computed:**
    - If the whole 95% interval of hold-out coverage lies below 80% at a lead, the copy says the range is too narrow at that lead, e.g. "At 1–12 h the range held about 2 in 3 hours, not 8 in 10: read it as too narrow. At 24 h it held (82%)."
    - Use the actual numbers from site-data.
    - Apply this in the chart label, the calibration text and the Ask answer.
11. **Station bars on one common scale:**
    - a fixed bar column, e.g. grid `minmax(0,1fr) 200px 7ch 20px`;
    - values readable (no background patch on in-bar labels, or labels always outside with the bar capped at 80%);
    - the pollutant and time on a second line.
12. **Heat map:**
    - make the within-band steps visibly distinct (adjacent steps ΔE ≥ 5) while keeping order and text contrast ≥ 4.5:1;
    - week high and low markers as 8 px corner badges that never cover the value;
    - future hours get their own "Not yet" key, not "Outside the last 7 days";
    - the tooltip sits above the cell (flipping if clipped) and follows smoothly;
    - one hover ring element is moved by transform;
    - phone cells as large as the budget allows.
13. **Forecast chart:**
    - the draw-in must actually play: redraw only when `contentRect.width` changes, and trigger it from an IntersectionObserver at 30%;
    - the phone tooltip docks below the x-axis, not over the toggles;
    - add a small axis-break mark when the y-axis does not start at 0.
14. **Flat fallback:** apply label collision and cap the radius.

## Group 3: UX (Ask and hero)
15. **Ask answers lead with a one-line verdict taken from the Punjab advisory text for that band** (quote the advisory line; never invent advice). Statistics go on the second line. Add these intents:
    - **explain** ("what does 321 mean", "matlab"): the band, the range and the advisory.
    - **compare** (two places): answer both when both are stations; say which named place is not a station.
    - **future trend** ("better this week", "kal behtar hogi"): Airlume forecasts 24 h only; give the next-24-h path from the data.
    - **elderly words** (grandmother, grandfather, elderly, buzurg, ammi, abbu, nani, dadi) map to health.
    - **school window:** "school" uses 07:00–14:00.
16. **When the reader falls back or guesses:**
    - show "I read this as: … Try: …" with 3 chips;
    - on an empty submit, set aria-invalid and show the hint (no silent re-answer);
    - typos with a recognisable station or time should still match (fuzzy match on station names and time words).
17. **Ask a11y:**
    - use aria-disabled, not disabled, so focus is kept;
    - "Show …" links move focus to the target (tabindex -1);
    - only `#a-main` is aria-live;
    - `#fc-live` updates only on keyboard events;
    - keep live regions quiet during a language switch;
    - put lang="ur-Latn" on Roman Urdu answer text and chips.
18. **Hero:**
    - under the scale bar, a computed line such as "Tonight (21–02) about 358 · Tomorrow morning (06–09) about 363", visible on phones too;
    - a "Worst now: GT Road 474" figure (current stations only);
    - fix the empty area at 1440 (lower `#adv-body` min-height or rebalance the columns);
    - on phones, hero figure ranges sit on their own line (no overlap at 360–390).

## Group 4: motion, hover and press (the owner's explicit request)
19. **Adopt lens A's motion system and spec table in full** (r1-A §d):
    - Duration tokens: d1 100, d2 180, d3 320, d4 700 ms.
    - Easings: out `.2,.7,.2,1`; io `.65,0,.35,1`; in `.4,0,1,1` (fix the mislabelled `--ease-in`).
    - Stagger 40 ms.
    - `:active` press states on every control.
    - Hover on every summary, toggle and link.
    - Tooltips fade.
    - Chevrons are consistent and disclosure content animates open.
    - The number count-up runs from yesterday's value to now, never negative.
    - The scale marker, chart draw-in, forest and calibration tweens, the deck canvas fade-in and the column grow-in all follow the spec.
    - FlyTo at d4 (700 ms) with io easing.
    - The language switch fades.
    - A single sliding nav indicator.
    - Compositor-only properties; delete `.mk.anim{transition:left}`.
    - Everything off under reduced motion, with nothing hidden.

## Group 5: performance and a11y polish
20. **deck.gl:** initialise in `requestIdleCallback` after load (3 s timeout), never in the middle of a scroll. Show the flat SVG first and cross-fade to 3D.
21. **Load order:** Google Fonts CSS must not block rendering (`media="print"` onload swap, with the preconnects kept). Fetch site-data and copy with `Promise.all`.
22. **Method steps on phones:** a real `<button aria-expanded aria-controls>` in each `h3`.
23. **Short or zoomed viewports:** `@media (max-height:500px){header.top{position:static}}`, and fix the header background at 400% zoom.
24. **Canvas:** `#deckgl-overlay` canvas gets tabindex -1 (the list is the accessible equivalent).
25. **Strip:** make it a single tab stop with roving tabindex and arrow keys.
26. **Smaller fixes:**
    - scorecard `.sc-c .df` at least 13 px;
    - pluralise "1 hours";
    - allow `.st-row .nm` to wrap under text-spacing;
    - give `#now-num` `role="img"` or a visually hidden span.
27. **Remove dead code:** the unused copy keys listed in r1-C #17 and the `.mk.anim` rule.
28. **Phone length:** if it is needed to stay ≤ 9,000 px, put the calibration CHART (not its text) behind `<details>` on phones.

## Done means
Re-run all your checks at 360, 390, 768 and 1440, in light and dark, in both languages, with touch and with reduced motion:
- length;
- overflow;
- console errors;
- contrast, including new marks and states;
- numcheck;
- the interactions;
- the r1 task tests.

Also test with an extra fixture: copy site-data.json into a temporary file in which one more station is null, one is 25 h stale and one forecast point is null. Make sure nothing breaks.

Report briefly: what changed, the measured numbers, and anything you could not do.
