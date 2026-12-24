# r1 lens B: UX, accessibility (WCAG 2.2 AA), mobile

Setup: port 8802, Playwright with Chrome and SwiftShader, deck.gl routed locally, fonts blocked. Scripts and JSON are in `/home/claude/loop/work-B/`; screenshots are in `/home/claude/loop/shots-r1-B/`.

**The site crashes on the live data.** Safari Park has `aqi: null`, so `band(null).color` throws in `renderStationList` (l.2102). The throw escapes `load()` (l.3005), and nothing after it runs: the hero number, chart, answer, heat map, accuracy, method, checks, 3D, and every event listener (l.3020–3042).

For the rest of the review I used a copy with only that call guarded (`work-B/patched.html`). It is scored in the second column.

## (a) Scores

| # | Category | As shipped | After the 1-line fix | Why |
|---|---|---|---|---|
| 1 | Visual design | 4 | 7 | As shipped, half the page is empty skeletons (`full-1440-light-en.jpg`) |
| 2 | Motion | 3 | 6 | Transform-only reveal; reduced motion leaves 0 animations (lens A goes deeper) |
| 3 | Data visualisation | 2 | 6.5 | Chart, grid and accuracy charts are blank. Fixed: an invisible station value and figure overlaps remain |
| 4 | UX and task flow | 2 | 6 | Ask reloads the page and the language switch is dead. Fixed: tasks 2, 4 and 5 are still slow on phones |
| 5 | Accessibility | 3 | 6 | Good grid and chart semantics; mouse-only phone steps, lost focus, 400% overlap |
| 6 | Mobile | 4 | 6 | No overflow, but overlaps at 360–390; UR 360 is 8,973 px |
| 7 | Content | 4 | 6.5 | Honest wording; Ask answers are number dumps with no verdict |
| 8 | Performance and polish | 1 | 6 | An uncaught exception on real data, with no fallback |
| | **Mean 1–8** | **2.9** | **6.3** | |
| 9 | Overall | **2** | **6** | |

## Task tests (fixed copy)

| Task | 390 touch (EN; UR adds about 25–60 px) | 1440 |
|---|---|---|
| Safe now? | 0 scrolls: 321 at y 226, advice and children lines by y 700 | 0 |
| Tonight / tomorrow 06:00 | `#finding` is hidden on phones. Strip: 2 scrolls, plus 2 sideways swipes for 06:00 (4 of 25 cells visible). Or a chip: 2.7 screens and 1 tap | Finding visible; strip 2 scrolls |
| Child or elderly | 0 scrolls; 2 lines behind "2 more" | 0 |
| Worst area | 3–4 scrolls (y 3231); the worst value is invisible (#4) | 3 scrolls |
| Trust? | 5.5 screens (y 4672); jargon headline | 5 scrolls |

**Ask box, EN and UR UIs:**
- **Kids to school tomorrow:** averages 00–19 h (334) with no yes/no. The children's line comes 4th, and the card is 760 px tall (`ask-390-en-0.jpg`).
- **"Aaj raat … walk":** good (21–02 h, 358, advisory, in Roman Urdu).
- **"Gulberg vs Township":** gives Gulberg only and never says Township is not a station.
- **"What does 321 mean?":** an "I can answer about…" fallback.
- **"Better this week?":** answers with *last* week's peak and low, which is misleading.
- **Typo question ("tmrow mornin gulbrg"):** silently gives "city AQI now".
- **Empty submit:** silently re-answers "now".
- **200+ characters:** cut at 200, answered fine.
- **"Grandmother today":** read as intent "now", not health.
- **Karachi:** correct "Lahore only".

## (b) Ranked defects

**Blockers**

1. **The page dies on a null station AQI.**
   - Where: `band()` (l.1140), with callers at l.2102, 2105, 2193, 2197 and 2339.
   - Evidence: the pageerror stack (`work-B/err.py`), `asis-390-top.jpg` (no hero number).
   - Fix:
     - `band(v)` returns `{label:"No reading",color:"#c9c2b6",text:"#16140f"}` for null or non-finite values. Write "no reading", not "AQI 0" (the fixed copy says "Safari Park, AQI 0").
     - Bind listeners before rendering, and wrap each render or draw in try/catch.
2. **Ask leaks the question into the URL.** Without the listener, the form does a native GET: `index.html?q=Is+it+safe+to+send+my+kids…`. Fix: add `onsubmit="return false"` inline on `#ask-form` (l.871).
3. **The language switch is dead as shipped:** aria-pressed never changes. Same root cause as #1.

**Major**

4. **The station value is invisible.**
   - Where: `.st-row .bar b{background:var(--bg)}` (l.446). For bars over 78% (l.2105), the white text sits on paper.
   - Evidence: 1.04:1 for 474 and 412 (`st-390.jpg`).
   - Fix: also set `v.style.background="transparent"`.
5. **Hero figures overlap at 360–390.** `.fig .s .nw{white-space:nowrap}` (l.216) pushes the low range (174–280 px) into the high column (from 246 px), and at 360 the last range runs to 390 px (`now-390.jpg`). Fix: at ≤600 px, `.nw{display:block;white-space:normal}`.
6. **The Gulberg row overlaps.** The bar value covers "PM10" when the late time is appended to `.pol` (l.2116; `st-390.jpg`). Fix: show the late time only in `.st-more`, and add an amber dot plus an aria-label suffix.
7. **Phone method steps are mouse/touch-only.** `li` click (l.2863) has tabIndex −1 and no aria-expanded, and `p{display:none}` (l.742). Fix: a `<button aria-expanded aria-controls>` in each `h3`.
8. **400% zoom (320×180): the header overlaps the content.**
   - The header wraps to 3 rows (about 142 px) inside a 96 px box. The nav row has no background and sits over the text, and the header covers 53% of the viewport (`hdr-320-scrolled.jpg`). This fails 1.4.10 and 2.4.11.
   - Fix: `@media (max-height:500px){header.top{position:static}}`, and `.top-in{height:auto}`.
9. **Ask does not answer the real question.**
   - Lead with a verdict from the advisory: "Children should stay indoors tomorrow morning (about 363, Very unhealthy)". Put the statistics on line 2.
   - Add intents: `explain` (mean/matlab), `compare` (name the non-stations), and a future `trend` ("Airlume forecasts 24 h; next 24 h 321 → 235 at 15:00").
   - Add elderly, grandmother, buzurg and ammi to `health`.
   - Use a school window of 07–14 h.
   - For fallback and typos, show "I read this as: city AQI now" with 3 chips.
   - On an empty submit, set aria-invalid and show the hint.
10. **Focus is lost after Ask.** `btn.disabled=true` (l.2047) drops focus to `<body>`; I verified this with Enter on `#ask-go`. "Show on the chart" scrolls away but leaves focus on the off-screen link. Fix:
    - Use `aria-disabled` in place of `disabled`.
    - Focus the target, with `tabindex=-1` on it.
11. **Live regions are too chatty.** The whole `#answer` article (567 characters, including "How this was read") is aria-live. `#fc-live` fires on every mouse move (12 of 12). A language switch fires 3 regions at once. Fix: make only `#a-main` live, update `#fc-live` only from the keyboard, and keep the regions quiet in `setLang`.
12. **Heat-map cells are 30×16 px on touch** (192 cells; 2.5.8 needs 24 px). Fix: 38×24 px cells on phones.
13. **The `#deckgl-overlay` canvas** is an unnamed tab stop. Fix: `tabindex=-1` (the list is the equivalent), or an aria-label.

**Minor**

14. Language marking:
    - Roman Urdu answers and chips in the EN UI have no `lang="ur-Latn"` (3.1.2).
    - In the UR UI, band chips, "range", stale English answers and the band words in station rows stay English.
    - The html lang does switch correctly.
15. Scorecard `.sc-c .df` is 11 px on phones (l.579); the rules minimum is 13 px.
16. "Hazardous, 1 hours this week" (l.2611) is wrongly pluralised.
17. There are 90 tab stops at 1440, including 26 for the strip and 13 for the scorecard. Fix: give the strip a roving tabindex, as the heat map has.
18. UR at 360 is 8,973 px, 27 px under the limit. Accuracy alone is 1,880 px at 360. Fix: put the calibration chart in `<details>` on phones (saves about 450 px).
19. Text spacing (1.4.12): "Punjab University" is clipped at 1440 (161/146). Fix: let `.st-row .nm` wrap.
20. `aria-label` on the plain `div#now-num` is ignored. Fix: use role="img" or an sr-only span.
21. Station times of 21:00 are later than the city "now" (19:00), and the answer says "at 21:00 PKT" with no note.

**Passed:**
- The skip link.
- A visible 2 px teal focus ring everywhere, and the two-tone ring on heat-map cells.
- Heat-map grid semantics: role=grid, scoped `th`, roving tabindex, arrows plus Home and End.
- Chart arrow keys with a live readout, and chart aria summaries.
- Station `aria-expanded`, landmarks and the heading outline.
- Text contrast ≥ 4.5:1 in both themes (except #4). White on Very unhealthy is 6.27:1.
- Other touch targets ≥ 44 px.
- No horizontal overflow at 360/390/768, 200% zoom or with text spacing.
- Reduced motion: 0 animations, opacity 1.

## (c) Top 5 changes

1. Null-safe `band()`, listeners bound first, a try/catch per render, and a no-GET form (#1–3). This alone takes the site from about 3 to about 6.
2. Ask: verdict-first answers, plus explain, compare, future-trend and elderly intents, and visible "read as" feedback (#9).
3. Fix the phone overlaps: station value, hero ranges, Gulberg row (#4–6).
4. Keyboard and screen reader:
   - buttons for the method steps;
   - `aria-disabled` on Ask;
   - only `#a-main` live;
   - canvas out of the tab order (#7, #10, #11, #13).
5. Phone task speed:
   - Add a hero line under the scale bar: "Tonight about 358 · Tomorrow 06–09 about 363 · Worst now GT Road 474". Tasks 2 and 4 then take 0 scrolls.
   - Unstick the header on short viewports (#8).
