# Airlume forecast website: brief for every agent

## What it is
A public-facing website for **Airlume's own Lahore air-quality forecast** (a Final Year Project at UMT, BS Data Science; team Aftab Ahmad, Kiran Saif, Tehreem Fatima; supervisor Dr Rimsha Anam). It shows the current Lahore city AQI, Airlume's next-24-hour forecast with an 80% range beside the Punjab portal's and CAMS's forecasts, the last 7 days, the 11 Lahore stations, and **how good the forecast measurably is**, honestly. One self-contained page plus `site-data.json` beside it.

## Hard rules (do not break)
- **Every number comes from `site-data.json`.** Never type a figure into the page that is not in that file; the page computes only layout, labels and simple derived values (max/min of arrays, time formatting). If a number you want is not in the JSON, leave it out.
- **Never claim more than the data says.** A "win" is only where the 95% interval (`lo`,`hi`) is entirely below zero. Intervals that include zero are "about the same / not measurably different". The 80% range under-covered on recent days (67 to 82%, 12 h below 70%); say so beside the range.
- Honest notes that MUST appear somewhere visible: one city, one smog season (Oct to Dec 2026), 15 to 16 unseen test days; at 24 h a simple daily-profile baseline (`diurnal_blend`, holdout MAE 50.2) did about as well as our model (51.2); our model at 1 to 8 h uses the portal's own published forecast as one input; the portal caps AQI at 500; the forecast is of the portal's published city AQI; not medical advice.
- Data source: Punjab EPA portal (aqi.punjab.gov.pk) for observations and its forecast; CAMS via Open-Meteo; weather forecast via Open-Meteo Previous Runs API (CC BY 4.0). Credit them in the footer. Redistribution permission from EPA Punjab is still being asked; footer line: "Observations are EPA Punjab's published figures, shown for research; permission to redistribute the raw data has been requested."
- No invented testimonials, users, partners or results. No street map invented: stations are drawn as dots positioned by their lat/lon only, labelled with their names.
- Times are Pakistan time (PKT). JSON times are already PKT local strings "YYYY-MM-DDTHH:MM" — parse them as local, do not convert.

## Data file `site-data.json` (keys)
- `generated`, `city`
- `now`: `aqi`, `at`, `band`, `yesterday` (same hour 24 h earlier)
- `history`: [[time, aqi]] last 72 h observed (portal city AQI)
- `forecast`: `model` ("gbm_met_src"), `caption`, `headline` (code-written sentences, can be shown as-is), `points`: [{t, aqi, lo, hi, lead}] next 24 h; lo/hi = 80% range (hi clipped at 500)
- `others.portal` / `others.cams`: {issued, points:[[t,aqi]]} latest published forecasts (CAMS is biased about 57 points low against ground stations; label it "CAMS model")
- `week`: {cells:[[t,aqi]] last 7 days hourly, max:[t,aqi], min:[t,aqi]}
- `stations`: [{id,name,lat,lon,aqi,at,pm25,pm10,dominant}] 11 Lahore stations, latest reading (some may be older than the city figure: show their own time)
- `scores`: `dev_days`, `holdout_days`, `holdout_from`, `chosen`, `dev_mean_mae`, `holdout_mae` / `dev_mae` {lead:{n,days,<model>:MAE}}, `vs_old` / `vs_persistence` / `vs_portal` [{lead, model, diff, lo, hi, mae, base_mae|portal_mae}], `range80` [{period:"dev"|"holdout", lead, coverage, lo, hi, width}]
- `reconstruction`: Airlume also reproduces the portal's AQI exactly: `w1_exact_pct` 99.74 [`w1_ci95`] on `w1_rows` station-hours; city index `city_exact` of `city_hours` hours exact; `capped_hours_pct` of city-hours average in a station capped at 500.

Model names for people: `gbm_met_src` = "Airlume forecast (weather-aware)"; `gbm` = "Airlume forecast, 3 Dec version (no weather)"; `persistence` = "Repeat the last reading"; `yesterday` = "Same hour yesterday"; portal = "Punjab portal forecast".

## AQI bands (Punjab portal scale, as in Airlume's code; label and colour data with these only)
| range | label | colour |
|---|---|---|
| 0-50 | Good | #7FB069 |
| 51-100 | Satisfactory | #C7D66D |
| 101-150 | Moderate | #E8A33D |
| 151-200 | Unhealthy for sensitive groups | #EE9D52 |
| 201-300 | Unhealthy | #E0736A |
| 301-400 | Very unhealthy | #C98FDB |
| 401-500 | Hazardous | #8B3A62 |
Values of 500 are the portal's cap ("500 or more"). `now.band` already uses this table.

## Design direction (decided; builder follows it)
- Subject: Lahore winter smog. The page's picture is the **forecast itself**: one wide chart, last 24 h solid + next 24 h dashed with the 80% range drawn as a soft haze band, the portal and CAMS as thin labelled lines, a "now" marker. Behind the chart's top edge, a flat silhouette skyline of Lahore (Minar-e-Pakistan spire, Badshahi Mosque domes and minarets, low city blocks) whose haze (opacity of a smog-coloured overlay) is set from `now.aqi`. Few confident shapes, no detail clutter.
- Colour: ground white (light) / deep smog brown-black #17130f (dark). Dominant flat field: smog yellow #f1cf5a for the hero band and the navigation strip in light theme; support: soot ink #1d1a16; sharp accent: hazardous maroon #7e0023 for the one thing that matters in each section (the "now" number, a win). Dark theme: same idea at night (hero field #2a2415 with yellow #f1cf5a accents on text sparingly). Not cream+serif+rust, not navy/black+amber.
- Type: "Archivo" 800 for titles (Google Fonts), "Archivo" 400/500 body; one Urdu line "لاہور کی ہوا" in "Noto Nastaliq Urdu" next to the wordmark (that is the only Urdu). Titles 32-52 px, body 16-17 px.
- Sections, in order: nav strip (wordmark "Airlume" + links Now · Next 24 hours · This week · Stations · How good is it · Method) → hero (finding as title, e.g. "Lahore is at 250 now; Airlume expects …" computed from data, key figures row, the big chart) → This week (7x24 grid, local days as rows, hours as columns, band colours, empty cells dashed, max/min called out) → Stations (positioned dots sized/coloured by AQI with names, plus a compact table) → How good is it (error bars by lead with 95% whiskers: vs portal at 1/3/6 h, vs repeat-last-reading and vs old model at 1/3/6/12/24 h; and range coverage bars against the 80% target line; plain sentences above each, code-written from the numbers) → Method (5 steps as a horizontal sequence: collect → weather forecast made 2 days before → model fitted on past only → chosen on 30 Oct–2 Dec, tested once on 3–17 Dec → 80% range; then "What we do not claim" list) → also "Airlume checks the portal's own numbers" small band with the reconstruction figures → footer (sources, team, UMT, updated time, not medical advice).
- Interactions: hover/tap on the main chart shows the hour's values (ours, range, portal, CAMS, observed); toggles for the portal and CAMS lines; a lead selector (1/3/6/12/24 h) in "How good is it" that updates a big sentence; keyboard reachable; works at 360 px, 720 px and 1280 px; light, dark and no-theme all readable; prefers-reduced-motion respected.
- Copy: `copy.json` (written in parallel by the copy agent) holds headings, short paragraphs and the Method/limits text, in English with an optional Roman Urdu version of headings and the hero sentence template (a small "EN | Roman Urdu" switch in the nav toggles headings only). If `copy.json` is missing or incomplete, write plain English.

## Files
- Work in `/home/claude/site/`. Page: `index.html` (one file: inline CSS and JS, fonts via Google Fonts, no other libraries unless necessary; no build step). It loads `./site-data.json` and `./copy.json` with fetch (relative path), and shows a short loading line until they arrive.
- Read the artifact rules in `/home/claude/site/RULES.md` before writing.
