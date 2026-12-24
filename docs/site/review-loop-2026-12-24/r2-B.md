# r2 lens B: UX, accessibility (WCAG 2.2 AA), mobile

Scripts and JSON: `/home/claude/loop/work-B/r2/`. Screenshots: `/home/claude/loop/shots-r2-B/`. Fonts were blocked, so the type is a system fallback. No page errors.

## (a) Scores (given before reading r1-B)

| # | Category | Score | Why |
|---|---|---|---|
| 1 | Visual design | 8 | Clear hero hierarchy. The fallback "Try:" buttons have no styles, and health answers run 805–892 px at 390 |
| 2 | Motion | 7 | Not my depth: I checked only reduced motion (0 running animations, nothing hidden) and press states |
| 3 | Data visualisation | 8 | Good svg summaries; scorecard states are clear in both themes; the week cells are tiny on phones |
| 4 | UX and task flow | 8 | 4 of 5 tasks answered in the first screen; the Ask box is robust; one example chip gives the wrong answer |
| 5 | Accessibility | 7 | Strong base, all text ≥ 4.79:1. But the canvas has no focus ring, a status line repeats every minute, and one Show link loses focus |
| 6 | Mobile | 8 | No overflow; 8,492–8,889 px long; targets ≥ 44 px except the grid; a hero range overflows at 360 |
| 7 | Content and honesty | 9 | Verdict first; the 80% range's Hazardous edge is stated; stale and no-reading stations are named |
| 8 | Performance and polish | 8 | A clean Retry panel; a few unstyled or untranslated corners |
| | **Mean 1–8** | **7.9** | |
| 9 | Overall | **7.5** | Near IQAir on resident tasks; the keyboard and screen-reader edges hold it back |

**Tasks:**

| Task | 390 touch (EN and UR) | 360 | 1440 |
|---|---|---|---|
| Safe now? | 0 scrolls | 0 | 0 |
| Tonight and tomorrow | 0 (`#hero-next` at y 450) | 0 | 0 |
| Child or elderly | 0 scrolls; 1 tap for "2 more" | 1 short scroll | 0 |
| Worst area | 0 (hero "Worst now"); full list 4.0 screens, or 1 chip | 4.5 screens | 0 |
| Trust | 1 nav tap or 5.6 screens; in UR at 360 the nav item is clipped | 6.4 screens | 1 click |

**Ask box (same in the EN and UR UIs):**
- **Good:**
  - Kids to school: 07–14, 345, "Stay indoors".
  - Aaj raat walk: answered in Roman Urdu.
  - Gulberg vs Township: Gulberg marked stale; Township named as not a station.
  - 321 mean: band and range.
  - Better this week: "forecasts only 24 h".
  - Grandmother: the elderly advisory.
  - Gulberg abhi: labelled stale.
  - Empty submit: aria-invalid, the hint, focus on the input.
  - 300 characters: cut to 200 and answered.
  - `<img onerror>`: shown as text, with no dialog.
- **Weak:** Safari Park gets "no reading" and no next step.
- **Wrong:** the typo question (defect 3).

## (b) Ranked defects

**Blocker**

1. **The canvas is a tab stop with no visible focus and no name** (2.4.7, 4.1.2).
   - Where: `#deckgl-overlay`. l.2759 sets `tabIndex=-1`, but deck.gl puts back `tabindex="0"`, and its inline `outline:none` beats l.427.
   - Evidence: `keys.json` (stop 18), `focus-canvas.jpg`.
   - Fix: pass `controller:{…, keyboard:false}` and set `tabIndex=-1` in `onLoad`. Or keep it focusable, with `aria-label` (how to pan, rotate and zoom), `role="application"`, and `#map3d canvas:focus-visible{outline:2px solid var(--accent)!important}`.

**Major**

2. **The EN chip "Highest this week?" answers "Airlume forecasts only the next 24 hours…".**
   - Where: the trend regex (l.2076) matches "this week" (`chips.json`).
   - Fix: test `/(highest|peak|max|lowest|worst|best)\b.*\b(week|hafte)/` first and set intent `week`.
3. **A station plus a time gets a stale past reading.**
   - Evidence: "wat wil aqi be tmrow mornin in gulbrg" gets Gulberg's reading from yesterday 21:00. Then "I read this as … (tomorrow morning)" contradicts it.
   - Where: l.2084 runs before the forecast test.
   - Fix: if `st && (win||day||lead!=null)`, set intent `forecast`. Give the city window, then add "Gulberg III's last reading is from yesterday 21:00."
4. **"Show the scores" loses focus on phones.**
   - What happens: `.sc-detail:not(.shown){display:none}` (l.728), so `focusTo` fails. Focus stays on `#a-show`, 1,790 px above the viewport (`keys.json`).
   - Fix: set `state.scTapped=true` before `selectScore` (l.2325).
5. **`#fresh` (role=status) is rewritten every 60 s with the same text** (l.1403, l.3550; `sr.json` `live_60s_idle`), so screen readers repeat "Updated 2 h ago". Fix: `if (pill.textContent!==txt) pill.textContent=txt`.
6. **Heat-map cells are 30×16 px on touch, with no equivalent control** (2.5.8; 192 cells).
   - Fix: 24 px rows under `(pointer:coarse)` (+64 px; UR at 360 has 111 px spare).
   - Or add an "All 7 days as a table" `<details>`.
7. **`.a-read` buttons have no styles** (l.2388): browser-default 2 px outset, 32 px tall (`focus-aread.jpg`).
   - Fix: give `.a-read` `display:flex; flex-wrap:wrap; gap:8px; margin-top:12px`.
   - Give `.a-read button` the `.chips button` rules, including 44 px on coarse pointers.

**Minor**

8. Enter keeps focus in the input, so the phone keyboard covers the answer (`#a-main` at y 572 of 844). Fix: on coarse pointers, `blur()`, then scroll `#answer` into view with `scroll-margin-top` set to the header height.
9. At 360, `.fig .s` "range 173–304" is 96 px in a 90 px column. At 320 the two ranges touch (`figs-360-en.jpg`, `z400-montage.jpg`). Fix: `.fig .s .nw{white-space:normal}`.
10. Language:
    - `#a-q.lang=""` for English questions (l.2377) means "unknown". Use `"en"`.
    - The source line and band names inside `ur-Latn` blocks need `lang="en"`.
    - These `aria-label`s stay English: "Forecast hour by hour", "City AQI", "Flat map".
    - The Retry text stays English after switching to UR (l.3435).
11. On desktop, the method step buttons have `tabIndex=-1` but still say `aria-expanded="true"` and do nothing (l.3322). Fix: plain `h3` above 600 px.
12. The focused heat-map cell has the same ring as the latest-hour cell (`focus-week.jpg`). Fix: give the latest-hour marker a 2 px inset ink ring.
13. Live regions fill at load (8–9 mutations). Fix: add `aria-live` after the first render.
14. The Safari Park answer has no next step. Fix: add the nearest current station, or the city figure.
15. No trust cue in the hero. Fix: "1 h ahead: 10 points less error than the portal on 15 test days · How we test" (task 5 then takes 0 scrolls).
16. UR at 360 is 8,889 px, 111 px under the cap. Any addition needs a cut. Fix: collapse the health answers to 2 lines plus "More advice".

**Passed:**
- The skip link, landmarks and headings.
- The strip's roving tabindex: 1 stop; arrows, Home and End; Tab leaves.
- Chart keys with a readout; 0 announcements on a mouse sweep.
- Phone method buttons: Enter and Space toggle, and aria-expanded syncs.
- Show links focus their targets (except #4).
- Contrast ≥ 4.79:1 in both themes, including suggestive cells, stale and no-reading rows, and the Retry panel.
- No clipping with text spacing; no overflow at 200% or 400%.
- Reduced motion.

## (c) Top 5 changes

1. Canvas out of the tab order, or named with an `!important` focus ring (#1).
2. Reader fixes: the week superlative, and station plus time going to the city forecast (#2, #3). Add a test per chip.
3. Phone focus: Show the scores, blur on Enter, and quiet `#fresh` (#4, #5, #8).
4. Targets: 24 px heat-map rows or a table equivalent, and styled "Try" chips (#6, #7).
5. A hero trust line, the 360 range wrap, and translated lang and aria-labels (#9, #10, #15).

## (e) r1 defects re-checked

| r1 # | Status | Evidence |
|---|---|---|
| 1 Null crash | Fixed | "No reading" row; no pageerror |
| 2 Question in the URL | Fixed | URL unchanged after a tap and after Enter |
| 3 Language switch | Fixed | aria-pressed and html lang toggle |
| 4 Invisible value | Fixed | No text under 4.79:1 |
| 5 Hero overlap | Partly | Fine at 390; 6 px overflow at 360 (#9) |
| 6 Gulberg row | Fixed | Name ends at x 144, bar at 152; amber dot; "not current" in the label |
| 7 Method steps | Fixed on phones | Desktop leftover (#11) |
| 8 400% header | Fixed | `position:static`, 143 px |
| 9 Ask quality | Mostly fixed | Verdict first and new intents. The typo forecast is still misrouted (#3) |
| 10 Focus after Ask | Partly | Except the scores on phones (#4) |
| 11 Chatty live regions | Partly | Only `#a-main`; quiet on sweep and language switch. New: `#fresh` (#5) |
| 12 30×16 cells | Not fixed | #6 |
| 13 Canvas tab stop | Not fixed (worse) | Now with no focus ring either (#1) |
| 14 Language marking | Partly | Chips and answers are marked `ur-Latn`; gaps remain (#10) |
| 15 11 px scorecard | Fixed | 13 px |
| 16 "1 hours" | Fixed | "1 hour" |
| 17 90 tab stops | Partly | 74; the scorecard is still 13 stops |
| 18 UR 360 length | Fixed | 8,889 px |
| 19 Spacing clip | Fixed | 0 clipped |
| 20 now-num label | Fixed | sr-only span |
| 21 Late station time | Fixed by design | `abs(Δt) > 3 h` counts as stale; not confirmable on today's data |
