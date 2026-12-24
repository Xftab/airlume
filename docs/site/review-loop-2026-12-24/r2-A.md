# r2, lens A: visual design, motion and charts

Scripts: `work-A/r2/`. Screenshots: `shots-r2-A/`. Frames (CDP screencast): `work-A/r2/cast/`. Live data, AQI 321, no patch. SwiftShader. System font in place of Archivo.

## (a) Scores (written before reading r1-A)

| # | Category | Score | Why |
|---|---|---|---|
| 1 | Visual design | 7 | Strong numeral and band-tinted sky. The hero's left column ends about 140 px early. The tonight/morning line (17 px) is smaller than the low/high sentence (20 px). |
| 2 | Motion and hover/press | 6 | Real tokens, compositor-only, perfect reduced motion. But the count-up stalls, the language switch blanks the page, the range arrives last, 3D labels pop, and the Ask card snaps. |
| 3 | Data visualisation | 7 | Good forecast and calibration charts. The forest axis wastes 40%; 3D has no geography; the heat map has 15 steps and 7 px markers. |
| 4 | UX and task flow | 7 | Now, tonight and the worst station are above the fold. The Ask opening answer repeats the hero. |
| 5 | Accessibility | 6 | 200 heat-map values at 11 px on phones; Hazardous marks 1.5:1 in dark. |
| 6 | Mobile | 7 | The docked tip covers the note text, and the "Airlume forecast" label is clipped. |
| 7 | Content clarity and honesty | 8 | Computed and careful wording. |
| 8 | Performance and polish | 7 | Scroll p95 16.8 ms. A 303–347 ms long task falls inside the hero animation. CLS about 0.01. |
| | **Mean of 1 to 8** | **6.9** | |
| 9 | Overall vs best-in-class | 6.5 | |

## (b) Ranked defects

1. **Major: the count-up freezes, then snaps, and falls out of step with the marker.**
   - Where: `watch3d` l.2786–2794 (idle fires about 450 ms after load); `countUp` l.1430.
   - Evidence: 305 at 333 ms, 307 at 432 ms, then 321 at 845 ms. Long tasks: 303 ms at 1440, 347 ms at 390. The compositor marker reaches about 318 while the text reads 305. `motion-countup-1440.jpg`.
   - Fix: start deck.gl at `setTimeout(() => idle(go), MOTION.d4 + 300)`, and only when `#stations` is within `rootMargin:"150% 0px"`. Derive the count from the marker animation's `getComputedTiming().progress`.
2. **Major: the language switch blanks the whole page.**
   - Where: l.805–809, `setLang` l.3436.
   - Evidence: `main` is at opacity 0 at 196 ms, then the new text pops in at 296 ms. Max frame 117 ms; long tasks of 79 and 74 ms. The EN/UR pill does not slide. `motion-lang-1440.jpg`.
   - Fix:
     - Dip to `.35`, never 0: 100 ms with the in curve, then 180 ms with the out curve.
     - Skip redrawing charts whose labels did not change.
     - Make the pressed state one pill moved by `translateX`: 180 ms, io.
3. **Major: the forecast's 80% range appears last.**
   - Where: l.1831–1844.
   - Evidence: the band, portal and CAMS sit at opacity 0 until 840 ms, and the sequence ends at about 1,160 ms. Both static screenshots, `sec-1440-light-forecast.jpg` and `sec-390-dark-forecast.jpg`, show the chart without a band. `motion-drawin-1440.jpg`.
   - Fix:
     - Band at 0 ms (320 ms).
     - Observed line at 0 ms and forecast line at 200 ms (500 ms each).
     - Portal and CAMS at 450 ms (180 ms).
     - Everything done by 700 ms.
4. **Major: 3D labels hop and vanish during camera moves.**
   - Where: `updateLabels` l.2585–2625 rebuilds `textContent` and reads `offsetWidth` for every label, every frame.
   - Evidence: 152–217 layouts per 700 ms FlyTo. Shahdara is hidden from 462 to 679 ms, then reappears elsewhere. `motion-cam-1440.jpg`.
   - Fix: fade labels out (100 ms) when a transition starts; re-place them on `onTransitionEnd` and fade in (180 ms). Cache label sizes.
5. **Major: Hazardous `#6b1236` is 1.5:1 on the dark panel**, in the 3D columns, the station bars and the heat-map cells (l.1151, `markRing` l.1184).
   - Lightening it collides with Very unhealthy, so add an outline instead:
     - `inset 0 0 0 1.5px #f2ede399` on cells and bars;
     - ColumnLayer `stroked:true`, `getLineColor:[242,237,227,150]`.
6. **Major (rule breach): heat-map values are 11 px.** `table.wk .c` l.512; 200 values at 390.
   - Fix: 13 px at weight 600 with `letter-spacing:-.02em`, and phone cells 30 px tall.
7. **Minor: the Ask card snaps.**
   - Where: l.2409–2428 and `.dots` l.398.
   - Evidence: a 320 ms fake wait; the dots overlap the "Right now" label; the card shrinks about 60 px and the 3D section jumps. `motion-ask-1440.jpg`.
   - Fix: hide `.a-q` while busy, hold `min-height` and release it over 320 ms, and cut the wait to 180 ms.
8. **Minor: scorecard press is dead.** The hover transform (l.843) overrides `:active` (l.831).
   - Fix: `.sc-c:not(.none):hover:active{transform:scale(.97)}`.
9. **Minor: scorecard hover looks the same as selected** (both a 2 px ink ring).
   - Fix: hover gets `0 0 0 1px var(--line-strong)` plus the lift; selected gets `0 0 0 2px var(--panel),0 0 0 4px var(--ink)`.
10. **Minor: the forest domain is −40 to 20, but the data spans −16 to 17.**
    - Fix: pad it to ±5, rounded to 5.
11. **Minor: phone forecast tip.** It covers the note paragraph (`st-390-light-fc-tip-panel.jpg`), and the end label is clipped.
    - Fix: reserve 104 px below the axis while the tip shows, and keep the end label inside `W-m.r`.
12. **Minor: heat-map steps.** There are 15 shades, and Unhealthy step 3 has the same lightness as Very unhealthy step 1 (OKLab L 0.513 and 0.511).
    - Fix: 2 steps per band, and 10 px ▲▼ badges.
13. **Minor: polish.**
    - Dark `--range` should be `#f2ede314`.
    - The `--ease-in` alias is still an out curve.
    - The nav indicator chases through every section on a click; lock the spy until the scroll ends.
    - Header `backdrop-filter` adds 196 ms of paint per 3 s of scroll; use `blur(10px)`.

## (c) Top 5 changes

1. Start deck.gl after the hero motion, and tie the count to the marker.
2. Draw the forecast band first, with the whole entrance done in 700 ms or less.
3. Replace the language blank-out with a dip to .35 and a sliding pill.
4. Keep 3D labels stable during camera moves, and outline Hazardous marks in dark.
5. Heat-map values at 13 px with 2 steps per band; fix the Ask height snap and the scorecard press.

## (d) Motion and hover spec (changes from r1 marked *)

| Element | Trigger | Property | From → to | Dur (ms) | Ease | Reduced motion |
|---|---|---|---|---|---|---|
| `#now-num`, `.mk` | first paint | text from the animation's progress; transform | yesterday → now | 700 | out | final value |
| *deck init | count + 300 ms, near view | n/a | n/a | n/a | n/a | same |
| *Forecast band | 30% in view | opacity | 0 → 1 | 320 at 0 | out | none |
| *Lines | 30% in view | stroke-dashoffset | len → 0 | 500 at 0 / 200 | out | none |
| *Portal, CAMS | after the lines | opacity | 0 → 1 | 180 at 450 | out | none |
| *`main` (language) | switch | opacity | 1 → .35 → 1 | 100 / 180 | in / out | instant |
| *`.seg` pill | press | transform | old → new | 180 | io | instant |
| *3D labels | camera start / end | opacity | 1 → 0 / 0 → 1 | 100 / 180 | in / out | instant |
| *`#answer` | new answer | min-height release | old → new | 320 | out | instant |
| *`.sc-c` | hover / active | transform, box-shadow | −1 px lift / scale(.97) | 180 / 100 | out | none |
| `.tip.follow`, `#wk-ring` | pointer | transform | previous → new | 100 | out | instant |
| Buttons, chips | `:active` | transform | scale(.97) | 100 | out | none |
| *Nav indicator | spy (locked during click scroll) | transform | → link | 320 | io | instant |
| FlyTo | camera | view state | → target | 700 | io | 0 |

**Measured good:**
- Hover sweeps, toggles, disclosures and scrolling: p95 16.7–16.8 ms, with 0 long tasks.
- Under reduced motion: 0 animations and 0 transitions, nothing hidden.
- No HTML layout properties are animated; only small SVG attribute tweens.

## (e) r1 defects re-checked

| r1 defect | Status | Evidence |
|---|---|---|
| 1 Null AQI crash | Fixed | Renders; Safari Park shows "No reading". |
| 2 Draw-in never plays | Fixed | It plays, in the wrong order (new #3). |
| 3 Station values invisible | Fixed | Values sit outside the bars. |
| 4 Negative count-up | Fixed | Starts at 262, but stalls (new #1). |
| 5 Heat-map tip and ring | Fixed | The tip sits above the cell, and the ring glides at 100 ms. |
| 6 deck.gl mid-scroll | Partly | Now in idle time, but that lands inside the hero animation. |
| 7 No press states | Partly | Scale on press exists; the scorecard is overridden, and nav links have none. |
| 8 Missing hovers | Fixed | |
| 9 Tips snap | Fixed | 180 ms in, 100 ms out. |
| 10 Chevrons | Fixed | One shared rule. |
| 11 Language flicker | Not fixed | Now a full blank frame; max frame 117 ms. |
| 12 Phone tip over toggles | Partly | Now covers the note text instead. |
| 13 Visual items | Partly | Hero gap about 140 px (was 260). Still 15 shades. "From above" still leans. The dark range and the `--ease-in` alias are unchanged. |
