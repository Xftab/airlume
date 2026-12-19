# Airlume website redesign spec (v3, 18 Dec 2026) — decisions are final; build to this

Inputs: `research/design-research.md` (what the best products do), `research/ux-audit.md` (what is wrong with v2), `BRIEF.md` (honesty rules, data schema — still binding), `RULES.md` (hosting rules — binding). Read all four first. Where they disagree, this file wins.

The owner's complaint: the heat map, the charts and the UI/UX are weak; wants a professional, distinctive design with transitions. Benchmark: the polish of Apple Weather and IQAir, the chart craft of the FT/NYT graphics desks, the honesty of a forecast scorecard. **Rebuild `index.html` from a clean structure**; reuse logic from `research/current-index.html` (data helpers, ask/rule reader, 3D view) where it is sound, but not its layout or CSS.

## 1. Identity

- **Atmosphere reflects the air.** The hero background is a full-bleed two-stop sky gradient tinted by the CURRENT band (a hazy, low-saturation tint of the band colour at the top fading to the page ground), with the flat Lahore skyline silhouette (Minar-e-Pakistan, Badshahi Mosque domes and minarets, low blocks) at its foot in soot ink, softened by a haze layer whose opacity follows `now.aqi/500`. No fixed smog-yellow field any more (it reads as "Moderate").
- **Ground and ink:** paper `#fbfaf7` / ink `#16140f`; dark theme ground `#0f0d0a`, ink `#f2ede3`, panels `#1a1712`. Hairlines `light-dark(#e7e2d8, #2c271f)`. Muted text `light-dark(#5d574c, #a89f8e)` (must pass 4.5:1).
- **One brand accent:** deep teal `#0e6e6a` (dark: `#5cc5bd`) for interactive elements, Airlume's forecast line, focus rings and "measurably better". Not maroon (reads as danger), not yellow.
- **Type:** Archivo (Google Fonts) 400/500/600/800 with system fallback; `font-variant-numeric: tabular-nums` on every number. A fixed scale only: 13 / 15 / 17 (body) / 20 / 26 / 34 / 48 / 96–140 (hero number). Line length ≤ 68ch. Body text 17px, never grey paragraphs under 15px.
- **Urdu line** "لاہور کی ہوا" in Noto Nastaliq Urdu stays beside the wordmark, `dir="rtl" lang="ur"`.

## 2. AQI band colours for this site (data only)

The v2 palette was not ordered (Moderate ≈ USG; Very unhealthy lighter than Unhealthy). Use this ordered palette — same Punjab band boundaries and names, colours chosen so each band is darker and warmer than the last:

| range | label | fill | text on fill |
|---|---|---|---|
| 0-50 | Good | #5bb97b | ink |
| 51-100 | Satisfactory | #b9d35a | ink |
| 101-150 | Moderate | #f4cf3d | ink |
| 151-200 | Unhealthy for sensitive groups | #f39a2f | ink |
| 201-300 | Unhealthy | #e2553a | ink |
| 301-400 | Very unhealthy | #ad2f5f | white |
| 401-500 | Hazardous | #6b1236 | white |

In dark theme keep the same fills (data must not change meaning between themes); Hazardous gets a 1px `#ffffff33` inner outline so it does not vanish. Footer note: "Band colours on this site are ordered for legibility; band names and ranges are the Punjab EPA's."

## 3. Page structure (in this order)

1. **Top bar** (sticky, 60px, paper with hairline; blur behind on scroll): wordmark mark + "Airlume" + Urdu line · section links with a current-section underline driven by IntersectionObserver · language switch "English | Roman Urdu". On ≤ 720px: links in a horizontal scroller with an edge fade and shorter labels (Now · Forecast · Ask · Week · Accuracy · Method).
2. **Hero / Now** (≈ 70% of the first screen):
   - Left: small label "Lahore city AQI · 12:00 PKT"; the number huge (96–140px, 800) **in ink**, beside a band chip filled with the band colour; a freshness pill "Updated 4 h ago" computed from `now.at` vs the viewer's clock (if > 3 h, pill turns amber-outline and says "Last published hour").
   - A **0–500 scale bar** (Apple's range-bar pattern): seven band segments to true scale, a ring marker at `now.aqi`, and a bracket showing the next-24-hour forecast low–high from `forecast.points`.
   - One code-written finding sentence (hero_finding_template).
   - Right: "What to do now" card from `advisory` for the current band: general public line(s) + top 3 vulnerable-group lines, `mask_note` when masks are advised, the source line in 13px. (This is the biggest content gap against IQAir/AirNow.)
   - Below: three compact figures in one ruled row: same hour yesterday (with ▲/▼ and difference), forecast low (time, range), forecast high (time, range).
3. **Forecast** (one wide panel, the page's main picture):
   - Chart: last 24h observed (solid ink, 2px), Airlume forecast (solid teal 2.5px — not dashed), 80% range as one neutral translucent band (`light-dark(#16140f14, #f2ede31f)`), future half on a faint tint with a "Now" rule. Portal and CAMS: thin 1.25px muted lines, distinguished by dash pattern AND direct end labels ("Punjab portal", "CAMS model (reads about 57 low)" — the 57 is not in the JSON: write "reads well below ground stations"), toggles as small chips.
   - Y axis: ticks every 50 (100, 150 … ) chosen to fit; thin band-colour ruler at the left edge; x axis: every 3h on desktop, every 6h on phones; on ≤ 480px show the last 12 h + next 24 h.
   - Label the band in place: "80% range · held 67–82% of hours in tests" (numbers from `scores.range80` hold-out min/max).
   - Hover/tap crosshair with one tooltip card (time, observed, Airlume + range, portal, CAMS), keyboard arrows; on touch, tap-and-drag scrubs.
   - Below the chart: a **24-hour strip** (Apple's hourly row): 24 small cells (time, coloured dot, value) horizontally scrollable with snap; current hour highlighted. This replaces the hidden table for most people; keep the full table in a `<details>`.
4. **Ask Airlume** (directly under the forecast): question bar (large, rounded, teal Ask button), example chips (EN or Roman Urdu per language), and an **answer card that starts filled** with the "now" answer (no empty panel). Card: the sentence (20px), 1–2 supporting lines, a "Show me" link that scrolls/moves the relevant view (chart, station, week, accuracy) — **no automatic scrolling away from the answer**, except moving the 3D camera which sits right below. "How this was read" is a `<details>` containing the form JSON and who filled it. Loading state: three-dot shimmer in the card for the model call; disable the button. Add intents: `health` ("is it safe to jog/go outside/for children") → answer from `advisory` for the band at the asked time (forecast point if a time is given), and map "morning/subah" to the 06:00–09:00 window ("evening/shaam" 17:00–20:00, "night/raat" 21:00–02:00) taking the mean of forecast points in that window. Other cities: "This page covers Lahore only" (do not mention other cities).
5. **Stations in 3D** (same section as Ask, under the answer card): deck.gl 9.4.1 from jsdelivr, **loaded only when the section is within 1 screen** (IntersectionObserver), with a skeleton until ready. Columns: radius ≈ 600 m, height = AQI × 25 m so differences are visible; band fill; top cap ring; labels **only for the 3 highest, the lowest and the selected station** (collision-free); others on hover. Ground: a soft rounded plane with a faint 2 km grid and a north arrow + "5 km" scale drawn in HTML; **no invented geography** (do not draw a river, roads or boundary — there is no data for them). Camera buttons are a segmented control with an active state. Tap a column = select it, highlight the row in the list. Fallback: flat SVG view if WebGL or the library fails.
   - **Station list instead of the stacked table**: one row per station, sorted highest first: name, inline horizontal AQI bar (0–500 scale, band colour, value at the bar end), main pollutant; PM2.5/PM10 and the time revealed on row tap (accordion). The shared reading time is stated once above the list; a station whose time differs gets its own time in amber. Keep `#stations-table` (a real table, visually hidden) for export and screen readers, wired to the `claude:export` hook.
6. **This week (heat map)** — rebuild completely:
   - Rows = 7 local days (today on top, labelled "Fri 18"), columns = 24 hours (labels every 3h), square-ish cells with 2px gaps and 3px radius, filled with the ordered band colours; a final **"Peak" column** per day (value printed); a bottom **"Typical hour" row** = mean over the 7 days per hour (value-coloured, printed every 3h) so the daily cycle is visible.
   - "Now" cell outlined in ink; week max ▲ and min ▼ marked in the cell; missing hours dashed outline; 500 values with a small corner tick.
   - Legend above the grid: only the bands that occur, each with "N h"; hovering/focusing a legend band dims the other cells to 25% (150ms).
   - "Show values" switch prints the number in each cell (font 11px is allowed only inside cells, ink or white per the table).
   - Below 600px: transpose to 7 columns × 24 rows (days across, hours down), cells ≈ 40 × 18 px so values fit; same features.
   - Keyboard: the grid is a focusable table, arrow keys move a focus cell and show its tooltip.
   - One sentence above: week high and low with times, and today's vs the 7-day typical.
7. **How good is it** (accuracy) — cut length by ≥ 50%:
   - Headline (code-written): "On 15 days we had not tuned on, Airlume's 1-hour forecast had 10.0 AQI points less error than the Punjab portal's" (from `vs_portal` lead 1), with the 95% interval in smaller text.
   - **Scorecard grid** (ECMWF style): rows = Punjab portal, Repeat last reading, Same hour yesterday? (only if in the JSON — `vs_persistence` only has persistence; use what exists: portal, repeat last reading, 3 Dec version), columns = 1, 3, 6, 12, 24 h. Cell = difference with a teal ▲ "better" only when hi < 0, grey "≈" when the interval includes 0, red ▼ when lo > 0; empty "–" where not compared. Tap a cell → detail line below with MAE vs MAE, interval, n days, and DM p-value from `scores.dm_holdout` (label "test of the difference, not pre-registered").
   - **One dot-and-whisker chart** for the selected comparison (segmented control: Portal / Repeat last / 3 Dec version), leads on the y axis, difference on x with a labelled zero line, teal dots for better, grey otherwise. Draw-in 400ms.
   - **Calibration**: "We said 8 in 10. On the test days it was 7 to 8 in 10." — dots with whiskers on a 50–100% axis by lead, 80% target line, development-period hollow dots.
   - The 24 h baseline note (daily profile 50.2 vs 51.2) and the other notes in one compact "Notes" list; the full table in `<details>`.
8. **Method**: 5 steps as a horizontal stepper with connecting line (vertical on phones), then "What we do not claim" as a 2-column list with small icons drawn in CSS (not emoji).
9. **Checks band** (reconstruction): one dark full-bleed band with three big figures; space before the footer.
10. **Footer**: sources, permission line, team and supervisor, band-colour note, not medical advice, data time.

## 4. Motion (all off under `prefers-reduced-motion: reduce`, and listen for changes)

- Page load: skeleton blocks (shimmer 1.2s loop, stops when data arrive) for hero number, chart and grid; then hero number counts up from 0 over 600ms (ease-out-cubic) — the only count-up on the page; scale-bar marker slides to position (500ms).
- Forecast chart: range band fades in 250ms, observed line draws 450ms, forecast line draws 350ms after it; toggled lines fade 200ms.
- Sections: a gentle 12px rise + fade (300ms) the first time each section enters the viewport — content must already be in the DOM and readable without it (start opacity 1 if IntersectionObserver is missing; never hide content waiting for scroll on print/export).
- Hover states 150ms; tooltips appear without delay, follow with 80ms ease.
- 3D camera fly-to 900ms; selection highlight 200ms.
- Language switch: crossfade text 180ms.
- Easing: `cubic-bezier(.2,.7,.2,1)` for entrances, `ease-in-out` for state changes. Nothing loops except the skeleton shimmer; no bounce, no parallax.

## 5. Honesty and data rules (unchanged, binding)

Every number from `site-data.json` (now also `advisory`, `built_from`, `scores.dm_holdout`). Claims only where the 95% interval excludes zero. Test days are "days no candidate was scored or chosen on", never "unseen". Required limits from BRIEF.md stay visible. Health text is the adapted advisory with its source line, plus "General information, not medical advice."

## 6. Language

Every fixed UI string goes through `T(key)` with English in the HTML/JS as fallback, and is listed in `copy.json` under `en` (add new keys). Leave `ur_roman` values for new keys absent; a copy agent fills them after the build. The switch must not leave mixed-language card titles where a key exists.

## 7. Definition of done

- 360 / 390 / 768 / 1440 px, light / dark / no theme: no horizontal overflow, no overlapping labels, contrast ≥ 4.5:1 for text, focus visible, targets ≥ 44px on touch.
- Phone page length ≤ 9,000 px (v2 was 13,441).
- Lighthouse-style sanity: no layout shift after data load (reserve heights), deck.gl not loaded until near.
- No console errors (with the deck URL routed locally in tests).
- The 12 audit problems each addressed (list them in the report with how).
