# Airlume website: independent review brief (shared by every reviewer)

You are an independent, demanding reviewer. You did not build this site. Rate it honestly. A 9 or 10 means it would stand beside the best public data sites (FT, NYT graphics desk, Apple product pages, Our World in Data, Windy, IQAir) in its category. Never inflate a score to be kind: the owner wants it to become the best, and only true scores help.

## What the site is
- **Purpose:** a single-page site, "Airlume". It forecasts the Lahore city AQI published by the Punjab EPA portal.
- **Readers:** ordinary Lahore residents (English or Roman Urdu), plus the FYP supervisor and examiners.
- **Sections:**
  - hero (current AQI and health advice);
  - 24-hour forecast chart with an 80% range;
  - Ask box (rule-based question reader, plus a 3D station view, deck.gl);
  - 7-day hour-by-hour heat map;
  - accuracy (scorecard, dot-and-whisker, calibration);
  - method and limits;
  - checks band;
  - footer.
- **Files:** `/home/claude/site/v3/index.html` (one self-contained file), `copy.json` (English and Roman Urdu text), `site-data.json` (all numbers).
- **Reference documents:**
  - Earlier review: `/home/claude/review/REVIEW.md`.
  - Spec: `/home/claude/site/SPEC.md`.
  - Hosting rules: `/home/claude/site/RULES.md`. Binding; in particular, everything must be readable at load (no opacity-0 scroll reveal) and the claude:search meta must exist.

## Rules
- **DO NOT EDIT anything under `/home/claude/site/`.** Work in `/home/claude/loop/work-<your-lens>/` (scripts) and `/home/claude/loop/shots-<round>-<your-lens>/` (screenshots, JPEG quality 70; keep each under about 1600 px tall by cropping to sections).
- **Serve the site:**
  - `python3 -m http.server <port> -d /home/claude/site/v3`. Port: lens A 8801, B 8802, C 8803.
  - Stop your server when done.
- **Playwright** (Python, system Chrome):
  - Use `channel="chrome"` with args `["--use-angle=swiftshader","--enable-unsafe-swiftshader","--ignore-gpu-blocklist"]`.
  - deck.gl loads from `https://cdn.jsdelivr.net/npm/deck.gl@9.4.1/dist.min.js`, with an SRI hash. Route that URL to `/tmp/dk/package/dist.min.js` with headers `access-control-allow-origin: *` and `content-type: application/javascript`.
  - Abort fonts.googleapis.com and fonts.gstatic.com; they cannot load here. Archivo then falls back to a system font, so judge type as rendered but note that Archivo is intended.
  - `window.claude.sample` is absent here, so the Ask box uses its rule-based reader. That is expected.
  - **The data is live from 23 Dec 2026 19:00 PKT:** the city AQI is 321, "Very unhealthy".
  - Frame recording, if you need it: use `page.screenshot` in a loop, or CDP `Page.startScreencast`. Keep it cheap; 2 CPU cores, no GPU.
- **Test widths and themes:**
  - Widths 360, 390, 768 and 1440 px.
  - Light and dark themes: emulate `prefers-color-scheme`, and also set `document.documentElement.dataset.theme='dark'|'light'` if the page reads it.
  - English and Roman Urdu (the language switch).
  - Touch emulation (`has_touch`, `is_mobile`) at the phone widths.
  - `prefers-reduced-motion: reduce`.
- **Project rules the site must keep (flag any breach as a blocker):**
  - Never call the project a "digital twin".
  - The formal project title is "An Intelligent 3D Air Quality Monitoring and Prediction System with a Conversational AI Interface". It should appear somewhere sensible, for example the footer.
  - Numbers come only from site-data.json; the answer text is written by code.
  - The test days are "days on which no candidate was scored or chosen", never "unseen".
  - No "first chatbot" claim.
  - The 24 h gains are "suggestive, not settled". Only the 1 h win over the portal is clear.
  - It is not medical advice; health advice is the Punjab portal's.
  - Phone page length at 360 and 390 must stay ≤ 9,000 px in both languages.
  - No horizontal overflow. No console errors.
  - Contrast ≥ 4.5:1 for text, and ≥ 3:1 for chart marks and UI parts.
  - Visible focus on every control.
  - Under reduced motion: no motion, all content visible.

## Score these 9 categories, 1 to 10, each with one line of justification
1. Visual design and hierarchy
2. Motion, transitions and hover/press feedback. Are they present where they help, purposeful, smooth (no jank, ideally 60 fps, compositor-only properties), consistent in timing and easing, and respectful of reduced motion? The owner explicitly asked for more transitions, animations and hover states "where needed".
3. Data visualisation quality: the heat map, forecast chart, scale bar, scorecard, dot-and-whisker, calibration chart and 3D view.
4. UX and task flow. A resident's top tasks: Is it safe right now? What will it be tonight and tomorrow morning? What should my child or my elderly parent do? Which area is worst? Can I trust this forecast?
5. Accessibility (WCAG 2.2 AA)
6. Mobile and responsive
7. Content clarity and honesty
8. Performance and polish: load, layout shift, long tasks, scroll smoothness, memory, loading and empty states, error fallbacks.
9. Overall impression against best-in-class

## Output
Write `/home/claude/loop/<round>-<lens>.md` (e.g. `r1-A.md`) with:
- **(a)** The scores table, with an overall score that is the mean of 1 to 8, plus your score for item 9.
- **(b)** A ranked defect list. For each defect give:
  - severity: blocker, major or minor;
  - where: a CSS selector or element id, and an index.html line number if you can;
  - evidence: a measurement or screenshot path;
  - a concrete, implementable fix (exact values where possible).
- **(c)** The top 5 changes that would raise the score most.
- **(d)** Lens A only: a concrete motion and hover spec table. Columns: element/selector, trigger, property, from, to, duration, easing, reduced-motion behaviour.

Return the same content as your final message, in under 1,400 words.
