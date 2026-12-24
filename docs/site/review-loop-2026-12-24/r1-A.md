# r1, lens A: visual design, motion and charts

Scripts are in `/home/claude/loop/work-A/` and screenshots in `/home/claude/loop/shots-r1-A/`.

**The live data crashes the page.** Safari Park has `aqi: null`, and `band(null).color` throws at l.2102. After that the hero number, forecast chart, heat map and accuracy section never render. Everything below was measured with a patched copy of the data that drops that station (`work-A/site-data-patched.json`), so scores read "as served (patched)".

## (a) Scores

| # | Category | Score | Why |
|---|---|---|---|
| 1 | Visual design | 4 (7) | Strong hero numeral and band-tinted sky. The left column of the hero is empty, and the sections below the hero all have the same weight. |
| 2 | Motion and hover/press | 3 (4) | Draw-in wiped out, negative count-up frame, no press states, heat-map tip jumps, 19 durations and 6 curves. Reduced motion is perfect. |
| 3 | Data visualisation | 2 (7) | The forecast, scorecard, forest and calibration charts are good. The heat-map tip covers data, and the station values are invisible. |
| 4 | UX and task flow | 2 (6) | As served, there is no AQI number. |
| 5 | Accessibility | 4 (7) | Consistent focus, keyboard grid. Station values measure 1.04:1. |
| 6 | Mobile | 4 (7) | The docked tip covers the toggles, and the strip shows 4 hours. |
| 7 | Content clarity and honesty | 5 (8) | Careful wording. As served, the advice has no number. |
| 8 | Performance and polish | 2 (5) | Page error; a 305 ms long task during scroll; an 83 ms frame on the language switch. |
| | **Mean of 1 to 8** | **3.3 (6.4)** | |
| 9 | Overall | 2 (6) | |

## (b) Ranked defects

1. **Blocker: a null station AQI crashes the render.**
   - Where: l.2102; the same pattern is in `layers3d` l.2195 and `drawFlat`.
   - Evidence: pageerror "reading 'color'"; `BLOCKER-crash-1440-hero.jpg` and `-390-week.jpg`.
   - Fix:
     - `band(null)` returns `{color:'var(--line-strong)',text:'var(--ink)'}`.
     - The row shows "No reading" on a dashed track.
     - Filter null stations out of the columns.
     - Wrap each `render*` in `try/catch`.
2. **Major: the forecast draw-in never plays.**
   - Where: l.1655–1668. The ResizeObserver's first callback (l.2978, l.3013) redraws and clears the SVG.
   - Evidence: `drawchk.py` shows all 6 animated nodes detached 33 ms after they start, at 1440 and 390. At 1440 the chart is below the fold anyway.
   - Fix:
     - Redraw only when `contentRect.width` changes.
     - Trigger `drawForecast(true)` from an IntersectionObserver at 30% visibility.
3. **Major: station values are invisible.**
   - Where: `.st-row .bar b{background:var(--bg)}` (l.446), with white text set at l.2104 when `w>78`.
   - Evidence: `bar.py` measures white on `#fbfaf7` for Shahdara 412.
   - Fix: give the in-bar label a transparent background. Better: put the label outside and cap the bar at 80%.
4. **Major: the count-up shows a negative number.**
   - Where: l.1298. The rAF time is earlier than `t0`.
   - Evidence: the first frames read "-67" and "-71".
   - Fix: use `Math.max(0,k)`. Count from yesterday's value (262→321), not from 0.
5. **Major: the heat-map tip covers the next rows, and the hovered cell is not marked.**
   - Where: l.2552 passes `cr.bottom+6, follow=false`.
   - Evidence: `st-1440-light-wk-tip.jpg`; `hover.py` shows no style change on hover.
   - Fix: place the tip above the cell (flip if it would clip), use `follow=true`, and add one ring element moved by `transform`.
6. **Major: deck.gl starts in the middle of a scroll.**
   - Where: `watch3d` l.2381, `rootMargin:"100%"`.
   - Evidence: a 305 ms long task as the canvas appears, with a 366 ms frame.
   - Fix: initialise in `requestIdleCallback` after load, with a 3 s timeout.
7. **Major: nothing gives press feedback.** There are no `:active` rules; the press diff was empty for all 26 control kinds.
8. **Minor: hover is missing** on `details.more>summary`, `.a-how>summary`, `.vul-more>summary`, `#notes-tg`, `#wk-vals`, `a.brand` and the heat-map cells.
9. **Minor: tooltips snap in and out.** The `.tip` opacity (l.287–294) only transitions under `.follow`.
10. **Minor: chevrons are inconsistent, and the content snaps open.** l.278 animates the chevron; l.372, 572, 637, 745 and `.st-more` do not.
11. **Minor: the language switch flickers.**
    - Where: l.764–765, l.2974. It lasts 90 ms; `.links` and `.foot` snap; there are 3 long tasks of 54–59 ms.
    - Fix: fade out, apply the change on `transitionend`, then fade in.
12. **Minor: the phone forecast tip covers the toggles** (l.1704–1711, `st-390-dark-fc-tip.jpg`). Fix: dock it below the x-axis.
13. **Minor: visual issues.**
    - The hero is empty from 480 to 740 px at 1440. Fix: lower `#adv-body` min-height from 560 to 470, or move `#figs` into the left column.
    - Band chips repeat.
    - The heat map uses 15 shades. Fix: use 2 steps per band, and enlarge the high/low markers from 6 to 8 px.
    - "From above" still has pitch. Fix: use pitch 0.
    - The dark range band is heavy. Fix: `#f2ede314`.
    - `--ease-in` is an ease-out curve.

## (c) Top 5 changes

1. Guard null values and isolate each section's render.
2. Make the forecast draw-in play when the chart scrolls into view.
3. Fix the station labels, the heat-map tip and the hover ring.
4. Adopt the token system below, with press states, tip fades and disclosure motion.
5. Defer deck.gl to idle time, and fix the count-up.

## (d) Motion and hover spec

**Durations:**
- `d1` 100 ms: press, and a tip following the pointer.
- `d2` 180 ms: hover, toggles, fades, disclosures.
- `d3` 320 ms: settle, data change, answer.
- `d4` 700 ms: one-time stories.

**Easing:**
- `out` `cubic-bezier(.2,.7,.2,1)`: arrivals.
- `io` `cubic-bezier(.65,0,.35,1)`: moving from A to B.
- `in` `cubic-bezier(.4,0,1,1)`: exits.

**Stagger:** 40 ms between siblings, at most 6 items. Chart layers start when the layer before is 60% done.

**Still:** body text, axes, gridlines, heat-map cells, the skyline, and numbers after the first count.

| Element | Trigger | Property | From → to | Dur | Ease | Reduced motion |
|---|---|---|---|---|---|---|
| Buttons, chips, `.tg`, `.seg`, legend, `.sc-c` | `:active` | transform | scale(.97) | d1 | out | none |
| `.st-row`, `.strip button`, `summary` | `:active` | background | +6% ink | d1 | out | instant |
| `.tg`, chips, legend | `:hover` | border-color, background | line-strong → ink | d2 | out | instant |
| `summary`, `#notes-tg`, `.linkbtn` | `:hover` | color | muted → ink | d2 | out | instant |
| `#wk-vals .tr` | `:hover` | box-shadow | → 4px accent-soft | d2 | out | instant |
| `.sc-c` | `:hover` | transform, shadow | translateY(-1px), lift | d2 | out | shadow only |
| All chevrons | open | transform | rotate ±90° | d2 | io | instant |
| Disclosure content | open | opacity, transform | 0, −4px → 1, 0 | d2 | out | instant |
| `.tip` | show / hide | opacity | 0 ↔ 1 | d2 / d1 | out / in | instant |
| `.tip.follow`, `#fc-cross`, new `#wk-ring` | pointer | transform | previous → new xy | d1 | out | instant |
| `#now-num`, `.scale .mk` | first view | text, transform | yesterday → now | d4 | out | final value |
| Forecast: observed, then forecast | 30% in view | stroke-dashoffset | len → 0 | d4, +420 ms | out | none |
| Range band, portal, CAMS | after the lines | opacity | 0 → 1 | d3 | out | none |
| `.ser` toggle | click | opacity | 1 ↔ 0 | d2 | io | instant |
| Forest, calibration marks | in view / switch | x1, x2, cx | old → new, 40 ms stagger | d3 | io | none |
| `.sec-head`, `.panel` | enter view | transform | 16px → 0, 40 ms stagger | d3 | out | none (never opacity) |
| `#map3d canvas` | deck ready | opacity | 0 → 1 over the skeleton | d3 | out | instant |
| Columns (`getElevation`) | first render | elevation | 0 → value | d4 | out | instant |
| Camera (FlyTo) | cam-seg, select | view state | → target | d4 (was 900 ms) | io | 0 |
| `#answer .a-body` | new answer | opacity, transform | .2, 6px → 1, 0 | d3 | out | instant |
| `main`, `.foot` | language | opacity | 1 → 0 → 1 | d1 / d2 | in / out | instant |
| Nav indicator (one bar) | section change | transform | old link → new | d3 | io | instant |
| `.top.tuck` | scroll | transform | 0 ↔ −52px | d2 | io | none |

Nothing animates `top`, `left`, `width`, `height` or `margin`. Delete the unused `.mk.anim{transition:left}` at l.189.

**Measured now (patched):**
- p95 frame time is 16.7 ms for hover sweeps, toggles and disclosures.
- Under reduced motion: 0 animations, 0 transitions, nothing hidden.
- CLS ≤ 0.0033.
