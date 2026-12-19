# Airlume website: competitive design research

Written 18 Dec 2026 from pages read with a web fetcher. I did not open any site in a real browser, so I could not see JavaScript-rendered visuals. Where a page did not describe something, I say so and mark it **[not verified]**. Constraints from `BRIEF.md` and `RULES.md` are applied: the band colours are data only, everything is readable at load with no scroll-reveal, motion is off under reduced motion, and the page must work at 360 px.

---

## 0. One finding first: the band palette is part of why the heatmap looks weak

I measured the seven band colours in `BRIEF.md` (CIELAB, computed locally):

| band | hex | L* | ΔE to previous band | contrast vs black / white |
|---|---|---|---|---|
| Good | #7FB069 | 67.0 | – | 8.3 / 2.5 |
| Satisfactory | #C7D66D | 82.6 | 25.9 | 13.3 / 1.6 |
| Moderate | #E8A33D | 72.0 | 39.8 | 9.7 / 2.2 |
| Unhealthy for sensitive groups | #EE9D52 | 71.5 | **11.9** | 9.6 / 2.2 |
| Unhealthy | #E0736A | 60.9 | 33.5 | 6.8 / 3.1 |
| Very unhealthy | #C98FDB | **67.4 (lighter than Unhealthy)** | 55.5 | 8.4 / 2.5 |
| Hazardous | #8B3A62 | 36.7 | 38.9 | 2.9 / 7.3 |

- Moderate and USG have the same lightness and a ΔE of about 12. In 12 to 40 px cells they read as one colour.
- Lightness goes down and then back up at Very unhealthy, so worse air does not always look darker.
- Lahore's smog-season week will sit mostly in the 150 to 400 range, which is where these problems are.

The colours must stay, so the design has to add support: values on demand, highlighting by band from the legend, a count of hours per band, and outlines for extremes (section 7). Dark ink text passes on every band except Hazardous. Use white text on Hazardous (7.3:1). I flag the palette for the team, but it is not mine to change.

---

## 1. Air-quality products

**1a. IQAir city page: a number-first hero, then hourly, then daily, then rankings.** Source: https://www.iqair.com/pakistan/punjab/lahore.
- The hero shows "174 US AQI · Unhealthy" with a face icon, the main pollutant and its concentration (PM2.5 88 µg/m³), the time, and the line "57 stations from 31 contributors".
- Next comes a wide horizontal hourly strip that starts at "Now", with day names at midnight columns. After that: a 3d/7d daily list, a pollutant list, health actions, and a ranked list of the most polluted stations.
- The page repeats whole blocks and promotes products. That is the clutter to avoid.
- Why it works: the reader gets the answer, then its reliability (how many stations), then what happens next.
- **Airlume:** in the hero, give the number, band, time, station count and dominant pollutant on one line, and nothing else above the chart.

**1b. Punjab portal: a "same hour yesterday" comparison, a 7×24 grid and a town ranking.** Sources: https://aqi.punjab.gov.pk/ (stored copy; the forecast, heatmap and wind map had not loaded) and https://minutemirror.com.pk/punjabs-air-quality-dashboard-shows-inconsistent-readings-incomplete-data-667768/.
- The portal shows "same hour yesterday 114". It has a 7-day by 24-hour heatmap and a town-wise table with a pollutant column for each station.
- Press criticism: AQI capped at 500 "hides how severe pollution is", units missing, stale stations, and the 24-hour trend removed.
- **Airlume:** keep "same hour yesterday". Go further than the portal on transparency: mark capped 500 cells, give units, show each station's own reading time, and say what was missing.

**1c. PurpleAir map: a value inside the marker, grey for offline, and a settings readout.** Source: https://community.purpleair.com/t/purpleair-map-guide/90.
- Markers are round dots with the value inside. Text is black or white for contrast only.
- A black outline means indoor. Grey means offline. Transparency means the sensor's two channels disagree.
- A settings box at the top left always shows the layer and averaging period.
- Hovering a legend breakpoint describes that range, and a "Gradient Colors" option switches stepped colour to continuous.
- Why it works: the marker carries status (fresh, stale, uncertain) without extra icons.
- **Airlume:** show each station's value inside its marker. A reading older than the city figure gets a dashed outline plus its own time. Hovering a legend band highlights matching cells and stations.

**1d. AirNow Fire and Smoke map: monitor type shown by shape and size, and a trend circle.** Sources: https://www.airnow.gov/fasm-v4/how-to-use and https://www.esri.com/about/newsroom/blog/new-air-pollution-map-combines-science-crowdsourcing.
- v4 uses circles of different sizes: permanent monitors are large and numbered, temporary monitors are medium with a "T", and sensors are small and unlabelled. An earlier version used circles, triangles and squares.
- The detail panel shows the current AQI, actions, today's history and a circle saying whether the air is stable, improving or worsening.
- It has a ColorVision Assist mode for colour-blind readers.
- **Airlume:** in the station card, put a small improving, stable or worsening marker computed from the last readings (only if they are in the JSON). Let size or emphasis carry trust, not just colour.

**1e. AirNow home: a dial and "Today / Tomorrow" slots.** Source: https://www.airnow.gov/. The page shows an arched gauge with six labelled bands, then two forecast slots. The dial itself is an image, so its visual details are **[not verified]**.
- **Airlume:** skip the dial, because it shows one number with no range. The "Now, Next 24 h peak" pair is the useful idea.

**1f. Apple Weather, Plume Labs, Ambee, Google/BreezoMeter.** The visual specifics of their air-quality modules are **[not verified]**: the pages I could reach only list features.
- Apple's 10-day range bar is verified (https://www.macrumors.com/how-to/iphone-weather-app-bar/). Each day's bar spans the expected range, and a white dot marks the current value on today's bar.
- A detailed critique (https://leancrew.com/all-this/2024/06/the-unbearable-sorrow-of-apple-weather/) found that bar origins, colours and alignment do not line up across rows and break at larger text sizes.
- **Airlume:** use Apple's "range bar with a now-dot" idea in the hero on one fixed 0 to 500 scale, and pin it to a true scale (avoid Apple's alignment bugs).

---

## 2. Forecast and uncertainty presentation

**2a. Bank of England fan chart: bands described as "out of 100 occasions".** Source: https://www.bankofengland.co.uk/inflation-report/2018/november-2018/prospects-for-inflation.
- The darkest central band holds the outturn "on 30 of 100 occasions". Each lighter pair adds 30 more, so 90 in 100 fall inside the fan.
- A light grey background covers the forecast period, and a dashed line separates past from future.
- The pre-1996 version used one shaded band built from past average absolute errors (https://www.bankofengland.co.uk/quarterly-bulletin/1998/q1/the-inflation-report-projections-understanding-the-fan-chart).
- **Airlume:** describe the 80% band as "in 8 of 10 hours like this, the reading landed inside". Put a faint background behind the future half and a "now" divider.

**2b. ECMWF ENS meteograms: one shape for each percentile tier.** Source: https://confluence.ecmwf.int/spaces/FUG/pages/673551076/Section+8.1.4+Meteograms.
- The median is a short line, 25 to 75% a wide box, and 10 to 90% a narrower box. The control forecast is a solid line on top.
- ECMWF warns that boxes can hide two-way splits and that you should check verification for bias.
- **Airlume:** show one band (80%) plus the median line. Do not add a 50% band; one tier is legible at 360 px.

**2c. Evidence on public understanding.**
- Source: https://gc.copernicus.org/articles/2/101/2019/.
  - People given probability information decided better than people given only a single value.
  - A fan with two bands confused people on some questions. The authors preferred a single 90% band ("Line 90").
  - Verbal labels like "low chance" were ambiguous.
- Source: Padilla, Powell, Kay & Hullman 2021, https://pmc.ncbi.nlm.nih.gov/articles/PMC7868089.
  - Quantile dotplots and frequency framing ("1 of 20 dots") beat interval plots.
  - Plain intervals led to errors.
  - The authors recommend pairing a qualitative statement of confidence with the numbers.
- Source: ONS (https://service-manual.ons.gov.uk/data-visualisation/guidance/showing-uncertainty-in-charts).
  - A shaded band is the clearest choice for lines.
  - Use dot-with-range rather than error bars on bars.
  - Write "we are 95% sure it falls in this range" rather than "confidence interval".
- **Airlume:** use one band, label it in frequency words, add an honest qualitative line ("recently the band held 7 to 8 of 10 hours, a little narrow"), and keep the jargon in Method.

**2d. Fathom's weather graph: trim the variables and add a time bar.** Source: https://www.fathom.info/notebook/6218/.
- A 24-hour graph starts at the current time. A time bar marks days and sunrise and sunset.
- The designer rejected value callouts at every local min and max as "too cluttered".
- **Airlume:** label only now, the forecast peak and the forecast low. Put a day/night tick strip on the x-axis, showing night hours with a slightly darker tint, since smog peaks at night.

**2e. Windy.** I could not verify how it compares models; the community threads I read only request a graphical comparison (https://community.windy.com/topic/39599/graphical-models-comparison). **[not verified]**

---

## 3. Data storytelling and dashboards

**3a. The Times (London) clean-air campaign: one pollution measure and one palette across every chart, and no green.** Source: https://medium.com/digital-times/how-we-used-interactives-to-bring-the-times-clean-air-campaign-to-life-f2f9780eb595.
- The team used only red and yellow, because green implies clean air, and blue for levels below the WHO limit.
- The same colours ran across both charts, the map and the table, "so readers could use colour as a shortcut".
- Readers got a personal comparison with their own postcode.
- **Airlume:** band colours mean the same thing in the hero chip, the heatmap, the station markers and the table, and nowhere else. Keep the UI chrome in ink and smog-yellow.

**3b. NYT "most polluted air vs your city": calibrate the reader with a baseline first.** Sources: https://flowingdata.com/2019/12/04/compare-your-citys-air-pollution-to-the-rest-of-the-world/ and https://awards.journalists.org/entries/see-how-the-worlds-most-polluted-air-compares-with-your-citys/.
- Particle density starts at the EPA "good" level, then rises to the reader's local peak, then to the world's worst. The team chose motion that "still reads as a data visualization".
- **Airlume:** frame "now" against a fixed reference, such as "same hour yesterday" and the week's low. Do not use looping particles (see the motion rules).

**3c. NYT weather and smoke desk (John Keefe): answer "is it clearing or coming?" with forecast-hours maps and comparisons to normal.** Source: https://www.storybench.org/?p=17944. The team chose ground-level smoke because "that is what New Yorkers experienced".
- **Airlume:** the headline sentence should answer "will it get better or worse tonight", and it is already code-written.

**3d. Our World in Data grapher: chart, map and table views, controls placed for their view, prominent sources.** Source: https://ourworldindata.org/redesigning-our-interactive-data-visualizations.
- View buttons sit at the top left and view-specific controls at the top right. Tables re-sort on click. Sources appear in a "Learn more about this data" overlay.
- **Airlume:** each chart gets a "Show as table" switch and a source line under it.

**3e. Reuters "Palette of Pollution" (Delhi): hourly readings coloured by category, with weather drivers.** Source: https://informationisbeautifulawards.com/showcase/3967-palette-of-pollution. A related piece counted hours by health category (https://www.datainnovation.org/2019/01/visualizing-how-delhis-air-quality-becomes-hazardous-in-the-winter/). The exact layout is **[not verified]**.
- **Airlume:** above the 7×24 grid, add a one-line stacked bar "hours this week by band", which works as both the legend and a summary.

---

## 4. Calendar and hour heatmaps

**4a. Observable Plot cell mark: thin gaps between cells and gaps for missing data.** Source: https://observablehq.github.io/plot/marks/cell. Every heatmap example uses `inset: 0.5`, about 1 px gaps. The warming-stripes example uses `interval: 1` so missing years show as gaps.
- **Airlume:** use a 2 px gap in the background colour and a 3 px corner radius. A missing hour stays an uncoloured cell with a 1 px dashed ink outline at 35% opacity, plus a "No reading" legend swatch.

**4b. Datawrapper: stepped vs continuous scales, and values in tooltips.** Sources: https://www.datawrapper.de/blog/classed-vs-unclassed-color-scales, https://academy.datawrapper.de/article/308-how-to-create-a-heatmap and https://www.datawrapper.de/blog/heatmaps-for-tables/.
- Use classed (stepped) colour when readers must read which bracket a value is in.
- When values are hidden, turn on "show values in tooltips".
- **Airlume:** stepped band colour is correct here because the bands mean health categories. Add a "Show values" switch that prints numbers in the cells.

**4c. FT Visual Vocabulary: calendar heatmaps show patterns at the cost of precision.** Source: https://github.com/Financial-Times/chart-doctor/blob/main/visual-vocabulary/README.md. The FT lists the calendar heatmap as good for daily or weekly patterns "at the expense of showing precision in quantity".
- **Airlume:** give precision elsewhere. Add a right-hand column with each day's peak (value plus band chip) and outline the week's max and min cells with labels outside the grid.

**4d. GitHub contribution graph accessibility.** Source: https://adrianroselli.com/2018/02/github-contributions-chart.html.
- The original SVG had mouse-only tooltips, tiny hit areas and colour-only meaning.
- Roselli's fixes: a real `<table>` with row and column headers, focusable cells with plain-language labels, a visible focus ring, an optional cell border for 3:1 non-text contrast, and em units.
- GitHub moved to an HTML table with grid roles in 2023, but tooltips still could not be dismissed with Esc.
- **Airlume:** build the grid as a `<table role="grid">`. Use one roving tabindex, arrow keys to move, Esc to close the tooltip, and an `aria-label` such as "Tue 16 Dec, 02:00, AQI 412, Hazardous".

**4e. Making it work at 360 px (my own arithmetic, not from a source).**
- At 360 px there is 328 px of content. Minus a 40 px day label, 24 columns get about 12 px each: fine for colour, too small for 13 px text, and too small to tap.
- Transposing below 600 px gives 7 columns of about 40 px and 24 rows of 20 px (480 px tall). That is tappable and fits three-digit values at 13 px.
- **Airlume:** transpose the grid below 600 px, so days become columns and hours become rows, with labels every 3 hours.

---

## 5. Accuracy and model evaluation

**5a. ECMWF scorecards: one symbol per lead, filled only when the difference is significant.** Source: https://sites.ecmwf.int/ifs/scorecards/scorecards-49r1HRES.html.
- ▲ means better at 95 or 99.7% confidence and ▼ means worse. A light shade means only 50%, and grey means no real difference.
- Blue means better and red means worse. Columns are forecast steps.
- **Airlume:** use a compact matrix. Rows are the comparisons (vs portal, vs repeat last reading, vs 3 Dec model) and columns are the leads (1, 3, 6, 12, 24 h).
  - A filled maroon ▲ "measurably better" appears only when the 95% interval is entirely below zero.
  - A grey "about the same" cell means the interval crosses zero.
  - ▼ means worse.
  - Never use AQI colours here.

**5b. FiveThirtyEight "Checking our work": calibration in plain language.** Source: the article text, mirrored at https://www.goodreads.com/author_blog_posts/18173321-when-we-say-70-percent-it-really-means-70-percent (projects.fivethirtyeight.com now redirects to ABC).
- The article says events forecast at 70% happened 71% of the time, gives bin counts (5,589 forecasts), and warns that small samples swing by chance.
- The visual design (dot sizes, bands) is **[not verified]**.
- **Airlume:** use the headline "We said 8 in 10; on unseen days it was [coverage] in 10". Draw coverage as dots against an 80% target line, with each period's n shown, and say that 15 to 16 days is a small sample.

**5c. Metaculus calibration: bins of forecast probability against the observed share.** Source: https://www.metaculus.com/news/2016/10/15/prediction-analysis/. The page gives a plain reading ("of things 20% likely, 20% happen") and admits overconfidence at high probabilities.
- **Airlume:** state the known flaw next to the number, such as "12 h ran below 70%".

**5d. ONS: dot with range, not bars with error bars.** Source: https://service-manual.ons.gov.uk/data-visualisation/guidance/showing-uncertainty-in-charts.
- **Airlume:** draw the error-difference chart as a forest plot. Use one row per lead, a dot for the MAE difference, a 95% whisker, and a bold zero line labelled "no difference". Shade the left side "Airlume better", and write the sentence for the selected lead above it.

---

## 6. Motion

**6a. Esri accessibility guidance.** Source: https://doc.esri.com/en/accessibility/latest/data-visualization/animation.html.
- Keep transitions under 100 ms or over 250 ms (flash threshold).
- Don't let anything animate more than three times a second, or run past 5 s without a way to stop it.
- Prefer colour and opacity changes, and avoid scaling, bouncing and rotation.
- Honour the operating system's reduce-motion setting.

**6b. Primer (GitHub).** Source: https://primer.style/accessibility/design-guidance/motion-and-animation.
- Wrap all CSS motion in `@media (prefers-reduced-motion: no-preference)`.
- In JavaScript, read `matchMedia('(prefers-reduced-motion: reduce)')` on load and listen for changes.
- Minor animations stop by 5 s.
- No parallax, no carousels, and no meaning carried by animation alone.

**6c. Material motion.** Source: https://m1.material.io/motion/duration-easing.html.
- Mobile transitions take about 300 ms: entering 225 ms, leaving 195 ms, and nothing over 400 ms. Desktop takes 150 to 200 ms.
- Standard easing is `cubic-bezier(0.4,0,0.2,1)` and deceleration is `cubic-bezier(0,0,0.2,1)`.

**6d. Mapbox flyTo: the `essential` flag.** Source: https://docs.mapbox.com/mapbox-gl-js/example/flyto-options.md. `essential: true` makes a camera move play even under reduced motion.
- **Airlume:** never mark the station camera move essential. Under reduced motion it should jump.

**6e. Animated transitions and object constancy.**
- Heer and Robertson found that animated transitions "can significantly improve graphical perception". Their staged example moves points to x first, then morphs them (https://idl.uw.edu/papers/animated-transitions).
- Observable says to animate to keep items trackable, and "best used sparingly" (https://old.observablehq.com/blog/effective-animation). The NYT election needle used jitter to show uncertainty.
- **Airlume:** animate only changes of state, such as switching lead, toggling a line or selecting a station, so the reader can follow the same mark.

---

## Recommended design direction for Airlume

### Page skeleton (in order)
1. **Nav strip.** Wordmark and the Urdu line, section links, the EN | Roman Urdu switch, and a theme switch. On mobile it is sticky, 56 px tall, with the links in a scrollable row.
2. **Hero.** The answer first, then the big forecast chart. Details below.
3. **Ask Airlume**, the question box, placed directly under the chart because it is the project's core idea.
4. **This week**, the 7×24 grid.
5. **Stations**, the 3D view and the table, linked.
6. **How good is it**, the scorecard, forest plot and coverage.
7. **Airlume checks the portal's own numbers**, a narrow band of reconstruction figures.
8. **Method**, five steps, then "What we do not claim".
9. **Footer**: sources, permission line, team, UMT, updated time, not medical advice.

The honest notes required by the brief sit beside the thing they qualify, not only in Method. The coverage note goes next to the band, the CAMS bias next to the CAMS label, and the 500 cap next to capped cells.

### Hero
- **Title.** The code-written headline, for example "Lahore is at 250 now; Airlume expects it to rise to about 310 by 02:00." Use Archivo 800, 32 to 52 px, with no coloured word in it.
- **Key figures row** (IQAir and portal pattern), with tabular numerals:
  - a band chip with the now value at 64 to 80 px as a figure, not a heading, plus the band label;
  - "at 18:00 PKT · 11 stations · mostly PM2.5";
  - "same hour yesterday 214 (+36)".
- **Range bar** (Apple pattern, fixed scale). One horizontal 0 to 500 track divided into the seven band colours at 8 px height. A white dot with an ink ring marks now. A thicker bracket marks the next-24-hour 80% range of the peak, labelled "next 24 h peak 310 (8 in 10: 260–370)". On mobile this replaces any second chart in the hero.
- **The forecast chart**, full width, 320 px tall on desktop and 240 px on mobile:
  - **x-axis:** the last 24 h, then the next 24 h. A faint darker background behind the future half (Bank of England) and a "now" rule labelled "Now 18:00". Night hours get a 4% darker tint in a thin strip under the axis.
  - **Observed:** a 2.5 px solid ink line.
  - **Airlume median:** a 2.5 px ink line, dashed 6/4.
  - **80% range:** one soft band in neutral warm grey (ink at 14% light, 22% dark), not a band colour or smog-yellow, so it is never read as an AQI category.
  - **Band label:** printed once inside the band at its widest point: "8 in 10 hours land in here (recently 7 to 8)".
  - **Portal and CAMS:** 1.25 px lines in mid-grey with different dashes (portal long-dash, CAMS dotted). Each has a direct end label ("Punjab portal", "CAMS model, runs ~57 low"), so there is no legend box. Both are on by default with toggle chips above the chart.
  - **AQI meaning:** a 6 px vertical band ruler on the left axis coloured by band, plus faint gridlines at 100, 200, 300, 400 and 500, with "500 = portal cap" at the top. Do not fill the background with band colours.
  - **Annotations:** only now, the forecast peak and the low (Fathom).
  - **Hover and tap:** a crosshair with one tooltip card listing observed, Airlume median and range, portal and CAMS for that hour, values right-aligned in tabular numerals. Arrow keys move the hour on a focused chart.

### 7×24 heatmap
- **Desktop:** days are rows, with the oldest at top and today at the bottom, labelled "Tue 16". Hours are columns, labelled every 3 h.
  - Cells are about (width − 120)/24, 28 px tall, 2 px gap, 3 px radius.
  - A right-hand column shows each day's peak value as a band chip.
- **Below 600 px:** transpose the grid to 7 columns × 24 rows of 20 px, with values printed at 13 px.
- **Legend and summary:** a single stacked bar "hours this week by band" with counts. Hovering or focusing a band segment dims every other cell to 25%, which solves the Moderate vs USG problem. Each segment also lists its range.
- **States:**
  - missing: an uncoloured cell with a dashed 1 px outline and a "No reading" swatch;
  - capped at 500: a small ink notch in the top-right corner, with "500 = 500 or more" in the legend;
  - week max and min: a 2 px ink ring plus a label outside the grid ("Highest 487, Tue 02:00").
- **Values:** a "Show values" switch, off on desktop by default and on on mobile. Text is dark ink on every band except Hazardous, which gets white.
- **Interaction:** hovering highlights the row and column headers. Built as a grid table with roving focus and Esc to close the tooltip.

### Stations: 3D view and table
- **View.** Draw the 11 stations on a tilted plane by latitude and longitude only, with no basemap (brief rule).
  - Each station is a column whose height is its AQI and whose colour is its band, standing on a faint grid with a north arrow and a 5 km scale tick.
  - Label the value on the column cap and the name beside it.
  - I recommend an SVG or canvas isometric projection with drag-to-rotate in 15° steps and buttons (−/+ rotate, reset). Eleven points don't need WebGL, and SVG keeps labels sharp and accessible. three.js from cdnjs is allowed if a true 3D scene is wanted.
- **States** (PurpleAir pattern): a reading older than the city figure gets a dashed outline and its time on the label, and a missing reading is a grey stub.
- **Table:** sorted by AQI, highest first (IQAir's "most polluted" ranking). Columns: name, band chip with value, PM2.5 µg/m³, PM10 µg/m³, dominant pollutant, reading time. It uses the `stack` pattern on mobile and the export hook.
- **Linking:** hovering or focusing a row highlights its column and the reverse. Selecting a row rotates and zooms the view to that station.

### How good is it
- **Lead selector:** segmented buttons for 1, 3, 6, 12 and 24 h, 44 px tall. They drive one large code-written sentence, for example: "At 6 hours, Airlume's typical error was [x] points smaller than the portal's; we are 95% sure the true gap is between [lo] and [hi]."
- **Scorecard matrix** (ECMWF pattern): comparisons × leads, using ▲, "≈" or ▼ with words in each cell. Maroon is used only for a measured win.
- **Forest plot:** the zero line labelled "no difference", with the "Airlume better" side shaded lightly.
- **Coverage:** dots by lead for the development and unseen periods against an 80% target line, with n shown, plus the plain "We said 8 in 10…" line and the 12 h shortfall stated.
- **Baseline note,** in the same section: at 24 h the simple daily-profile baseline did about as well as our model (50.2 vs 51.2).

### Question box
This is my own recommendation; I researched no chat-UI sources for it.
- **Layout:** one wide input, "Ask about Lahore's air, in English or Roman Urdu", with 3 to 4 example chips such as "Kal raat kitni kharab hogi?" and "Which station is worst now?".
- **Answer card,** with three parts:
  1. the code-written sentence;
  2. a line "I read your question as: station = all, period = next 24 h, measure = AQI", which shows the typed form and is Airlume's key honesty feature;
  3. a small chart or highlighted cells in the sections above, with a "Show on chart" link that scrolls there and pulses the target once.
- **Errors:** a refused or unclear question gets a polite "I can answer about AQI, stations and the forecast", with chips.
- **Backend:** a static artifact cannot call the model. If no backend is allowed under the CSP, the box must answer from `site-data.json` with fixed parsers, or say plainly that it is a demo. **[decision needed]**

### Typography and colour
- **Type:** Archivo 800 for titles and Archivo 400/500 for body at 16 to 17 px, per the brief. Use `font-variant-numeric: tabular-nums` for every figure (the Apple misalignment lesson). Units go in a lighter weight after numbers ("88 µg/m³").
- **Colour roles:**
  - AQI band colours for data only: the hero chip, range-bar track, heatmap, station columns and table chips.
  - Chrome in soot ink #1d1a16, white or #17130f grounds, and smog-yellow #f1cf5a for the nav and hero field.
  - Maroon #7e0023 only for "now" and a measured win.
- **Keep smog-yellow off the plot area:** it sits close to Satisfactory #C7D66D.
- **Avoid the generic dashboard look:** no card grid of KPI tiles, no shadows on everything, and no gauges. Use a single long editorial page of wide charts, each with a sentence above it and a source line below it.

### Motion spec
Everything is visible at load. Nothing reveals on scroll. All motion sits inside `prefers-reduced-motion: no-preference`, and JavaScript checks `matchMedia` and listens for changes.

| what | how | duration / easing |
|---|---|---|
| Forecast chart on first data load | band fades in (opacity 0 to 1), then the median line draws (stroke-dashoffset); past line static | 300 ms band + 500 ms line, decel `cubic-bezier(0,0,0.2,1)`; total under 900 ms |
| Hero number | crossfade on update; **no counting up** (counting runs through lower bands and briefly shows wrong values) | 200 ms opacity |
| Portal/CAMS toggle | line opacity and label | 200 ms standard `cubic-bezier(0.4,0,0.2,1)` |
| Chart crosshair and tooltip | follows pointer instantly; tooltip fade | 0 ms move, 120 ms fade-in, 80 ms fade-out |
| Lead selector | dots and whiskers tween to new positions; sentence crossfades | 300 ms standard |
| Heatmap legend highlight | other cells dim to 25% | 150 ms |
| Heatmap cells on load | none (avoids a flash across 168 cells) | – |
| Station selection | camera rotate/zoom to station; linked row background | 600 ms standard; under reduced motion, instant |
| Question answer | card height expands, then content fades; target pulse in page | 225 ms expand + 150 ms fade; one 600 ms outline pulse, not repeated |
| Theme or language switch | instant (no colour tween; avoids a flash) | 0 ms |
| Skyline haze | static, set from now.aqi; no looping particles | – |

Rules: nothing loops, nothing runs longer than 1 s, nothing scales or bounces, and every transition is either at least 120 ms opacity-only or zero.
