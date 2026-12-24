# r3, lens A: visual design, motion and charts

Scripts `work-A/r3/`; shots `shots-r3-A/`; frames `work-A/r3/cast/`. AQI 321, SwiftShader, system font for Archivo.

## (a) Scores (written before I read r2-A)

| # | Category | Score | Why |
|---|---|---|---|
| 1 | Visual design | 7 | Strong numeral and type scale. Weak spots: a hard skyline haze seam, about 110 px empty in the advice card (1440), a stretched band chip on phones. |
| 2 | Motion and feedback | 6.5 | Tokens, a count tied to the marker, clean reduced motion. But the forecast flashes and rewinds, pill labels lose colour, the Ask card snaps open, and 13 transitions are still untokenised. |
| 3 | Data visualisation | 7.5 | Good forecast, scorecard and forest plot. The two-step heat-map shading blurs bands; "From above" shows faded 10 px dots. |
| 4 | UX and task flow | 8 | The hero answers now, tonight, the morning, the worst station and trust. |
| 5 | Accessibility | 7.5 | Focus is visible; reduced motion runs 0 animations. Dark hovers are invisible. |
| 6 | Mobile | 7 | The transposed grid works. Day labels read "We/Tu"; ▲▼ sit on the values; the header is 96 px. |
| 7 | Content and honesty | 8 | Careful. The accuracy lede is heavy with jargon. |
| 8 | Performance and polish | 7.5 | CLS ≤0.0023; scroll p95 16.8 ms; one load long task of 75–105 ms. |
| | **Mean of 1 to 8** | **7.4** | |
| 9 | Overall vs best-in-class | 7 | |

## (b) Ranked defects

1. **Major: the forecast entrance flashes the finished chart, then rewinds.**
   - Where: IO `threshold:0.3`, l.3930.
   - Evidence: the full chart at 25 ms, blank at 42 ms, redrawn by 700 ms (`seq-1440-light-fc-flash.jpg`).
   - Fix: trigger with `rootMargin:"0px 0px 160px 0px", threshold:0`. Skip the entrance if the box is already visible when the observer fires.
2. **Major: the pill and its label colour fall out of step.**
   - Where: l.911, `placePill` l.3862.
   - Evidence: the label turns `--bg` at once while the pill slides for 180 ms. "Repeat last" is invisible at 108–158 ms in dark, and "Ove" is lost at 204 ms (`seq-390-dark-cmp.jpg`, `seq-390-light-cam.jpg`).
   - Fix: `.seg.has-pill button{transition:color var(--d2) var(--e-io)}`. Better: a second label layer in `--bg`, clipped by the pill's own `clip-path`.
3. **Major: the Ask card grows in one frame but shrinks eased.**
   - Where: l.2672–2674.
   - Evidence: 246→307 px (390: 343→400) in one frame, against 307→200 over about 300 ms. The map below jumps 57–61 px.
   - Fix: animate `height` held→natural both ways, 320 ms on the out curve, with `overflow:clip`.
   - Note: `min-height` is a layout property, but it costs about 6 ms, which is acceptable.
4. **Major: skyline seam.**
   - Where: l.1726–1729.
   - Evidence: the top stop is at 0.87 opacity, so a hard pink or plum slab shows at y 843–935 (`hero-1440-light.jpg`).
   - Fix: stops at 0 → opacity 0, .45 → haze×1.1, 1 → haze×0.55.
5. **Minor: dark hovers are invisible.**
   - Where: `.st-row:hover` and `.strip button:hover`.
   - Evidence: `--soft` is about 1.05:1 on the background.
   - Fix: `--hover: light-dark(#16140f0f, #f2ede317)` on every row and strip; 2× on press.
6. **Minor: no hover** on the three `details.more > summary` or on `#notes-tg` (ink→ink, measured).
   - Fix: on hover, chevron `border-color:var(--ink)` plus a `var(--hover)` background with 8 px radius.
7. **Minor: the count marker shows at its end for one frame** (262 against 321) before animating. After that the count stays within 5 AQI of the marker.
   - Fix: call `mk.animate` synchronously in `renderScale` with `fill:"backwards"`, not in a rAF (l.1598).
8. **Minor: 3D labels are hidden for about 570 ms on every camera move.**
   - Fix: track the selected label each frame by `transform` from `viewport.project`; fade only the others.
9. **Minor: "From above" fades.**
   - Evidence: alpha 120 on the non-selected stations and 10 px discs (`combo-map-1440-light.jpg`).
   - Fix: in plan view, radius `400+aqi*2` m, alpha 255, selection shown by the ring only.
10. **Minor: legacy `.15s ease-in-out`** at l.84, 96, 108, 314, 382, 403, 411, 418, 540, 547–548, 561 and 621.
    - Fix: `var(--d2) var(--e-out)`.
11. **Minor: heat-map two shades per band.** The dark half of Unhealthy reads as Very unhealthy.
    - Fix: one fill per band; show the position within the band only in the tooltip.
12. **Minor: phone grid.**
    - Fix: "Wed/23" on two lines; move ▲▼ into the gap column or the `th`.
13. **Minor: the desktop hour strip** shows 16 of 25 hours with no cue that it scrolls.
    - Fix: the fade mask at every width, plus prev/next buttons on `pointer:fine`.
14. **Minor: the forecast tooltip trails by 100 ms.**
    - Fix: 60 ms or none; keep 100 ms on the heat-map ring.
15. **Minor (robustness): `whenQuiet` waits for good** if any endless rAF denies it 40 ms of idle.
    - Fix: run `init3d` after 3 timeouts.

Perf (1440, with 3D):
- Frames: interactions p50 16.7 ms. Camera p95 33 ms (software GL).
- Long tasks: 75 ms at load, 51 ms on the language switch.
- Animated layout properties: only `min-height`.

## (c) Top 5 changes

1. Trigger the forecast entrance off-screen; skip it if already visible.
2. Ease the pill label colour with the pill.
3. Ease the Ask card both ways.
4. Fix the skyline haze; fill the advice card's dead space.
5. A `--hover` token, hover on every summary, all transitions on tokens, one fill per band.

## (d) Motion and hover spec (* changed)

| Element | Trigger | Property | From → to | ms | Ease | Reduced motion |
|---|---|---|---|---|---|---|
| `#now-num`, `.mk`* | first paint, sync | text from progress; transform, backwards fill | yesterday → now | 700 | out | final value |
| Forecast* | 160 px before view | band opacity; line dashoffset | band 320@0; lines 500@0/200; others 180@450 | ≤700 | out | static |
| `.seg` pill + label* | press | clip-path; color | old → new | 180 | io | instant |
| `main` (language) | switch | opacity | 1 → .35 → 1 | 100/180 | in/out | instant |
| `#answer`* | answer | height, both ways | held → natural | 320 | out | instant |
| 3D labels* | camera | opacity; selected label tracked by transform | 1→0 / 0→1 | 100/180 | in/out | instant |
| Rows, strip, summaries* | hover / active | background `--hover` / 2× | — | 180/100 | out | none |
| `.sc-c` | hover / active / selected | −1 px lift + 1 px ring / scale .97 / 2 px ink ring | — | 180/100 | out | none |
| Forecast tip* | pointer | transform | prev → new | 60 | out | instant |
| `#wk-ring` | pointer | transform | prev → new | 100 | out | instant |
| Buttons, chips | `:active` | transform | scale .97 | 100 | out | none |
| Nav indicator | spy | transform | → link | 320 | io | instant |
| Camera | move | view state | → target | 700 | io | 0 |

## (e) r2 defects re-checked

| r2 | Status | Evidence |
|---|---|---|
| 1 Count stalls | Fixed | Within 5 AQI of the marker; load long task 75 ms (was 303). |
| 2 Language blank-out | Fixed | Dips to .35; 386 ms in all. The label colour now lags (#2). |
| 3 Range last | Fixed | Order and ≤700 ms are right; the flash is new (#1). |
| 4 Labels hop | Fixed | Fade 100/180 ms; hidden 570 ms (#8). |
| 5 Hazardous in dark | Fixed | Light outline on bars and columns, ring on cells. |
| 6 11 px values | Fixed | 13 px, weight 600. |
| 7 Ask snap | Partly | The shrink eases; the grow still snaps (#3). |
| 8 Scorecard press | Fixed | scale(.97). |
| 9 Hover = selected | Fixed | In dark the hover shadow is invisible. |
| 10 Forest domain | Fixed | |
| 11 Phone end label | Partly | "Airlume" still sits on the band edge at 390. |
| 12 15 steps | Partly | Down to 2 per band; still confusable (#11). |
| 13 Polish | Partly | `--range`, `--ease-in` and the nav lock are fixed. The header blur still adds about 160 ms of paint per scroll pass. |

**Gap to best-in-class:** FT, NYT and Apple pages never show a rewinding frame, a label that loses its colour, or a snapping box. Here the skyline seam and the empty card read as unfinished, and the heat map asks the reader to tell 14 shades apart. Fixing #1–#4 would earn motion an 8 and the site about 8 overall. A 9 also needs #9 and #11–#13.
