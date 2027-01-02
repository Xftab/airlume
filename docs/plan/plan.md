---
title: "Airlume: Complete Project Plan"
subtitle: "An Intelligent 3D Air Quality Monitoring and Prediction System with a Conversational AI Interface --- Problem, Product, Resources and Phased Build Plan"
author:
  - "Aftab Ahmad, Kiran Saif and Tehreem Fatima"
date: "13 October 2026 (revision 7, updated 20 November 2026: Experiment A (E10) and a six-week extension to 28 December, two answer-layer fixes; revision 6, updated 6 November 2026: archive merge loss found and repaired, portal AQI table change of 3 November, forecast checked against the same-hour-yesterday baseline; 4 November 2026: Punjab EPA permission; 1 November 2026: out-of-archive windows reported; 31 October 2026: coverage measured, key rotation, insight modules wired and benchmark prompt v4)"
---

# Part A --- The Project

## The project in one paragraph

**Airlume** --- from *air* and *lume*, light --- is a website that shows air pollution across Pakistan's monitored cities on a three-dimensional map, and that you control by asking questions in plain language. Zoomed out, every city with monitoring stations stands as a glowing column --- taller and more purple where the air is worse. Zoom into Lahore and the city opens up station by station. You type or say *"which city has the worst smog today?"* or *"where is it worst in Lahore?"* and the map turns to the right place and writes a short answer. You ask *"is today worse than yesterday?"* and the screen splits into two maps side by side. There are no filters, dropdowns or menus to learn: the question is the interface.

Behind that simple surface sit three engineering pieces --- a data pipeline that collects official readings every hour, a 3D visualisation engine, and a language layer that turns a sentence into a precise, checked instruction --- plus the part that makes this a research project rather than a demo: a frozen benchmark that **measures** whether the system understood each question correctly.

## What we are building

| Component | What it is | What the user sees |
|:-------------|:-----------------------------------|:-----------------------------------|
| Data pipeline | Hourly collectors for government station readings, the CAMS atmospheric model and weather; a historical archive mined from published government reports | "Data as of 08:00 PKT" --- always current |
| 3D map view | A WebGL map of Lahore with one column per station, coloured on the official US AQI scale, with time animation and a wind layer | The city, live, rotating, playable through time |
| Language layer | A large language model that fills a strict, typed form (metric, place, time, view, camera) which code then validates and executes | Ask anything in plain words; get a map and a sentence back |
| Conversation layer | Clarifying questions when a question is ambiguous, follow-up questions that remember context, and a "show the query" toggle | A system that asks back instead of guessing, and shows its working |
| Honesty layer | Nearest-station distance disclosure, a coverage map, a recommendation for where the next station should go, and a public page showing how wrong the forecasts were | Trust you can calibrate |
| Forecast | A 24--48 hour per-station prediction, scored against a simple baseline | "Tomorrow looks worse" --- with its error bar |
| Evaluation harness | A 60-question gold benchmark, forecast scoring, model-vs-ground validation and a small user study | The numbers in the report |
| Deployment | A public website, installable on a phone as an app (PWA) | A link anyone can open |

## The problem it solves

### Context

Lahore is among the most polluted major cities in the world. Community sensor data has put its annual average PM2.5 at around 105 µg/m³, with hourly peaks near 900 µg/m³ [1]. The smog season runs from roughly October to February, driven by crop-residue burning, vehicle and industrial emissions, brick kilns and construction dust [2]. For eleven million people this is a public-health problem for a third of every year.

Data availability has improved sharply. The Punjab Environmental Protection Agency now runs a real-time platform for 11 named Lahore stations and dozens more across the province [2], and in October 2025 the Punjab government launched *EcoBot*, a WhatsApp bot that returns a city's AQI on request [3].

**What has not improved is the ability to understand that data.** Three specific problems remain.

### Problem 1 --- Data you cannot ask questions of

Every existing interface answers one question: *what is the number?* The questions people actually have are comparative, spatial and temporal --- *which part of the city is worst, is it getting better, when during the day should I avoid going out, how does this week compare with last month?* Answering them today means opening several screens, reading tables and doing the comparison in your head. For a member of the public that friction means the question goes unasked; for a journalist, teacher or policy officer it means hours of manual work.

**Airlume's answer:** the question is the interface. One sentence in, one answer out, shown on the map.

### Problem 2 --- Maps that pretend to know more than they do

Consumer air-quality apps paint smooth colour across whole cities. In Lahore that surface is interpolated from about a dozen stations serving eleven million people. Users reasonably assume the colour over their street is a measurement of their street. It is not --- and nothing on the screen tells them so.

**Airlume's answer:** show discrete stations, never an invented surface. When asked about a neighbourhood with no monitor, say so and give the distance to the nearest one. Publish a coverage map showing where the city cannot currently be measured.

### Problem 3 --- Forecasts nobody holds accountable

Platforms publish forecasts. Almost none publish how wrong those forecasts turned out to be, so a user has no basis for deciding how much to trust them.

**Airlume's answer:** a public accuracy page, generated automatically, that scores every forecast against what the stations actually recorded --- including the days it got badly wrong.

### Who this helps

| User | Their question | What Airlume gives them |
|:--------------|:----------------------------------|:----------------------------------------|
| Resident / parent | Is it safe to go out this evening? | The official AQI band for their nearest station, with the distance, and the standard advisory wording |
| Student / teacher | How does smog build up across the city? | An animated, explorable 3D city, usable in a classroom |
| Journalist | Which areas were worst this week and how does it compare with last year? | A comparison answer in one sentence, with a chart to cite |
| Researcher | How reliable is the global atmospheric model over Lahore? | A published model-vs-ground error characterisation |
| Policy officer | Where are we blind? | A coverage map of areas far from any monitor |

## How Airlume differs from what already exists

The idea of talking to air-quality data is not new, and it is important to state that plainly. The table below positions Airlume against the closest existing work.

| System | What it does | Where it stops |
|:-------------------|:--------------------------------------------------|:----------------------------------------------|
| **VayuBuddy** (India, 2024) [4] | LLM chatbot over Indian government data (537 stations, 7 years). The model writes Python that produces line plots, bar charts and map plots. Benchmarked on 45 questions; best model scored 39/45 | No 3D. **Scoring whether a generated plot is correct is left as future work** --- the authors note it "would need a purpose-built rubric". Question set and scoring code not released. No user study |
| **VayuChat** (India, 2025) [5] | Successor; executable code plus interactive visualisations, publicly deployed | Demonstration paper; no evaluation method or benchmark stated |
| **EcoBot** (Punjab, 2025) [3] | WhatsApp bot returning AQI for Lahore, Faisalabad, Rawalpindi and Multan, with health tips, in English and Urdu | Lookup only. No maps, no spatial or temporal analysis, closed |
| **Punjab EPA portal** [2] | Official real-time dashboard; 24-hour and 7-day trends, rankings, forecast | Filter-driven; no question answering; no download; no published forecast error |
| **Smart-city NL interfaces** [6] | LLM natural-language interfaces for urban air-quality decision support | General-purpose; not spatial-camera aware; not Pakistan |
| **Consumer apps** (IQAir and others) | City AQI, smooth maps, forecasts | Interpolated surfaces imply false precision; station-level data paywalled |

**The gap Airlume fills** is the one VayuBuddy's own authors identified: there is no rubric for scoring whether a conversational system produced the *right visual answer*, as opposed to the right number. Airlume makes the visual answer --- chart type, area, time window and camera position --- a set of typed fields that can be checked one by one against a gold standard. That converts "it looks right" into a measurable accuracy figure. Airlume then adds the two things no existing system offers for Lahore: honest coverage disclosure and public forecast accountability.

## Contributions

| ID | Contribution | Why it is new | How it is verified |
|:----|:--------------------------------|:--------------------------------------|:------------------------------------|
| C1 | **A scoring rubric for conversational visual analytics** via a typed view-intent schema | Closes the gap VayuBuddy names as future work [4] | Per-field accuracy on a frozen 60-question benchmark |
| C2 | **Camera pose as part of the answer** in a 3D geospatial scene | No surveyed system treats viewpoint as a generated output | Camera fields scored separately in C1 |
| C3 | **Sparsity-honest visualisation protocol** and a quantified coverage map | Commercial maps interpolate; none disclose distance-to-sensor | Protocol audit; user comprehension check |
| C4 | **First quantified CAMS-vs-ground validation for Lahore** | CAMS global is widely consumed over Pakistan with no local error estimate | Released statistics: MAE, bias, correlation per station |
| C5 | **Public, automatic forecast scorecard** | Forecast error is almost never published | Generated from logs, not hand-curated |
| C6 | **Released benchmark** of 60 single questions plus 20 conversation items | VayuBuddy's set was not released, and had no multi-turn or ambiguity cases | Public repository |
| C7 | **Station-placement recommendation** for Lahore's monitoring network | Turns the coverage gap (C3) into an actionable output; comparable to the 2022 ISPRS Lahore study [8] | Coverage gained per proposed station, compared with existing sites |

**Honest positioning.** Airlume does not claim a new machine-learning architecture, and no model is trained from scratch. Its contributions are in systems design, evaluation methodology and local measurement --- the right level of ambition for ten weeks, and each one individually publishable at workshop level.

## Scope

| In scope | Out of scope |
|:---------------------------------------------------|:---------------------------------------------------|
| **Every Pakistani city with monitoring stations**, at city level: Punjab's 36 EPA districts, plus Islamabad, Karachi, Peshawar and Quetta where third-party stations exist | Places with no stations (rural areas, unmonitored towns): no invented values |
| **Lahore in full depth**: the only city with enough stations (11) for an intra-city 3D view | Intra-city detail for any other city |
| Country-wide questions: rankings, comparisons and trends between cities | Indoor air quality |
| Clarifying questions and follow-up conversations | Open-ended chat unrelated to air quality |
| Recommended locations for new monitoring stations | Installing or calibrating physical sensors |
| Six question classes: lookup, ranking, comparison, trend, aggregate, conditional | Causal attribution of pollution sources |
| 24--48 hour forecasts | Personal medical advice |
| English questions, plus a 20-question Roman-Urdu test set | Seasonal (multi-month) forecasting |
| Public website + installable phone app (PWA) | Native Android/iOS apps |

\newpage

# Part B --- Resources, Costs and Access

Every resource was checked on **12 October 2026** against official documentation. **Total cost of the project: PKR 0.** Several free tiers changed during 2026; the changes that matter are flagged.

## Data sources

| Source | Free | Key | May we republish? | Role in Airlume |
|:---------------------|:----------|:---------|:---------------------------|:--------------------------------|
| **Punjab EPA portal** (aqi.punjab.gov.pk) | Yes | None | Unclear --- no licence published | Live readings for 36 Punjab districts (41 EPA monitors in 17 districts per the EPD order of 1 Oct 2025; 11 in Lahore). Server-rendered HTML, no public JSON; see Appendix D |
| **Punjab EPD archive** (epd.punjab.gov.pk) | Yes | None | Cite and analyse as published reports | Deep history: about 2,000 daily AQI PDFs back to 2007, plus weekly district reports |
| **Open-Meteo** air quality + weather | Yes, non-commercial | None | **Yes --- CC BY 4.0** | CAMS model values for validation (C4), wind, temperature, rain |
| **OpenAQ** | Yes | Free key | Yes, per-station licence (CC0 / CC BY only) | Cities outside Punjab (Islamabad, Karachi, Peshawar, Quetta) where its stations exist --- verify coverage and licences in Phase 0 |
| **CAMS / Atmosphere Data Store** | Yes | Free account | **Yes --- CC BY 4.0** since July 2025 | Optional reanalysis baseline |
| **Sentinel-5P** (Copernicus Data Space) | Yes | Free account | Yes, with "Contains modified Copernicus Sentinel data" | Optional NO~2~ satellite layer |
| **WAQI / aqicn** | Yes | Free token | **No --- archiving and "data analysis" prohibited** | **Live display only.** Never archived, never analysed |
| **OpenStreetMap** | Yes | None | Yes, ODbL with attribution | District boundaries, buildings, roads |
| **IQAir** | Partly | Key | Unknown | **Not used** --- station-level data is paywalled |
| **Sindh EPA** (Karachi) | --- | --- | --- | **Publishes no data.** Karachi and other non-Punjab cities rely on OpenAQ (archivable) or WAQI (display only) |

### Key facts about the data

- **Lahore EPA stations (11):** GT Road, Shahdara, Multan Road, Barki Road, Kahna Nau, Gulberg III, DHA Phase 6, Egerton Road, Punjab University, Wagha Border, Safari Park. **Coordinates are not published** --- they must be geocoded in Phase 1.
- **The EPA portal has no public API and no licence**, but its `robots.txt` explicitly allows all crawling. A JSON backend exists (the site and mobile app consume one), and **the page itself embeds its data as JSON** in a `wire:snapshot` attribute --- richer than the rendered table, on the same single request. Contacts: `support@aqi.punjab.gov.pk`, `ddisepa@punjab.gov.pk`.
- **The portal renders fewer stations than it holds.** Its embedded data lists eleven Lahore stations; its HTML table shows ten, omitting Gulberg III, while the page heading still reads "Lahore (11 stations)". Anything built on the rendered table silently loses that station.
- **CAMS resolution over Pakistan is about 45 km**, 3-hourly [7]. All of Lahore falls inside roughly one model cell, so CAMS **cannot** show differences between neighbourhoods. Stations provide the intra-city picture; CAMS is used only as a validation target and regional context.
- **CAMS archive for Pakistan starts August 2022**; the API returns up to 92 past days per request.
- **Open-Meteo limits:** 10,000 calls/day, 5,000/hour, 600/minute. Airlume needs about 100/day.

## Map and visualisation stack

| Component | Licence | Free | Key | Note |
|:-------------------|:-------------|:------|:---------|:------------------------------------------|
| deck.gl 9.4 | MIT | Yes | None | 3D layers: columns, arcs, polygons |
| pydeck 0.9.3 | Apache 2.0 | Yes | None | Python binding; **no Mapbox token needed** |
| MapLibre GL JS 6.14 | BSD-3 | Yes | None | Map renderer |
| **CARTO basemaps** | Service | Yes | **Free key, required since 23 Sep 2026** | 5 million tile requests/month non-commercial |
| Protomaps PMTiles | BSD + ODbL | Yes | **Never** | Fallback: self-hosted Lahore map file |
| Mapbox GL JS | Proprietary | No | Mandatory + billing | **Do not use** |
| Cesium ion | Apache (renderer) | Limited | Token | **Do not use** --- 1,000 imagery sessions/month |

**Important change:** pydeck's default basemap is a keyless CARTO URL. CARTO blocked keyless raster tiles on 25 September 2026 and describes keyless vector tiles as working "for now". Request the free key in Phase 0.

### Interface design: light blue theme and answer card (17 Nov 2026, replaces the 10 Nov neumorphism decision)

Aftab did not like the neumorphic look. After comparing AirNow, IQAir, WAQI, PurpleAir and weather-card layouts (`docs/ui/ui-research-2026-11-17.md`) the interface is a light, cool theme: page `#F4F6FA`, white cards, ink `#0F1B2D`, one blue accent `#2457C5`. Colour means an AQI band or the accent, never both. The official Punjab band colours are unchanged and the band name is always written as text. The code-written answer is laid out as a headline, detail and a boxed "What to do near X"; three stat tiles (worst, cleanest, stations reporting), a wide ask bar and four example chips sit above the map. Security is unchanged: one static stylesheet through `st.html`, one `unsafe_allow_html` (header, no user text), `md_escape` on answer and clarify text. Limits: not user-tested; basemap not checked in the build environment. The 10 Nov decision below is kept for the record.

### Interface design: neumorphism in cream, ink black and burnt orange (10 Nov 2026)

The interface uses a neumorphic ("soft UI") style: one cream surface, raised cards for what is read or pressed, pressed-in (inset) fields for where you type, and the maps set into inset frames as windows onto the city.

| Role | Colour | Used for |
|:--|:--|:--|
| Surface | Cream `#F1E7D3` | page, cards, sidebar |
| Text | Ink black `#1B1A17` | all body text and headings; captions use `#5A5448` (6.1:1) |
| Accent | Burnt orange `#C2531B` | large metric numbers, toggle fill, focus ring, answer-card edge |
| Accent, text | Deep burnt orange `#A8420F` | small orange text such as the active tab (5.0:1) |

- **Where it lives.** Colours and radii are Streamlit's own theme in `.streamlit/config.toml`. The soft shadows are one static stylesheet, `airlume/app/assets/airlume.css`, read from the repository and passed to `st.html(Path(...))`, which sanitises it and ignores JavaScript. It is **not** an `unsafe_allow_html` use: the header remains the only one, and `tests/test_security.py` still enforces that. No user text, model text or data value is ever placed in the stylesheet.
- **Data colours are not theme colours.** The seven AQI band colours on the columns and bars are unchanged; light bands (Satisfactory is 1.3:1 on cream) get a thin ink edge so they stay readable. Stations with no recent reading stay a warm grey and are never filled with a band colour. The alert kinds are no longer green, amber and blue: the answer carries a burnt-orange edge, a warning is pressed in with an orange edge, an information note has a grey edge.
- **Contrast.** Burnt orange `#C2531B` on cream is 3.8:1, enough for large text and graphics but not for small text, so it is never used for body text. Soft shadows are low contrast by nature, so inputs also carry a thin ink outline and every control a visible orange focus ring. `tests/test_theme.py` pins the contrast ratios and checks the stylesheet fetches nothing.
- **Limits, stated.** Colours on a projector wash out faster than on a laptop screen; check the demo room first. The CARTO light basemap was not checked in the build environment (no network route to the tile host); with no key the maps sit on the cream ground. Neumorphism is a visual style, not an accessibility feature.

## Hosting and automation

| Service | Free | Use in Airlume | Watch out for |
|:--------------------|:-----------|:-----------------------|:-----------------------------------------|
| **GitHub** + **GitHub Actions** (public repo) | Yes, unlimited minutes | Code, hourly CAMS collector (**from 28 Oct 2026**; see 1.4) | **Scheduled jobs are disabled after 60 days without repo activity.** Schedule at minute 17, not 0. Punjab EPA fetch does not reach the portal from datacenter runners and now runs on the laptop. |
| **Streamlit Community Cloud** | Yes | Primary app hosting | Sleeps after 12 hours without visitors; commits do not wake it |
| **Cloudflare Pages / R2** | Yes | Static build option; PMTiles host | None at this scale; never sleeps |
| Neon Postgres | Yes, permanent | Only if a database is needed | Compute sleeps after 5 min, resumes automatically |
| Hugging Face Spaces | **No** | Not used | Streamlit/Docker Spaces now require PRO (from July 2026) |
| Render | Limited | Not used | Free bandwidth cut to 5 GB/month (April 2026) |
| Vercel Hobby | Limited | Not used | Cron jobs limited to once per day |

## Language models

| Provider | Free limit (Oct 2026) | Structured output | Role |
|:---------------------|:------------------------------------|:------------------|:----------------------|
| **Groq** `gpt-oss-120b` | 200,000 tokens/day, 1,000 requests/day | Strict JSON schema | **Primary model** |
| Groq `gpt-oss-20b`, `qwen3.8-27b` | 200,000 tokens/day **each** | Strict JSON schema | Second and third models for comparison |
| Google Gemini Flash-Lite | About 500 requests/day (Google no longer publishes figures) | JSON schema --- verify on Flash-Lite | Fourth model |
| Cerebras | 1 million tokens/day, 5 per minute (trial) | Yes | Overflow |
| **Ollama** (local, e.g. Qwen 8B) | **Unlimited** | Yes | Development runs; offline baseline |
| OpenRouter | 50 requests/day | Varies | Not used |

**Data note for the ethics section:** Google uses free-tier Gemini content to improve its models and may have humans review it. Groq does not retain inference data by default and offers zero data retention. Airlume sends no personal data to any model.

## Development tools (all free and open source)

Python 3.12, DuckDB (MIT), Pandas (BSD), Pydantic (MIT), scikit-learn (BSD), LightGBM (MIT), statsmodels (BSD), pdfplumber (MIT), GeoPandas (BSD), Shapely (BSD), Streamlit (Apache 2.0), FastAPI (MIT), pytest (MIT), Git.

## Accounts to create

| Account | Needs card | Time |
|:----------------------------------|:-----------|:---------|
| GitHub (public repository) | No | 2 min |
| Groq console API key | No | 2 min |
| Google AI Studio API key | No | 2 min |
| OpenAQ API key | No | 2 min |
| CARTO basemap key | No (email only) | 1 min |
| Streamlit Community Cloud (GitHub login) | No | 1 min |
| Cloudflare (optional) | No | 3 min |
| Copernicus Data Space (optional) | No | 3 min |

\newpage

# Part C --- System Design

## Architecture

```
   QUESTION ("Where is smog worst today?")
                   |
                   v
   +---------------------------------------+
   | LANGUAGE LAYER                        |
   | LLM fills a typed view-intent form:   |
   | metric, area, time label, view,       |
   | comparison, camera                    |
   +-------------------+-------------------+
                       |
                       v
   +---------------------------------------+
   | VALIDATION LAYER  (deterministic)     |
   | Pydantic schema check                 |
   | "today" -> real timestamps (PKT)      |
   | out-of-scope -> structured refusal    |
   | SQL assembled by code, never the LLM  |
   +-------------------+-------------------+
                       |
                       v
   +---------------------------------------+
   | DATA LAYER  (DuckDB + Parquet)        |
   | stations | readings | cams | weather  |
   | forecasts | coverage | run log        |
   +-------------------+-------------------+
                       |
                       v
   +---------------------------------------+
   | RENDER LAYER  (deck.gl / pydeck)      |
   | columns | animation | split view      |
   | wind | camera flight | answer text    |
   +---------------------------------------+

   Separately, every hour (GitHub Actions):
   collectors -> clean -> append -> commit + heartbeat
```

**The single most important design rule: the language model never writes code or SQL.** It fills a form. Code validates the form and builds the query. This makes the system safe (nothing can be injected), robust (a bad answer becomes a polite refusal, not a crash) and measurable (a form can be compared field by field with a correct form).

## The view-intent schema

| Field | Type | Values | Filled by |
|:----------------|:-----------|:-------------------------------------------------|:-----------|
| `metric` | enum | pm2_5, pm10, no2, so2, co, o3, us_aqi | Model |
| `area` | enum | station id, district, region, all_lahore | Model |
| `city` | enum or null | any monitored city (from the station registry); null means all cities | Model |
| `time` | label | now, today, yesterday, this_week, last_week, this_month, named month, past_24h | Model |
| `time_start`, `time_end` | timestamp | resolved in Asia/Karachi | **Code** |
| `aggregation` | enum | mean, max, min, count_above | Model |
| `threshold` | number or null | e.g. 150 | Model |
| `compare_to` | object or null | a second time or area | Model |
| `view` | enum | columns_3d, ranked, split, time_series, calendar | Model |
| `camera` | object | zoom, pitch, bearing, centre | Model |
| `in_scope` | boolean | false triggers a refusal with a reason | Model |
| `clarify` | object or null | a short question plus 2--3 options, when the request is ambiguous | Model |
| `context_ref` | enum or null | inherit_area, inherit_time, inherit_metric --- for follow-ups | Model |

Relative dates are resolved by code, never by the model: models are unreliable at date arithmetic, and a date error fails silently --- the user gets a plausible map of the wrong day.

## Question classes and their views

| Class | Example | View | Camera |
|:-------------|:------------------------------------------|:-------------------|:--------------------|
| Lookup | What is the AQI in Gulberg? | Single column, labelled | Zoomed to station |
| Ranking | Where is smog worst right now? | All columns, top 3 lit | Whole city |
| Comparison | Is today worse than yesterday? | Split screen | Same angle both sides |
| Trend | Show me the last 30 days | Animated time series | Whole city |
| Aggregate | When during the day is it worst? | Hour-of-day chart | Unchanged |
| Conditional | How many days this month were above 150? | Count + calendar strip | Unchanged |
| Out of scope | What is the AQI on my street? | Refusal with reason | Unchanged |
| Ambiguous | How is Gulberg? | Clarifying question: station or area? | Unchanged until answered |
| Follow-up | ...and yesterday? | Previous view, new time window | Previous camera kept |
| Best time | When is the air cleanest today? | Hourly forecast, lowest window highlighted | Unchanged |

## Nearest-station answer rule

| Distance to nearest station | What Airlume says |
|:------------------|:------------------------------------------------------------------|
| Station in the area | "Gulberg III: 196. Measured at the Gulberg III station." |
| Within 3 km | "Nearest station is Egerton Road, 2.4 km away: 205." |
| More than 5 km | "Nearest station is Multan Road, 8.1 km away: 264. This may not reflect conditions where you are." |

\newpage

**Update, 1 December 2026.** The rule now also covers the named places of Lahore District from OpenStreetMap (`scripts/fetch_areas.py`). Beyond 5 km the answer warns that the station may not represent the area. No value is estimated for the place itself.

# Part D --- Phased Build Plan

The build runs **10 weeks, 13 October -- 21 December 2026**, in eight phases. Each sub-phase lists its tasks, what it produces, and the exit criterion that must be true before moving on. Phases overlap slightly where work is independent.


## Added features at a glance

Eight features were added on top of the core plan. Each is placed in the phase where it naturally belongs rather than bolted on at the end. Together they add roughly **14 working days**. To make room for the weakness fixes in Part E, the two polish features --- shareable cards and replay mode --- are now **optional**: built only if time remains, never protected.

| Feature | Sub-phase | Effort | Priority | Why it is here |
|:---------------------------|:-------|:---------|:---------|:----------------------------------------------|
| Show-the-query toggle | 3.7 | 1 day | **Must** | Makes contribution C1 visible on screen during the viva |
| Clarifying questions | 3.8 | 2 days | **Must** | Turns a likely failure into good behaviour; adds a scoreable class |
| Follow-up questions | 3.9 | 2--3 days | Should | Real conversation; its own benchmark set |
| Local-model comparison | 5 (E7) | Half a day | Should | Quotable cost-versus-accuracy result |
| Lowest-AQI window today | 4.6 | 1 day | Should | The most practical question a resident has |
| Where should the next station go? | 4.5 | 3--4 days | **Must** | Turns the coverage limitation into contribution C7 |
| Shareable answer cards | 6.6 | 1--2 days | Optional | How people share in Pakistan --- WhatsApp |
| Replay the worst day | 7.3 | 2 days | Optional | Opening of the presentation |

**Must** features are protected from scope cuts. **Optional** features are built only after every weakness fix in Part E is done.

## Phase 0 --- Foundations and Access (Week 1: 13--19 Oct)

**Goal:** every account works, every data source is confirmed, permission is requested, and a clickable shell of the website exists before any real data does.

### 0.1 Accounts and keys

- Create the eight accounts listed in Part B.
- Store keys in a local `.env` file and in GitHub repository secrets; never commit them. `.env` is already in `.gitignore`.
- Install a pre-commit secret scanner (gitleaks) so a key can never be committed by accident, and scan the existing history once. *(Security, Part E.)*
- **Pin every library version** in `requirements.txt` from day one, so a free-tier or library change cannot break the build later. *(Fixes W13.)*
- Read your real Gemini limits at `aistudio.google.com/rate-limit` and record them.

**Produces:** working keys for Groq, Gemini, OpenAQ, CARTO.

### 0.2 Data-source probing

- Open aqi.punjab.gov.pk in Chrome, DevTools, Network tab, Fetch/XHR filter, and record the JSON endpoint the page calls.
- **Find out which AQI formula Punjab EPA uses** (US EPA breakpoints, or Pakistan's own PEQS-based scale) from the portal, EPD reports or the permission email. Record it in `SOURCES.md`. *(Starts the fix for W1.)* **Answered 16 Oct: Pakistan's own NEQS-anchored scale**, not the US breakpoints --- see 1.7.
- Check whether the US Consulate Lahore monitor is reachable as an independent cross-check. *(Supports W9.)*
- Check whether OpenAQ carries Pakistan reference stations and record each station's licence:

```bash
curl -H "X-API-Key: $OPENAQ_KEY" \
  "https://api.openaq.org/v3/locations?iso=PK&limit=1000" > openaq_pk.json
```

- Confirm Open-Meteo returns data for Lahore:

```bash
curl "https://air-quality-api.open-meteo.com/v1/air-quality?\
latitude=31.52&longitude=74.36&hourly=pm2_5,pm10,us_aqi&past_days=7"
```

- Test a WAQI token on one Lahore station (live display only).

**Produces:** a `SOURCES.md` file recording, for each source, status, endpoint, licence and date checked.

### 0.3 Permission requests

- Email `support@aqi.punjab.gov.pk` and `ddisepa@punjab.gov.pk`: request API access and written permission to archive readings for academic research. Mention EcoBot as evidence a live internal API exists.
- Email the WAQI team to notify them of non-commercial academic display use, as their terms require.
- **Do not wait for replies.** The project is designed to work without them.

**Produces:** dated copies of both emails for the ethics appendix.

### 0.4 Repository skeleton

```
airlume/
  collectors/   epa.py  openmeteo.py  openaq.py  waqi_display.py
  pipeline/     clean.py  store.py  backfill_epd.py
  nl/           schema.py  router.py  resolve.py  prompts/
  viz/          layers.py  views.py  camera.py
  forecast/     baseline.py  model.py
  eval/         benchmark/  run_e1.py  run_e2.py  run_e3.py
  app/          streamlit_app.py
  data/         (parquet files committed by the collector)
  tests/
  .github/workflows/collect.yml
```

Note `waqi_display.py` sits apart from every other collector and writes nothing to `data/`. This separation is deliberate: WAQI data must never reach the archive.

### 0.5 Fake-data shell

- Build the Streamlit page with the 3D map, ten columns of **random** heights, a time slider, an ask box and the six view types --- all driven by fake data.
- Every later phase replaces a fake piece with a real one, so a working demo exists every day of the semester.

**Exit criterion for Phase 0:** the shell runs locally; all keys respond; `SOURCES.md` is complete; both emails are sent.

### 0.6 Phase 0 progress (13 October)

Done on day one, all in the repository:

- **Portal investigated** (Appendix D): Laravel, server-rendered, no public JSON; the Lahore page's HTML table is the data path. A parser with tests (`collectors/epa.py`) and a dry-run script exist. Live hourly collection waits for the permission email or one week of silence.
- **AQI formula identified on 13 Oct, wrongly; solved 16 Oct --- W1 fixed.** The 13 Oct identification picked the US EPA 2012 breakpoints from four hand-checked readings, and those happen to sit where the US and Pakistan tables converge. On 304 stored station-hours the portal turned out to use **its own table, anchored on Pakistan's NEQS limits, with gases in µg/m³**: reproduced 99.7% exactly and 100% within one point, against 6% exact for the US table. `airlume/aqi.py` now defaults to it (`pk_portal`). Full working in `docs/research/w1-harmonisation.md`.
- **Registry built:** 11 Lahore stations with coordinates (9 station-level from IQAir pages, 2 neighbourhood centroids), 36 Punjab districts and 4 other cities (`data/registry/`). Confidence is recorded per row and shown on the map until the EPA confirms.
- **Code skeleton:** typed view-intent schema (Pydantic), resolver with Asia/Karachi dates and the nearest-station rule, DuckDB store with parameterised queries only, fake-data generator, deck.gl layers and cameras, code-written answer sentences, and a rule-based stand-in router. 45 tests pass.
- **Shell runs** on fake data in keyless map mode: question in, typed form out, validated query, answer sentence, 3D columns or national city view.
- **Security groundwork:** `.env.example`, start-up secret check that refuses placeholders and blocks fake data in production, gitleaks config, pre-commit config, XSRF protection on, usage statistics off, WAQI isolation enforced by a test.
- **Emails drafted** (`docs/emails/`), `SOURCES.md` written.

Still open this week: create the accounts (Groq, Google AI Studio, OpenAQ, CARTO, Streamlit Cloud), send the two emails, run `scripts/epa_dry_run.py` on the laptop to confirm the parser against the live page, and check whether the page's embedded JSON block is public.

## Phase 1 --- Data Pipeline (Weeks 2--3: 20 Oct -- 2 Nov)

**Goal:** real data flowing every hour, a historical archive, and checks that catch problems automatically.

### 1.1 Station registry and geocoding

- Build `stations.csv`: id, name, city, latitude, longitude, source, geocode method, confidence.
- Geocode the 11 Lahore stations (EPA publishes names only) using OpenStreetMap Nominatim plus manual verification against the EPA map; record the method for each.

**Produces:** a verified station registry --- the foundation of every map and distance calculation.

### 1.2 Live collectors

| Collector | Frequency | Writes to archive |
|:--------------------|:-------------|:----------------------|
| EPA stations | Hourly | Yes |
| Open-Meteo air quality (CAMS) at each station point | Hourly | Yes |
| Open-Meteo weather (wind, temperature, rain, humidity) | Hourly | Yes |
| OpenAQ (if Pakistan coverage confirmed) | Hourly | Yes, licence-filtered |
| WAQI | On page load | **Never** |

Every collector: timeouts, three retries with backoff, a descriptive User-Agent with a contact address, and a log line per run.

### 1.3 Storage

- Append-only Parquet files partitioned by month, queried with DuckDB.
- Tables: `stations`, `readings`, `cams`, `weather`, `forecasts`, `runs`.
- Append rather than rewrite, so git history grows slowly (about 8,600 commits a year otherwise).

### 1.4 Scheduler

```yaml
on:
  schedule:
    - cron: "17 * * * *"   # minute 17, not 0: top of hour is peak
  workflow_dispatch:
```

- Each run writes a heartbeat timestamp, so a commit always lands and GitHub's 60-day inactivity rule can never disable the job.
- Run unattended for **48 hours** before trusting it.

- **External timer installed (15 Oct):** a cron-job.org job calls `POST /repos/Xftab/airlume/actions/workflows/collect.yml/dispatches` every hour at :00 with a fine-grained GitHub token (repository: this one only; permission: Actions read/write + Metadata read; expires 13 Jan 2027 --- renew before then). First test returned 204 and run #8 appeared within a minute. GitHub's own `17,47` schedule stays as a second chance; the collector de-duplicates. Overnight 14-15 Oct GitHub alone fired 5 of 16 hourly slots.
- **Observed (14 Oct):** GitHub started only one of the first five hourly slots (all runs that did start were green). Schedule changed to two slots an hour (`17,47 * * * *`); the collector de-duplicates. If coverage stays below ~80% of hours after a day, the fallback is an external timer (cron-job.org) calling `workflow_dispatch` with a fine-grained token scoped to this one repository's Actions, or making the repository public (public repos get unlimited minutes and, anecdotally, more reliable scheduling). Coverage is measured as hours with at least one round in `data/archive/readings/punjab_epa/`.
- **Hybrid architecture adopted (28 Oct):** since 25 Oct 11:00Z the GitHub Actions runner's EPA fetch has silently failed (the runs still succeed and commit CAMS, which is why nothing alarmed), while the same code from the laptop still reaches the portal cleanly. The most parsimonious explanation is a portal-side IP/geo filter on datacenter addresses. From 28 Oct Punjab EPA collection moves back to the laptop via Windows Task Scheduler (`schedule.bat` --> `collect_push.bat`): collect, commit `data/archive/` only, pull `--rebase -X theirs --autostash`, push. Open-Meteo CAMS keeps running in the cloud (`collect.yml`) unchanged; its silently-failing EPA calls are harmless, because the collector writes nothing when a source fails. The two sides write to different archive files, so the CSVs do not conflict. Trade-off: EPA collection depends on the laptop being on; the only alternative inside the budget is a Pakistan-hosted VPS, which is out of scope for the semester.

- **All-network collection scheduled (11 Dec 2026).** `collect_push.bat` now also runs `scripts/collect_network.py` (every other station on the portal: 67 in 39 cities on 11 Dec; built 4 Dec, never scheduled until now); it worked in production from the 13:34 run. A failure never stops the Lahore collection or the push. **The daily-calendar collector was scheduled the same morning and removed that afternoon**: the endpoint answers 403 "Request not allowed" to requests from outside the portal's pages, and getting past that guard is not acceptable; the code waits for EPA Punjab to grant access. **From 11 Dec every run is logged** to `K:\airlume_work\logs\collect_push.log` (first logged run 18:34, pushed). The network registry gained Chiniot the same day (68 stations, 40 cities). Network rows share the `readings` table under ids `NET-*`; every reader that means Lahore applies `archive.lahore_only`, enforced by `tests/test_lahore_only_2026_12_11.py`. Measured capture since 28 Nov: 32.5% of calendar hours and no station-hour between 01:00 and 05:59 on any of 13 nights.

### 1.5 Historical backfill --- the CC425 component

- Harvest the EPD daily-report index (about 105 pages, about 2,000 PDFs).
- Extract tables with pdfplumber; validate a random 5% by hand.
- **Implement extraction three ways --- sequential, multiprocessing, and asynchronous download + process pool --- and benchmark speed-up against worker count.** This is the Parallel and Distributed Computing deliverable, on real work rather than a toy problem.
- Backfill CAMS from Open-Meteo (archive from August 2022).

### 1.6 Data quality

- Flag gaps, stuck sensors (identical values for hours), impossible values and sudden spikes. **Done 15 Oct** (`airlume/pipeline/quality.py`, `scripts/quality_report.py`, 17 tests): nothing is corrected automatically, because the archive is the data of record; every suspect value is flagged and left in place. Thresholds are stated in the report rather than buried in code.
- Track per-station uptime; show "x of 11 stations reporting" in the app. **Done** --- uptime is measured over the hours the collector *actually ran*, never a wall-clock range, so the irregular collection before 15 Oct is not counted against the stations. A new **Data quality** tab shows uptime, flags and the thresholds.
- **Settle the city-hour revision problem.** Two portal widgets (the 7-day trend and the home-page district ranking) write the same archive key `(city_id, ts, source)` under one source name, so they overwrite each other and the disagreement is lost; separately, two collections inside one clock hour overwrite each other. 4 of 10 commits revise an already-committed city value. See `docs/research/data-quality.md`; the recommendation is to give the trend widget its own source name, as the forecast tables already do.
- **Open findings to act on:** Gulberg III (`LHR-GB3`) has never reported in any collected hour --- confirm on the live page whether it is renamed or withdrawn, then add a parser alias or mark it inactive, so "10 of 11" stops reading as a failure.

**Exit:** the quality report runs over a week of data; the city-hour revision rule is decided and documented; no unexplained flag is left unexamined.

### 1.7 AQI harmonisation (weakness fix W1)

**Solved 16 Oct 2026** (`docs/research/w1-harmonisation.md`). The portal computes AQI from the **latest hour's** concentrations as the **maximum of per-pollutant sub-indices**, on **its own breakpoint table**, with gases banded in **µg/m³**. Implemented as `pk_portal`, now the default in `airlume/aqi.py`; the US 2012 and 2024 tables are kept for comparison.

| Scale | Exact | Within 1 | Mean abs error | Dominant pollutant agrees |
|---|---|---|---|---|
| **`pk_portal`** | **99.7%** | **100%** | **0.00** | **100%** |
| US EPA 2012 (used 13--16 Oct) | 6.2% | 18.8% | 7.48 | 94% |
| US EPA 2024 | 2.0% | 7.9% | 11.12 | 94% |

- **The table is built on Pakistan's NEQS limits.** An AQI of exactly 100 is the national short-term limit for every pollutant the data can fit: PM2.5 35, PM10 150, NO₂ 80 (24 h) and O₃ 130 µg/m³ (1 h). Bands: PM2.5 15 / 35 / 70 / 150 / 250 / 350; PM10 75 / 150 / 250 / 350 / 450 / 550; O₃ 65 / 130 / 195; NO₂ 40 / 80 / 130. Each fitted with r² = 1.00 per band.
- **Averaging window settled on 24 consecutive hours:** latest hour. Mean error 0.0, against 20.2 for an 8-hour mean and 26.8 for 24 hours, at all eleven stations.
- **Confirmed at scale (24 Oct 2026).** Re-run on the full archive --- **2206 station-hours over 210 consecutive hours**, up from the 304 rows the table was fitted on --- the latest-hour `pk_portal` AQI still reproduces the portal to **mean absolute error 1.7, median 0.0**. The 8-hour and 24-hour windows remain far worse (mean error 45.1 and 54.7), so the latest-hour choice holds at scale. The dominant-pollutant mix broadened to PM2.5 71% / PM10 24% / O₃ 4% / NO₂ 1% as the archive came to span more of the day, so the original fit was not an artefact of a short, PM2.5-dominated sample. **Open:** one row is off by 99 points and is not yet traced (most likely a bad input row --- a dropped or zero concentration), and no confidence interval is attached to the at-scale error yet; trace the 99 and add a moving-block bootstrap CI to the W1 table.
- **Why 13 Oct looked right:** the four hand-checked readings were all high (141--311 µg/m³), where the two tables converge. They diverge most at 35--70 µg/m³ --- Lahore's ordinary afternoon --- which is where the +8 bias came from. The rejected ozone "8-hour maximum" hypothesis was the same mismatch in disguise: O₃ banded in µg/m³ on a 65/130 scale, not converted to ppb.
- **Still provisional:** PM2.5 above 350 and PM10 above 550 have not been observed and are extrapolated (they match the US table at that level); November's smog will test the top PM2.5 band, so re-run `scripts/w1_check.py` then. The NO₂ 101--150 band rests on one point. Above the last fitted gas band the sub-index is refused rather than guessed. SO₂ and CO have never been dominant, so their bands are NEQS-anchored placeholders that cannot yet have affected any value.
- Convert every CAMS concentration into this AQI before any comparison with station AQI (4.3). Where stations publish raw PM2.5, compare concentrations directly as well. **Now possible honestly**, since the scale is the portal's own.
- Unit-test the converter against at least 10 published EPA readings where both concentration and AQI are shown. **Done: 13 published readings pinned in `tests/test_aqi.py`, all exact.**
- Store the scale used alongside every value. **Partly:** `aqi_computed` in the archive used US 2012 until 16 Oct and `pk_portal` after; it is derived and recomputable, earlier rows are not rewritten (append-only), and anything needing a consistent series recomputes from the stored concentrations.

**Exit: met 16 Oct** (confirmed at scale 24 Oct: mean absolute error 1.7 on 2206 station-hours over 210 hours), with the top PM2.5 band to be confirmed on winter data and one 99-point outlier still to trace.

**Update 6 Nov 2026: the portal changed its own table on 3 Nov** (`docs/research/w1-portal-table-change-2026-11-06.md`). Between 05:00 and 07:00 UTC on 3 Nov two things changed at once, with no notice found. (a) The PM2.5 breakpoint at AQI 150 moved from 70 to 75 µg/m³: 1,494 of 1,496 distinguishing hours before match the old table and 102 of 102 after match the new one. (b) Until then every reading above the 301--400 band (PM2.5 over 350, PM10 over 550) was published as 500, in all 130 such hours; this is the "99-point outlier". Since then the 401--500 band is used, and 22 of 22 PM10 hours between 550 and 650 match it exactly. O₃ 195.1--260 and NO₂ 130.1--180 (both for 151--200) were fitted from 5 and 13 gas-dominant hours, in-sample. `aqi.py` now holds both tables: `pk_portal` is the current one, `pk_portal_v1` the October one with its saturation, and `portal_scale_at(ts)` picks the one in force. **Re-scored on 3,293 station-hours over 22 days: 99.1% exact, MAE 0.16 [0.05, 0.31]** (day-block bootstrap), replacing the 3.74 figure, which mixed the saturation into the error. 12 of the 14 hours still off by more than 10 points are CO-dominant (0.6% of hours), where the portal's CO bands are unknown. PM2.5 above 350 has not yet occurred under the new table. `scripts/w1_rescore.py` is re-run weekly to catch the next change.

**Update 2 December 2026: three table edits, and the 500 ceiling shown through.** The 28 November dataset audit (`claude/22` section 4.3) found three errors, all now applied. (a) The PM2.5 401--500 band was extrapolated as 350.1--500.0; the observed band is **350.1--450.0**, which reproduces 39 of 39 readings exactly against 1 of 39. (b) and (c) The SO2 and CO placeholder tables were wrong by a factor of two, because they put the NEQS limit at AQI 50 instead of AQI 100; the **published Annexure IV bands** make 20 of 20 CO-dominant rows computable with MAE 0.35 against 83.33. Separately, the portal's 500 ceiling is no longer reproduced silently for stations: at 09:00 on 2 December six Lahore stations all published 500 while the concentrations put them between about 506 and 705, a 200-point spread shown as one number, with the cleanest of the six named as Lahore's worst station. `aqi.estimate_above_ceiling()` continues the top published band and the sentences, cards, bars and column heights use that estimate **always labelled as an estimate**, while the capped value stays canonical because it is what the portal publishes and what W1 is scored against. Refused beyond twice the top band edge (PM2.5 900, PM10 1300), a bound set from the archive's own maxima. **Caveat the report must carry:** PM10 drives all six of those stations and the PM10 top band is itself unvalidated, so the ordering above the ceiling is reliable and the exact figures are extrapolation (`claude/23` section 3.4).

**Update 7 to 10 December 2026: the published table and the portal's combination rule are now two different things, and both are measured.**

- **A third unannounced portal change.** From about **12 November 2026** the portal stopped letting a gas set the published index whenever PM is reported. Before, a gas with the highest sub-index set the AQI in **131 of 131** such hours; after, in **0 of 27**. The change lies between 11 November 18:00 and 13 November 19:00 PKT. Gases still count when PM is missing: the one PM-missing hour in the archive (12 Nov 23:00, LHR-EG) printed 61, exactly the hourly CO sub-index, so the gas monitors are alive and only the combination changed. This is the third change in five weeks of archive, on top of the AQI-200 edge moving 140 to 150 before the portal launched, and none was announced. `aqi.PK_GAS_IGNORED_FROM` and `gases_count_at(ts)` hold the date; passing `ts` to `aqi_from_concentrations` reproduces the portal, and omitting it gives the published table's own answer.
- **Confirmed on the portal's own label, not only on our arithmetic.** The archive stores the portal's `portal_dominant` field. On the **160** station-hours where a gas out-reads PM on the published table, the portal named a gas in **132 of 132 before 12 November** and in **0 of 28 from 12 November**, and where it named a gas it named the same gas our table picks, 132 of 132. This is the evidence to lead with: it is the portal stating which pollutant it used, and it changes on the same date.
- **Out-of-sample.** The rule was found in-sample on 27 decisive hours to 1 December. Hours after 7 December 18:00 PKT are the hold-out, and on 8 December it held 64 hours with **none** of them decisive, because winter PM sat a median 282 points above any gas index. **On 10 December the hold-out holds 225 hours and one decisive hour: 8 Dec 17:00 PKT at LHR-GB3, NO2 132.94 ug/m3 (154 on the published table) against PM10 244.23 (147); the portal published 147 and named PM10.** The rule is exact there and the published table is wrong by 7. One hour is one hour and the report says so.
- **W1, re-stated.** Definition unchanged: station-hours from 17 October, source `punjab_epa`, portal AQI present and **below 500**, recomputed from the stored concentrations on the table in force at that hour; day-block bootstrap, 2,000 resamples, seed 7.

| Arm | n | Exact | 95% CI | MAE | Off by >1 |
|---|---|---|---|---|---|
| **Portal's combination rule (what `aqi.py` computes now)** | **5,106** | **99.75%** | **[99.58, 99.89]** | **0.008** | **1** |
| Published table alone (what it computed until 10 Dec) | 5,106 | 99.20% | [98.77, 99.54] | 0.134 | 29 |
| Frozen `aqi_computed` column, traceability only | 5,106 | 95.93% | [93.60, 97.67] | 0.380 | 154 |

  Span 17 October to 10 December 20:00 PKT, 52 days. **566 portal-500 hours are excluded (10.0% of rows, and about a quarter of recent rows), so W1 measures the index below the cap only** --- a scope caveat the report must state. The single remaining miss is 4 November 18:00 at LHR-GB3, NO2 183.5 ug/m3, above the fitted NO2 range, which the code refuses rather than guesses. **Retired everywhere: 99.1%, 95.74% and the expectation of 96.0 to 96.5%** --- the middle figure was the frozen column mislabelled as a recompute, and it had travelled through four files.

- **A second validated reconstruction, beside W1: the published city index.** EPA Punjab's city headline is **`round_half_up(mean of its published station AQIs)`** --- exact in **435 of 435** hours, MAE 0.000, 17 October to 10 December, with 13 of those after the hold-out line and all exact. An index computed from the **mean concentration** instead scores 3.9% exact with MAE 16.0 and errors to 92 points, so the order of operations is the whole of the difference. Zero parameters are fitted. One tie in 435 hours (27 November 19:00, mean exactly 220.5, published 221) rounds up, which is what separates half-up from banker's rounding. Averaging a piecewise-linear index is not the method the US EPA publishes, and EPA Punjab does not say which it uses.
- **The scored set has two arms, because the portal's own metadata is incomplete.** It publishes `n_stations` on only 331 of 542 matched Lahore city-hours. On **251** it states a count and ours equals it; on a further **184** it states none and we hold the whole registered eleven-station network. Requiring the stated count would have discarded most of the evidence for a reason that has nothing to do with our data, so both arms are scored and reported, and the app falls back the same way.
- **The objection that the restriction rather than the rule produces the 100% is answered by the control.** Accuracy degrades monotonically with completeness: all eleven stations **435 of 435 exact**; one station short **44.4%** at MAE 2.8; more than one short **11.1%** at MAE 43.6; short of a count the portal did state **7.5%** at MAE 11.5. A filtering artefact would not degrade in order.
- **The 500 cap propagates into the city headline.** Because the mean is taken over already-truncated values, **181 of the 435 city-hours (41.6%) average in at least one station published at 500**. The effect is heavily skewed and no single statistic describes it: **median 2 points, upper quartile 24, ninetieth percentile 52, maximum 113** (22 November 01:00: published 444, estimated 557). **73 hours (16.8% of all scored) understate by 10 points or more, 21 by 50 or more, and in 19 the published figure sits in a lower band than the estimates imply** --- the band being what drives public advice. The understatement scales with the number of capped stations: one moves the headline by a median of 1 point, five by 57, seven by 108. Magnitudes inherit the unvalidated PM10 top band caveat above. **They are also a lower bound rather than an estimate**: where nine or ten stations are capped the concentrations exceed the plausibility bound, the estimate is refused, and the hour records as no understatement at all. Verified on Lahore only, because Lahore is the only multi-station city whose stations we hold.
- **Both findings are shown in the app the same way, and neither changes a published number.** A station answer adds one labelled line when a gas on the published table out-reads what the portal printed; a city answer adds one labelled line when the mean averages in capped stations. Each is written by code from the numbers (design rule 2), and the city line is **silent unless the hour reconstructs exactly** --- a short station set, no capped station, an estimate past the plausibility bound, or a rounded mean that does not reproduce the published figure all suppress it, so a fourth unannounced portal change removes the line rather than making it lie.
- **Closed off, not pending: the non-Lahore table question cannot be settled from this archive.** Of 18,807 `punjab_epa` city-hours, the **925 that carry concentrations are all Lahore**; the other 35 cities store an AQI with no pollutant values, so there is nothing to recompute from. It needs a station-level feed for another city, or the EPD daily PDFs for non-Lahore stations.
- **The binding constraint on all of this is capture, not method.** At well under half of calendar hours collected, only 251 of 542 matched Lahore city-hours could be used, and the gas-rule hold-out took three days to yield one decisive hour. `powercfg /change standby-timeout-ac 0` plus `schedule` remains the single highest-value fix. Records: `claude/30`, `claude/31`, `claude/32`; reproduced end to end by `scripts/w1_rescore_2026_12_10.py`.

**Update 11 December 2026: both reconstructions tested outside Lahore, the daily calendar reproduced, and a five-week-old caveat corrected** (`docs/research/portal-reconstruction-2026-12-11.md`, `claude/34`).

- **W1 re-scored to 11 December, after reproducing 10 December exactly: 99.75% [99.58, 99.89], MAE 0.008, on 5,148 station-hours below the cap; city index 439 of 439.** No new decisive gas hour.
- **Station table outside Lahore**, live page of 11 Dec 12:00 PKT: **66 of 67** non-Lahore stations exact, 67 of 67 within a point, 39 cities, on a table fitted on Lahore alone. The question recorded above as closed off on 8 December now has a route: the network collector (§1.4). One hour is a first look.
- **City index outside Lahore, and the rule refined:** all 39 published city AQIs reproduce as the rounded-half-up mean **over the stations reporting that city's own latest published hour**. A single province-wide "newest hour" reproduces 37 (Gujrat and Rahim Yar Khan had only an hour-old station, and the portal published it); averaging every listed station reproduces 34, failing the five cities that had an hour-old station beside a current one. The app already averages one hour's rows. **A freshness limit also shows:** a city whose only station was three hours stale is on the station map and absent from the city ranking, so the cut-off lies above one hour and at or below three.
- **The portal's daily calendar** (`/api/aqi-calendar-data`, 41 districts, from 1 October 2025) **is the rounded-half-up mean of the 24 hourly city AQIs of the Pakistan calendar day: 62 of 63 Lahore days exact** (9 Oct to 10 Dec); the miss is the one day it reports 10 stations; UTC days give 2 of 63. Three published quantities now reproduce from one order of operations. That order puts the daily figure a median **21 points above** an index of the daily mean concentration (95% CI 15 to 27), in a different band on 8 of 41 days --- a mechanical consequence of averaging indices rather than concentrations, not evidence of overstatement, but a measure of what the undocumented choice of order is worth. The calendar also dates **a change in Lahore's network from 29 stations to 11 on 11 May 2026**.
- **The portal's support page states the AQI is the highest of six sub-indices** (read live 11 Dec 07:23 UTC; the same in EPA Punjab Order 355 of 1 October 2025). Since 12 November it is PM-only whenever PM is reported (28 of 28 decisive hours name PM). The portal publishes a method and departs from it.
- **Correction to the 2 December entry above: the PM10 401--500 band is validated up to the cap**, not "itself unvalidated": 242 of 242 PM10-dominant station-hours at AQI 401--499 (PM10 550--649) and 414 of 414 at 301--400 reproduce exactly. What is assumed is only the slope above 500, which no published value can test. The EPD bulletins print no PM10 above 400; the 2025 style-A bulletins print AQIs above 500 but were parsed without concentrations, and the archived run stops at 2 December 2025.
- **The EPD bulletins agree a year earlier:** the rounded mean reproduces the printed Lahore average on 10 of 10 complete style-A days (22 November to 2 December 2025).
- **Checked independently before being recorded.** Every figure in this entry was re-derived from the raw archive by a reviewer with its own code, and the day's diff was read. The headline numbers reproduced; the city rule above was corrected from a wrong first wording; the daily comparison was re-framed; and four defects in the day's own code were found and fixed, the most serious being that the new Lahore guard test could be bypassed and that `scripts/recover_archive_rows.py` --- the project's data-loss check --- would have raised `KeyError` the first time the newly scheduled network collector committed a presence file.
- **W1's exactness depends on the rounding, and the figure must be quoted with it.** `aqi.py` rounds concentrations with Python's `round()` on a binary float; 1,202 of the 5,148 scored hours (23%) sit where that differs from exact decimal half-up, and the same code with decimal rounding scores about **99.5%** against **99.75%**. The shipped behaviour fits the portal better, which is weak evidence the portal rounds the same way.
- **Afternoon, 11 December.** The US EPA's May 2026 reporting guide (EPA-403/B-26-003) computes AQI values above 500 on the same slope as 301--500 and reports a multi-monitor area's **highest** monitor; Punjab caps at 500 and averages. Airlume's above-cap estimate is therefore the EPA's prescribed method, not an ad hoc extrapolation. Page references (14, 15, 24) to be checked by eye before citing. A follow-up email to EPA Punjab is drafted (`docs/emails/punjab-epa-followup-2026-12-11.md`) asking about the archive, the calendar data and the method, with a right of reply before publication.

**Update 17 December 2026: weekly re-score, the gas-rule hold-out answered five times, and the portal's published city figures turn out to be provisional** (`scripts/portal_revisions_2026_12_17.py`, `claude/38`).

- **W1 re-scored to 17 December 19:00 PKT, after reproducing 11 December exactly: 99.74% [99.58, 99.88], MAE 0.008, on 5,436 station-hours below the cap**; Lahore city index 464 of 464. **The hold-out holds 555 station-hours and 5 decisive hours, and the dated gas rule is exact on all five** (the published table alone would be off by 7, 14, 27, 20 and 64; four are evening CO hours). The portal's own label named a gas in 0 of 32 decisive hours from 12 November.
- **Outside Lahore over six days**: station table **1,674 of 1,680 exact (99.64% [99.39, 99.81]), all within a point, 68 stations in 40 cities**; city index **837 of 837** with first-read station values (below).
- **The published Lahore city figure is revised after publication**: 132 of 1,484 city-hours (8.9%) end at a different value from the first published, median change 6, largest 69, 9 in a different band. With all eleven stations held, the city value of the same read is exact in 442 of 442 hours; with ten, the first-published value is exact in 62 of 96. The portal publishes the mean of the stations reported so far and revises it as late stations arrive. Paper 1 should report the first-published figure as what the public saw.
- **Archive defect, open for decision**: `archive.export` keeps the last read of a key, so revisions overwrite first-published values, and on 11, 13 and 15 December 12 network station rows were overwritten by mis-stamped later reads (7 of 7 checkable equal the next hour's city figure). Those 12 rows are the 12 network city misses. Recoverable from git. Proposed: keep the first read in `readings`, the last in `city_hourly`, and write every replaced value to a `revisions` table. Nothing cut; the decision is Aftab's.
- **Capture since 12 December: 18.5% of Lahore calendar hours, no night hour, no run on 14 December**; the collector runs every hour whenever the laptop is awake.

**Exit criterion for Phase 1:** 48-hour soak passes with no missed runs; EPD backfill extracted and spot-checked; data-quality report generated; AQI harmonisation tested.

### 1.8 Collection coverage and secret hygiene (added 31 October 2026)

**Measured coverage of the Punjab EPA station archive (31 Oct 2026).** 14 Oct 04:00 to 31 Oct 09:00 UTC: 2395 of 4554 expected station-hours (52.6 percent); 229 of 414 hours have any data. Two causes: the 24 Oct to 28 Oct outage (110 empty hours, permanent, the portal exposes current readings only) and the laptop collector not running 28 to 30 Oct (Windows battery defaults, fixed 30 Oct in `schedule.bat`). In the stable window 15 Oct 06:00 to 24 Oct 02:00 UTC (212 hours), 8.0 percent of station-hours are missing, by station 4.2 to 9.9 percent (Gulberg III highest, not an outlier). The earlier 4.5 percent figure belongs to the 210-hour W1 sample only. Missing values are shown as missing, never filled (design rule 6).

**Secrets.** On 30 Oct a screenshot exposed the Groq key; it was revoked and verified dead, then a replacement exposed in another screenshot was also revoked. `scripts/check_secrets.py --live` now tests that a key authenticates without printing it. Procedure from now on: the key is moved from clipboard to `.env` by a one-line command and is never shown or committed. The Actions-only GitHub token used by cron-job.org was regenerated on 31 Oct and verified (test run 204); it now expires 30 Nov 2026, so it must be regenerated again by 27 Nov.

**Out-of-archive windows (added 1 November 2026).** A question whose time window lies outside the hourly archive is answered with a sentence stating what the archive covers, not with a generic no-data message; a window that starts before the archive is answered and flagged as partial. Implemented in `resolve.window_coverage` and `Store.archive_bounds`; the model never sees or writes the message. Resolves the q024 finding (benchmark v0, 30 Oct). City-level questions (other cities, city overview, two-city comparison) about a past window are likewise answered from the stored city-level hourly series for that window, with the window and the hours of data stated, instead of from the current value.

**Archive merge loss found and repaired (6 Nov 2026)** (`docs/research/archive-merge-loss-2026-11-06.md`). Both collectors fetch every source and so write the same month files. The laptop's `git pull --rebase -X theirs` (and the cloud's `-X ours`) threw away the other side's conflicting rows, deleting **7,215 committed rows** between 24 Oct and 6 Nov: 5,520 CAMS forecast rows, 1,052 city-hour rows, 272 EPA forecast rows and **371 station rows**. Every row is still in git history. Fix: `.gitattributes` gives `data/archive/**/*.csv` git's union merge, and `archive.load_all` drops duplicate keys. `scripts/recover_archive_rows.py` restores the lost rows. **The 110-hour station gap is really 76 hours** (25 Oct 12:00 to 28 Oct 15:00 UTC): the cloud had collected 24 Oct 02:00 to 25 Oct 11:00, and the laptop's first push on 28 Oct deleted it. After the restore: 3,294 station rows, 313 of 561 hours, 53.4% of station-hours. **Night gaps:** since 30 Oct the laptop collected on 4 to 13 hours a day. `schedule.bat` adds `-WakeToRun`; the reliable fix is mains power with sleep set to Never. The Lahore city series is complete (690 of 690 hours), and from 6 Nov it also carries the portal's city-level PM2.5 and PM10 from the page's 7-day snapshot, back-filled a week on every round. The 17 Oct 03:00 hour is present.

**Exit:** coverage figures in the report come from the archive, with window and cause stated; no key outside `.env`.

## Phase 2 --- The 3D Map View (Weeks 3--4: 27 Oct -- 9 Nov)

**Goal:** the city on screen, driven by real data, with every view the language layer will later need.

### 2.1 Basemap

- CARTO basemap with the free key (`light` style since 10 Nov 2026, to sit on the cream interface; `dark` before). Fallback: Protomaps PMTiles extract of Lahore. Second fallback: no basemap, OSM district polygons only.

```bash
pmtiles extract https://build.protomaps.com/<latest>.pmtiles lahore.pmtiles \
  --bbox=74.15,31.35,74.60,31.70 --maxzoom=14
```

### 2.2 Station columns

- deck.gl `ColumnLayer`: height and colour by AQI on the **official US AQI bands**, labels and tooltips.

### 2.3 Time animation

- Play/pause, scrubber across 24 hours, 7 days or 30 days. **Done 15 Oct**, in the "Hourly readings" tab: a window selector (24 hours / 7 days / 30 days), a scrubber over the hours actually collected in that window, and a play toggle that steps one hour at a time and wraps. The animation runs inside a Streamlit fragment, so a tick redraws only the map rather than re-querying the store and rebuilding the page. The frame counter states the position ("hour 7 of 10") because the number of frames is the number of hours collected, not a fixed 24.

### 2.4 Wind layer

- Wind arrows from Open-Meteo, shown as context and labelled as correlation, never cause.
- **Prefer the stations' own wind. Done 15 Oct.** The portal's embedded snapshot carries `wind_speed`, `wind_direction`, `temperature` and `humidity` *per station*, hourly, from the same request we already make (`docs/research/portal-snapshot.md`), and those columns are now stored. The layer draws from the monitors themselves rather than interpolating a ~45 km model cell; Open-Meteo stays the source for cities with no EPA station.
- **Direction convention, pinned by test.** The portal reports the meteorological convention --- the direction the wind blows *from*. An arrow on a map reads as motion, so it is drawn towards `direction + 180`, while the label keeps the "from" wording people quote. Reversing this would be invisible on screen and wrong in every figure in the report.
- Arrow length is proportional to speed with a floor, so a calm station still shows its direction instead of vanishing. Stations without wind are omitted rather than drawn at zero, and the whole layer is omitted when no station has wind. Arrows render beneath the columns so they never hide the value they are context for.

### 2.5 View types

- Ranked city view, single-station focus, split-screen comparison, time series, calendar strip.
- **A plain 2D ranked bar chart beside every 3D view, and a top-down toggle.** 3D columns in perspective make heights hard to compare --- near columns hide far ones and distance shrinks them --- so exact comparison always happens in 2D, while 3D provides spatial context. *(Fixes W10.)*

### 2.6 Coverage map --- a finding in itself

- Draw 3 km and 5 km buffers around each station over Lahore's neighbourhoods and population.
- Report the share of the city's area and population more than 5 km from any monitor. **Both done 15 Oct** (`docs/research/population.md`).

| | Area | Population |
|---|---|---|
| Mean distance to the nearest monitor | 4.93 km | **4.31 km** |
| Within 3 km | 23% | 32% |
| **Beyond 5 km** | 44% | **33% --- 4.67 million people** |

- **The headline figure for the report: 4.67 million people in Lahore live more than 5 km from an air-quality monitor.** People are better covered than the average square kilometre because the eleven stations sit in the built-up city while the bounding box includes farmland. Both numbers are kept, because they answer different questions, and the report never says "coverage" without saying which.
- Population is WorldPop 2025 at 1 km (CC BY 4.0), cut to Lahore once by `scripts/extract_population.py` into a 72 KB committed CSV, so nothing at runtime needs `rasterio` or GDAL.

**Exit criterion for Phase 2:** all six views render from real data at 30 frames per second or better; coverage statistics computed.

**Phase 2 status, 15 Oct: met, with one measurement outstanding.** 2.1--2.6 all render from real data and the coverage statistics are computed for both area and population. Frame rate has not been measured; it belongs to E6 in Phase 5, and with eleven columns over a 1 km grid there is no reason to expect trouble, but it is not yet a measurement and is not claimed as one.

## Phase 3 --- The Language Layer (Weeks 5--7: 10--30 Nov)

**Goal:** a sentence in, the right map out --- and a way to prove it.

### 3.1 Schema

- Implement the view-intent schema in Pydantic. Keep it flat; every field required, optional fields as null-unions --- the shape that works unchanged on Groq strict mode and Gemini.
- **Schema and prompt frozen at v5 (6 Nov 2026)**, from groups 2 to 7 of the 2 Nov classmate run (`docs/benchmark/v1-packet-2026-11-06.md`).
  - `city` is null when no city is named.
  - For right now, `latest` means *how is it*, and `max`/`min` mean *where is it worst or cleanest*.
  - New aggregation `hour_of_day`.
  - A clarify always wins over in_scope false (`ViewIntent.response_kind()`).
  - "When will it improve" is a forecast question.
  - Own location and villages get a clarify; a ranking never needs one; "kal" with an unclear tense is asked about.
  - The prompt text is part of the router's cache key.
  - Code: a "how is the air" question gets the city figure, the station spread and the advice for the city level; a named city in a city overview is answered for itself first.
  - 11 new tests. No further change to the form before submission.

### 3.2 Benchmark --- built and frozen before the model is wired in

- **60 test questions**, 10 per class, including 8 out-of-scope items, each annotated with its correct form.
- **10 ambiguous questions**, each annotated with the clarifying question expected and the options it should offer.
- **10 short follow-up dialogues** (two or three turns each), annotated with the correct form at every turn.
- **20 development questions**, kept separate, used for tuning.
- **20 Roman-Urdu questions** ("aaj Gulberg ki hawa kaisi hai?"), promoted from stretch. *(Reduces W12.)*
- **Blind authorship:** two or three classmates write about half of the 60 test questions *without seeing the schema*, so the test is not shaped to fit the system. *(Fixes W2.)*
- **Second annotator:** another person independently writes gold forms for 20 questions; report agreement (Cohen's kappa per field) and resolve disagreements by discussion. *(Fixes W2.)*
- **Camera scored in categories**, not exact numbers: level (city / district / station) and rough direction (N, NE, E ...). *(Fixes W5.)*
- **Freeze the test set in week 5. Never tune on it.**
- **Benchmark v1 replanned 6 Nov 2026** (`docs/benchmark/v1-packet-2026-11-06.md`; review of 4 Nov):
  - v0 and the 62 classmate questions are development data;
  - v1 = a fresh naturalistic Part A (60 to 100 questions from new classmates, the same sheet) plus Part B (30 constructed questions covering `metric`, `threshold`, `compare_to` and `other_city`; questions written by Claude, labels by humans only; reported separately, never pooled);
  - Kiran annotates everything, and Tehreem the in-scope rows and Part B, for kappa;
  - Aftab adjudicates by rule;
  - scored once, around 16 Nov.
  Annotator guide version 3.
  - **Update 17 Nov 2026:** Part B annotated (Kiran's first sheet unusable, redo accepted; Tehreem's accepted) and adjudicated by rule; the proposed gold is `partB-gold-2026-11-17-PROPOSED.csv`, frozen on Aftab's approval. New convention 17 ("this week" is `last_7_days`); known schema limit: `compare_to` cannot say `last_month`. Part A is not yet collected, so the scoring date moves from 16 Nov to when Part A is labelled (18 Nov at the earliest). Memo `docs/benchmark/partB-adjudication-2026-11-17.md`.
  - **Part B scored once, 17 Nov 2026:** gpt-oss-120b, prompt v5, 25 of 30 = 83.3% [66.4, 92.7]; English 17 of 19, Roman Urdu 8 of 11 (gap +16.8, [-10.5, +47.0], includes zero); scope 30 of 30; stub 9 of 30. Reported separately from Part A; n = 30 is a schema-coverage set, not a population estimate. Prompt v5 unchanged.
  - **Part A started and first-looked, 17 Nov 2026.** 40 fresh classmate questions typed in (`airlume/eval/benchmark/classmate-raw-2026-11-17.jsonl`; d001 to d020 from Kiran's document, d021 to d040 from a second sheet written by several classmates, authors not named), against a target of 60 to 100. Run through the real router (gpt-oss-120b, prompt v5, frozen) on 17 Nov: 30 answered, 3 clarify, 3 out of scope, 2 unknown area, 2 forms rejected by the validator (`17:00`, `2026-07` in date fields). **No gold exists, so this is not a score.** One unblinded reading by Claude: 18 of 40 clearly right (45%, Wilson [31, 60]), 22 of 40 (55%, [40, 69]) with partial answers counted; indicative only. Failure classes: two-place comparison, no field for it (6); windows the form or the 40-day archive cannot hold (5); rejected time values (2); wrong city in the sentence (3, answer-layer, fixed); others. Memos `docs/benchmark/partA-first-look-2026-11-17.md`, `partA-stub-run-2026-11-17.md`, `partA-model-run-2026-11-17.md`.
  - **Protocol kept (17 Nov):** prompt v5, the schema and the router stay frozen because Part A is the test set. The failure classes are hypotheses for a prompt and schema v6, to be tested on questions nobody has seen, with v5 and v6 reported side by side; Part A cannot evaluate v6. Still to do for Part A: more questions (d041 onward), independent annotation (not Kiran for his own 20; Tehreem proposed, Aftab adjudicating), `check_annotation.py`, adjudication, freeze, one scoring run per model. **Open decision:** when the model's form is rejected, the live app falls back to the rule-based stub, which gives a generic answer; asking the user to rephrase would be better (a router change, not made).
- **Materials ready (14 Oct):** `docs/benchmark/classmate-questions.md` (printable sheet, 20 questions per classmate, blind to the schema, with Roman-Urdu and out-of-scope minimums) and `docs/benchmark/annotator-guide.md` (field table and ten agreed conventions for the second annotator; kappa per field).
- **Status (14 Oct):** benchmark v0 (90 items) is a *development* set --- the router prompt was revised after reading its failures, so its scores are optimistic. The frozen v1 set (classmate items, second annotator) is what the report's headline number comes from; the prompt is not touched after the freeze.

### 3.3 Model router and caching

- Primary: Groq `gpt-oss-120b`. Fall through on rate limit to `gpt-oss-20b`, `qwen3.8-27b`, Gemini Flash-Lite, then local Ollama.
- **Temperature 0 on every call**, so answers are as repeatable as the provider allows. *(Part of the fix for W6.)*
- Cache every call by prompt hash in SQLite; repeated runs cost nothing.
- Keep prompts short: Groq's limit is tokens per day, so a 400-token prompt gets four times the calls of a 1,600-token one.
- **What the first live calls taught (14 Oct):** Groq's strict `json_schema` mode rejects the schema Pydantic emits (`$ref`, `default`, `title`), so the router sends a flattened strict copy (`strict_schema()`), with `additionalProperties: false` and every field required; `gpt-oss` reasons before it answers and the reasoning counts against the output cap, so the cap is 2,048 with `reasoning_effort: low` (a 400-token cap returned empty output). Free-tier limits are 8,000 tokens per minute and a daily cap: the router sleeps for Groq's stated retry time on the per-minute cap and fails fast on the daily one; the benchmark caches single runs so an interrupted run resumes. A full 90-item run costs about 140k tokens and ~15 minutes.
- **Prompt frozen at v3 (15 Oct). Results on benchmark v0 (dev set): stub 45.6%; 120b v1 66.7%; 20b v2 81.1%; 120b v3 88.9% (CI 82--96%); 20b v3 88.9% (CI 82--94%).** The two model sizes tie, so the small model is a valid fallback. Full table and failure analysis: `docs/research/e1-results.md`.
- **First result, prompt v1, `gpt-oss-120b`: 66.7% pass (95% CI 57--77%) against the stub's 45.6%.** Failure groups: station names not placed in `area` (8 items; the prompt only mentioned neighbourhoods), "worst right now" read as `max` (3), wrong AQI thresholds for band words (2), districts treated as out of scope (1), comparisons unflagged (6), follow-ups not inheriting the previous form (7). Prompt v2 states a rule per field, lists the 40 cities and the Punjab bands, and gives five worked examples; re-scored next.
- Log model id, timestamp, prompt and response for every call --- free model ids change without notice, and the log is what makes the evaluation reproducible.

```bash
ollama pull qwen3:8b
```

### 3.4 Validation, dates and refusals

- Schema validation; date-label resolver in Asia/Karachi; refusal templates for street-level, causation, medical, and pre-archive history questions.

### 3.5 Integration

- Form, then query, then data, then view, then camera flight. **This is the week the two halves of the project become one product.**

### 3.6 Answer text

- A short sentence generated **from the query result only**, never from the model's general knowledge. Factors such as wind are worded as "possible factors", never as causes.

- **Answer-layer fixes, 17 Nov 2026** (found by reading the Part A answers; neither changes the form the router returns, so the router's benchmark score is unaffected; 276 tests pass): (1) a comparison in which one city has no recent data now names that city ("I have no recent AQI reading for Karachi, so I cannot compare them right now") instead of "one of the two cities"; (2) a form that names a city and chooses the city overview is answered for that city, not with the worst city in the country (a Lahore question had been answered "Vehari had the worst air"). Still open: "which day" questions give the maximum but not the day.

- **Answer-layer fixes, 20 Nov 2026** (found while building Experiment A; router, schema and prompt v5 untouched, so the benchmark score is unaffected): (1) modelled CAMS rows no longer reach answers as measurements --- `latest_city_values` takes the latest hour among measured rows only (with the 20 Nov archive, "Is the air clean in Lahore?" had answered 182 from CAMS where the EPA measured 221); (2) a city named in a "right now" question with no reading gets "I have no recent ... reading for Karachi" instead of the worst city in the country. Still open, for Week 2 of the extension: readings of any age called "right now"; a zero count of hours above a threshold prints no number; "better than yesterday" for Lahore drops the comparison.

### 3.7 Show-the-query toggle (added)

- A "Show the query" switch under every answer displays the filled form as a readable card: metric, area, time window (resolved to real timestamps), aggregation, view and camera.
- Fields resolved by code rather than the model are marked, so a viewer can see exactly where the model's job ends.
- **Why it matters:** contribution C1 is a rubric that scores these fields. This toggle lets an examiner watch the rubric's input being produced, live.

**Exit:** the toggle shows the correct form for every benchmark question replayed in the app.

### 3.8 Clarifying questions (added)

- When a request has more than one reasonable reading, the model fills `clarify` instead of guessing: a one-line question and two or three tappable options.
- Triggers: a place name matching both a station and an area ("Gulberg"); a missing time ("how bad was it?"); a metric that could be PM2.5 or the AQI.
- The chosen option is merged into the form and the question runs normally.
- **Scoring:** clarification precision (asked when it should) and recall (never asked when the question was clear), on the 10 ambiguous items plus the 60 clear ones.

**Exit:** clarifications appear for the 10 ambiguous items and for none of the clear ones on the development set.

### 3.9 Follow-up questions (added)

- The app keeps the last confirmed form. A follow-up ("and yesterday?", "what about DHA?") fills only the fields that change and sets `context_ref` for the rest.
- Context is held for the current session only and never stored.
- A "start over" button clears it.

**Exit:** the 10 follow-up dialogues run correctly end to end.

**Exit criterion for Phase 3:** every question class works end to end in the app; refusals, clarifications and follow-ups behave correctly; the benchmark is frozen.

- **Status (14 Oct):** built. The app keeps the previous form in the session, routes a question only when it changes (Streamlit re-runs the script on every click, which otherwise fed a question back as its own follow-up), shows the last four exchanges in the sidebar, and has a *Start over* button that clears the context. The offline stub also handles short follow-ups ("and yesterday?", "show PM10 instead") by editing the previous form, so the demo degrades gracefully without the model.

## Phase 4 --- Forecasting and Validation (Week 8: 1--7 Dec)

### 4.1 Persistence baseline

- "Tomorrow equals today", per station. Every model must beat this or the result is reported as a negative finding.

- **Built 15 Oct (early):** `store.forecast_errors_with_baselines` joins every scored forecast hour with two baselines on the same hour, and `forecast/skill.py` computes MAE, bias and skill = 1 - MAE(forecast)/MAE(baseline). The scorecard and a by-horizon chart live in the *Next 24 hours* tab. First 34 scored hours (14-15 Oct): EPA forecast MAE 33, bias +28 (too pessimistic); CAMS MAE 36, bias -17 (too optimistic); both skill 0.1 against "last value" --- barely better than repeating the current reading. Too few hours to conclude; the number to watch is skill after two weeks.

### 4.2 Forecast model

- LightGBM on lagged readings, hour of day, day of week and weather. Trained on history, tested on the most recent weeks only.
- **Add CAMS's own 5-day forecast as an input feature.** The model then learns to correct CAMS's local bias for each station rather than predicting from scratch --- a standard technique (model output statistics) and the most realistic route to beating persistence. *(Reduces W7.)*
- Expect the honest outcome to be "comparable to baseline" at 24 hours, and report it either way.
- **Result 6 Nov 2026** (`docs/research/forecast-seasonal-baseline-2026-11-06.md`; 252 test origins, split fixed on 1 Nov). Against persistence, per-band ridge is +0.22 [+0.05, +0.34] and per-band LightGBM +0.15 [+0.01, +0.26] over 1--24 h. **But "same hour yesterday" is +0.34, and beyond 3 hours no model beats it** (skill against yesterday: LightGBM +0.49 at 1--3 h, -0.01 at 4--8 h, -0.41 at 9--16 h, -0.61 [-1.54, -0.08] at 17--24 h). The test period is heavier smog than training (mean AQI 301 against 175). A one-weight-per-horizon blend of the last value and the same hour yesterday, fitted on training rows only, is the best overall (MAE 62.6 against 66.9 for yesterday and 100.6 for persistence; +0.06 [-0.02, +0.13] against yesterday); it is exploratory. Report skill against both baselines from now on. Whether the app shows its own forecast is not decided.

- **Update 17 Nov 2026 (`docs/research/forecast-models-v2-2026-11-17.md`).** The 6 Nov loss to "same hour yesterday" beyond 3 hours was diagnosed: the smog level rose past what 16 days of training origins contained (5.9% of training rows above 300, 54% of test rows), plus real overfitting (in-sample MAE 20, cross-validated 43, test 102 at 17 to 24 h). A relative-change target and stronger regularisation recover most of it (test MAE 102 to 65, yesterday 66). Five deep architectures (MLP, GRU, LSTM, TCN, N-BEATS-lite; 5-seed ensembles, one network for 24 horizons) were compared with LightGBM, ridge and both baselines on the fixed 27 Oct split and on two later splits (robustness only): all learned models beat persistence; none is consistently better than the others; on later splits all have positive point estimates against yesterday. Daily Model A was re-run with calendar-correct lags (the earlier table shifted by row, 55 of 657 rows wrong) and with winter folds: GRU +0.13 [+0.07, +0.18], LSTM +0.12 [+0.05, +0.19], LightGBM +0.07 [+0.01, +0.14] against persistence; GRU against LightGBM not distinguishable. The target day's ERA5 weather is a perfect-prognosis input, so daily skill is an upper bound. The earlier daily statements ("LightGBM wins", "+4%, intervals overlap") describe a different experiment and are superseded for the comparison.

- **Update 18 Dec 2026: the weather forecast and the CAMS forecast are inputs, as this section asked, and the result is served** (`docs/research/forecast-met-2026-12-18.md`, pre-registration `docs/research/forecast-met-preregistration-2026-12-18.md`, `claude/39`). Weather: the Open-Meteo Previous Runs forecast made two days before each hour, so it existed before every origin up to 24 h. Chosen on 30 Oct to 2 Dec, scored once on 3 to 17 Dec: against the 3 Dec model, -6.9 at 24 h [-13.0, -1.5], -5.2 at 12 h [-12.5, 1.1], -4.8 at 6 h [-10.8, 0.4], level at 1 and 3 h; against persistence at 24 h -8.5 [-18.1, -2.5] (the first 24 h win); against the portal -10.0 at 1 h [-15.7, -5.5], level at 3 and 6 h. An 80% range (quantile boosting plus split-conformal widening) held 67 to 82% on the hold-out, under the 80% target at 12 h, and the app says so. Served with an automatic fallback to the 3 Dec model when the weather forecast is incomplete; collected hourly by both collectors (`weather_forecast` table). The earlier expectation of "comparable to baseline at 24 hours" is now beaten on 15 days, which is short: re-score weekly.

- **Website for the forecast (18 Dec 2026).** A one-page site (`docs/site/`) shows the current AQI, the served forecast with its 80% range beside the portal and CAMS, the week, the stations, the hold-out accuracy and the method with its limits; data from `scripts/build_site_data_2026_12_18.py`. Private until the EPA's redistribution answer; then a candidate for the public deployment in Phase 6, beside the Streamlit app.
- **Update 18 Dec 2026, afternoon: how far the forecast result holds** (`docs/research/forecast-met-robustness-2026-12-18.md`, exploratory, not pre-registered). On the same hold-out rows, Diebold-Mariano tests (Harvey-Leybourne-Newbold correction) with a Holm correction across the 23 hold-out comparisons: the 1 h win over the portal holds (Holm p < 0.001; daily-means p 0.0015), and holds for a model that never sees the portal's forecast (`gbm_met` 18.1 against 28.0, daily p 0.002); the 24 h gains over the 3 Dec model and persistence are suggestive, not settled (unadjusted p 0.03 to 0.04, Holm about 0.40), though the gain over the 3 Dec model is negative in all seven weekly folds. Prepared, to run on the laptop: `scripts/forecast_era5_leakage_2026_12_18.py`, which reruns the protocol with ERA5 in place of the two-day-old forecast to measure how much observed weather would have flattered the score. Next: score the frozen model live through February as a second hold-out; pre-register an adaptive conformal range.
- **Update 19 Dec 2026: the look-ahead shortcut measured** (`docs/research/forecast-era5-leakage-2026-12-18.md`, exploratory). Rerunning the protocol with ERA5 reanalysis weather in place of the two-day-old forecast lowers 6 h MAE by 6.4 to 10.8 AQI points (served model 8.0 [4.0, 12.4]) and 3 h MAE by 1.9 to 3.7, with no gain at 1 h or 24 h (3 to 13 Dec, 11 to 12 days). A study using observed weather would therefore overstate short-range skill by more than the honest weather gain. This becomes a methods point in the paper; the two-day-old forecast stays the design rule.
- **Website redesign (18 Dec 2026, afternoon).** From a design study of large data sites, an audit of the first version (12 ranked problems, `docs/site/ux-audit-2026-12-18.md`) and a written spec (`docs/site/SPEC-v3.md`): an ordered band palette (the heat map was unreadable without one), a rebuilt week heat map with peak and typical-hour summaries, a band-coloured hero with the portal's health advice, a shorter accuracy section with the significance results, a larger 3D view and a ranked station list, Roman Urdu throughout, and transitions that switch off under reduced motion. Still private.
- **Website review loop (24 Dec 2026).** Four rounds of review by three reviewer agents (design and motion, UX and accessibility, charts and honesty) with fixes between rounds; scores rose from 2.5 to 3.3 as served (the page crashed on a null station reading) to 8.0 to 8.3 (`docs/site/review-loop-2026-12-24/`). The page now survives missing data, says "500+" and "at least" at the portal's cap, leaves stale stations out of the ranking, and has transitions and hover that switch off under reduced motion. The build script writes strict JSON. Still private; nine minor defects open.
- **Update 24 Dec 2026: prospective test and Paper 1.** The frozen 18 Dec forecast, scored on 18 to 24 Dec as planned before scoring (`docs/research/forecast-prospective-preregistration-2026-12-24.md`), keeps its 1 h win over the portal (-11.7 [-15.2, -7.9]) and shows no 24 h gain on the new week; pooled over 3 to 24 Dec the 24 h gains stay suggestive, not settled, and the 80% range held 73% to 82% (84% to 86% on the new days). Paper 1, the audit of the portal's AQI, is drafted in full with four figures and checked by an independent re-derivation (`docs/paper/`). Nothing in the plan is cut; Papers 2 and 3 remain as planned.
- **EPA Punjab contacted (24 Dec 2026).** The data-use and method email was sent with Dr Rimsha in Cc. Public release of the archive, the site and Paper 1 waits for the answer.

### 4.3 CAMS-vs-ground validation (C4)

- Pair each station reading with the CAMS value for the same hour.
- Report MAE, signed bias, correlation, per station and by hour of day. Published whatever it shows.
- **Framed as agreement, not error:** station instruments are uncalibrated and sometimes offline, so C4 measures how far model and stations agree, not how wrong CAMS is. Report each station's uptime, and cross-check against the US Consulate monitor where available. *(Handles W9.)*
- Comparisons use harmonised AQI from 1.7 only.
- **Built 16 Oct; preliminary run on 30 hours** (`airlume/validation.py`, `scripts/cams_validation.py`, `docs/research/cams-validation.md`). Concentrations are compared directly; AQI only on the portal's own scale, PM-only on both sides because CAMS has no gases; 95% intervals from a block bootstrap over hours. First results: CAMS reads PM2.5 **about 20 ug/m3 low** for the city mean (CI -28 to -4, r 0.70), almost entirely at night (bias -0.1 over 10:00--19:00 PKT, -28 overnight); it **does not track PM10** (bias -78, r -0.16), consistent with coarse local dust missing from the model; per-station bias ranges from -52 (Multan Road) to +18 (Wagha). Correlation peaks with CAMS shifted 1--2 hours later (0.83 against 0.70); our timestamps were checked and are not the cause; not corrected, since the difference is not significant on 30 hours and the bias does not move with the shift. **Final run on two weeks, about 29 October.** The US Consulate cross-check needs an archivable source (WAQI is display-only). **Re-run 6 Nov 2026 on 313 hours** (restored archive): city-mean PM2.5 MAD 61.1 [48.5, 75.5], bias -57.7 [-73.2, -44.0], r 0.68; PM10 bias -191.7; per-station PM2.5 MAD 27.8 (Gulberg III) to 102.5 (Multan Road). The bias has grown with the season (-20, -48, -58). The sign of the best lag has changed between runs, so no timing offset is claimed.

### 4.4 City-level comparison across Pakistan (core)

- Every monitored city appears on the country view as one column: its city-level AQI, with a per-city time series and ranking.
- Punjab cities come from the EPA portal; Islamabad, Karachi, Peshawar and Quetta from OpenAQ where Phase 0 confirmed archivable coverage, otherwise shown from WAQI for display only and excluded from every analysis and published file.
- Country-level question classes: *"which city is worst today?"*, *"compare Lahore and Faisalabad this week"*, *"which city improved most this month?"*
- Each city card states its data source and station count, so a one-station city is never read as precisely as Lahore.
- Lahore remains the only city with intra-city 3D detail; clicking any other city shows its city-level record, not an invented neighbourhood map.

### 4.5 Where should the next station go? (added --- contribution C7)

- Build a grid of candidate sites over Lahore, using OpenStreetMap land use to exclude rivers, the airport and restricted areas. **Done 15 Oct** at 1 km spacing, matching the population raster rather than the 500 m first planned: candidates are the populated cells themselves, so no site is proposed where nobody lives. Ten cells are excluded (seven airport, two military, one water). **Caveat recorded:** only closed ways become exclusion polygons, multipolygon relations are not assembled, so the Ravi river is under-caught and a site proposed near it should be checked by eye.
- For each candidate, compute the population brought within 3 km and 5 km of a monitor that is not covered today, using WorldPop or census population layers (both free). **Done 15 Oct** with WorldPop 2025 at 1 km.
- **Second criterion: proximity to likely sources** --- major roads and industrial land use from OpenStreetMap --- combined with population in a weighted score. Report results for both the population-only and combined versions. **Done 15 Oct**, and the comparison is itself the finding: population-only brings **3.15 million** people within 5 km (underserved share 33% -> 11%); blending in source proximity at weight 0.3 brings 2.35 million (33% -> 16%) but puts every proposed monitor within 200 m of a major road. Weighting towards sources costs roughly 800,000 people of coverage. Which is right depends on whether the network is meant to measure *exposure* or *emissions*, so both are reported and neither is picked. *(Reduces W8.)*
- Describe it in the report as a **coverage-maximising heuristic** and state what it ignores: pollution gradients, official siting rules (Punjab follows US EPA siting criteria) and land access.
- Greedy selection: choose the best site, update coverage, repeat --- giving a ranked list of the next five stations and the coverage each adds. **Done 15 Oct on area coverage** (`recommend_stations`, shown in the app): the five together cut the mean distance from 4.93 km to 3.54 km and the share of the built-up area beyond 5 km from 44% to 18%, with the gain per station falling from 0.57 km to 0.13 km. That falling curve is the result worth reporting; the coordinates themselves are provisional, because the population, land-use and proximity-to-sources criteria below are not yet applied.
- Show the proposals on the map as hollow columns, distinct from real stations.
- Compare the ranking with the locations recommended in the 2022 ISPRS Lahore study [8] and discuss agreement and difference. **Done 15 Oct as a method comparison** (`docs/research/population.md`). **A numeric overlap is not possible from the published record:** the paper gives no coordinates, its nine sites appearing only as markers on a map, and digitising them would be accurate to no better than 1--2 km. Method, criteria and count are compared instead. The substantive finding is that their criteria (commercial hubs, industry, traffic, drainage) are source-led while ours are exposure-led, which makes their work the closer analogue of our *combined* variant than of the population-only one; and that the three-station network which motivated their nine recommendations has since grown to the eleven we collect from, moving the question from "how many" to "are they in the right places".
- Wording: "recommended for consideration", never presented as an official siting plan.

**Exit:** a ranked list of five sites, with population coverage before and after, shown on the map. **Met 15 Oct** --- both rankings, with population before and after, exclusions applied, shown in the app. The ISPRS comparison is done as a method comparison; a numeric overlap would need coordinates the paper does not publish, and asking its authors is the honest route to those.

### 4.6 Lowest-AQI window today (added)

- From the 24-hour forecast, find the contiguous two-hour window with the lowest predicted AQI. **Done 15 Oct** (`airlume/forecast/window.py`, shown in the "Next 24 hours" tab for both relayed sources).
- **City-level, not per-station.** The original wording ("for the nearest station") assumed a per-station forecast. Neither source has one: the portal publishes its 24-hour forecast for Lahore as a whole, and CAMS resolves to roughly one 45 km cell over the city. Naming a neighbourhood would imply a spatial precision that does not exist, so the answer names Lahore.
- Answer form: *"Lowest predicted AQI in Lahore over the next 24 hours: 16:00--18:00 on 15 Oct (around 119), from the EPA Punjab forecast."* Always with that source's own mean error beside it, or a plain statement that there is not yet enough scored history to know it.
- **Hours already past are excluded.** The portal's forecast still contains the hour it was issued in, so without this filter the "lowest window in the next 24 hours" can point at a time that has already gone --- which it did on the first live run. Pinned by test.
- A gap in the forecast series never becomes a window: only genuinely consecutive hours are considered, so a mean is never reported over times that were not adjacent.
- Never phrased as advice about going out, exercising or health --- only as a prediction. A test asserts the sentence contains no advice-like wording.

**Exit:** the "best time" question class answers from the forecast with its error shown. **Met 16 Oct, with the wording corrected.** In the benchmark the `best_time` class is *retrospective* ("cleanest time of day this week", "worst hour yesterday") and correctly answers from history; questions about the future are the `forecast` class. That is the class this exit really meant, and it was broken: a question routed to `view="forecast"` fell through to the station path and was answered with **current readings**. `nl/answer.py` now answers it from the stored forecasts --- each source's own latest issue, the mean, the peak and the lowest two-hour window, each source's measured error (or a plain statement that there is not yet enough history), city-level with the caveat stated when a station is named, and never phrased as advice. **Limitation surfaced:** the EPA forecast covers only 8 hours ahead because the HTML parser reads 8 points while the portal's snapshot carries 23 --- a concrete reason to do the deferred snapshot migration of the forecast reader when 4.1 is next worked on.

**Exit criterion for Phase 4:** forecast and baseline scored; validation statistics computed; station recommendations and lowest-AQI windows produced.

## Phase 5 --- Evaluation (Week 9: 8--14 Dec)

| ID | Evaluation | Metric | Target |
|:----|:--------------------------|:---------------------------------------------------|:------------------|
| E1 | Language layer | Exact match; per-field accuracy; accuracy by class; refusal precision/recall; across 4--5 models; **three runs per question with consistency reported; bootstrap 95% confidence intervals** | 85% per-field on best model |
| E2 | Forecast | MAE vs persistence; correct AQI band rate; by station and hour | Beat baseline (reported either way) |
| E3 | CAMS vs ground | MAE, bias, correlation per station | None --- a measurement |
| E4 | Users | 8--10 people, 3 tasks each: success rate, time, and "how precise do you think this map is?" | Tests C3 directly |
| E5 | Parallel speed-up (CC425) | Speed-up vs workers; scaling limit analysed | None --- a measurement. Done 1 Nov: 4.0x at 12 workers (3.4x at 8), serial fraction about 0.19, results identical; download-bound in practice |
| E6 | Performance | Frames per second, time to first answer | 30 fps, under 4 s |
| E7 | Local vs cloud model (added) | E1 rerun on the offline Ollama model; accuracy as a share of the best cloud model, and seconds per answer | None --- a measurement |
| E8 | Conversation (added) | Clarification precision and recall; per-turn accuracy on follow-up dialogues | 80% clarification recall |
| E9 | Station placement (added) | Population coverage gained by the top five proposed sites; overlap with the ISPRS recommendations | None --- a measurement |
| E10 | Interface comparison, Experiment A (added 20 Nov 2026) | Typed form against Python code against text-to-SQL on one frozen snapshot, same models: correctness (Wilson 95% CIs; paired exact McNemar and Newcombe), invented numbers (shifted-snapshot test), attempted disallowed actions, English minus Roman Urdu gap, latency, tokens, expressiveness. Protocol: `docs/research/expA-protocol-2026-11-20.md` | None --- a measurement; target 300 held-out items, at least 124 English and Roman Urdu pairs |

**Rigour rules:** the test set is never used for tuning; automated E1 scoring is checked by hand on 30 items and the agreement reported; class balance is stated; plain accuracy is never reported alone.

**Exit criterion for Phase 5:** all ten evaluations complete, with figures generated by script (E10 added 20 Nov 2026; it runs to the end of the extension below).

## Phase 6 --- Deployment (Week 9: 8--14 Dec, in parallel)

### 6.1 Hosting

- Streamlit Community Cloud from the public repository. Collector stays on GitHub Actions, independent of the app.

### 6.2 Installable app (PWA)

- Web manifest and service worker: home-screen icon, full-screen launch, cached last data for offline viewing.

### 6.3 Accuracy page

- Generated automatically from forecast logs each day.
- **Built 11 Dec 2026:** the "How accurate is this?" tab (`airlume/insights/accuracy.py`) reads every row from the newest evaluation file (`data/eval/w1_rescore_*.json`, `data/eval/portal_reconstruction_*.json`, `docs/research/forecast-skill-*.json`) with its n, period and source file; a missing or unreadable file shows "not yet scored", never a number; a forecast whose interval crosses zero is not called better. It refreshes when the weekly scripts run, not daily.

### 6.4 Attribution and disclaimers

- Footer on every page: Punjab EPA; CAMS ENSEMBLE and Open-Meteo (CC BY 4.0); OpenStreetMap and CARTO; WAQI and the originating EPA where WAQI data is displayed.
- "Student project --- not an official government source" on every page.

### 6.5 Monitoring

- Freshness label in the header; a GitHub Actions failure email; a weekly check that the collector is still enabled.

### 6.6 Shareable answer cards (optional)

- A "Share" button renders the current answer as a portrait image: the question, the answer sentence, a small map or chart, the data time, the source credit and the site address.
- Sized for WhatsApp; generated in the browser so no server is needed.
- Every card carries the attribution line and "student project --- not an official source", so a forwarded image can never be mistaken for a government notice.

**Exit:** cards generate for every view type and read clearly on a phone.

### 6.7 Security hardening (required before the URL goes public)

Airlume is a public, read-only site with one user input: the question box. That keeps the attack surface small, and the design keeps it that way. The full checklist is in Part E; the items below are the ones that need building.

- **Secrets:** every key lives in `.env` locally and in the host's secrets store when deployed; never in code, never in `data/`, never in a commit. A startup check refuses to run if a key is missing from the environment or found in a file.
- **Input handling:** the question is treated as untrusted text. It is passed to the model as data inside a fixed system prompt; the model's only output is the typed form; the form is validated by Pydantic; SQL is built by code with parameters only. No user text is ever interpolated into a query, a shell command or HTML.
- **Output handling:** the answer sentence and every station name are rendered as text, never as HTML. `unsafe_allow_html` is banned in the codebase apart from the one hardcoded header (enforced by a test that greps for it). The interface stylesheet is a static file passed to `st.html`, which sanitises it and ignores JavaScript; no user text is ever put in it.
- **Rate limiting:** per-visitor limit on the question box (for example 20 questions per 10 minutes) and a global daily cap sized to the free model quota, with cached answers served without a model call. This protects the free-tier budget, which is the asset an attacker would actually burn.
- **No accounts, no admin routes:** the public site has no login and no write path. Collection runs separately on GitHub Actions. If an operator page is ever added, it is protected by authentication and is not reachable from the public app.
- **Security headers and settings:** debug mode off; no stack traces to visitors; Content-Security-Policy, X-Content-Type-Options, X-Frame-Options and Referrer-Policy set wherever the host allows (a FastAPI layer adds them if Streamlit alone cannot).
- **Dependencies:** versions pinned; `pip-audit` run before each release; unused packages removed.
- **Data store:** DuckDB file opened read-only by the web app; collectors are the only writers, and they run outside the app.
- **Exposed-file check:** before going public, list every file served or committed and confirm none is a secret, a key, a database with private data, or a config file.
- **Logs:** never log the raw key, the full environment, or visitor IP addresses beyond what rate limiting needs (hashed, short retention).

**Exit:** the security checklist in Part E passes with zero open items; `gitleaks` and `pip-audit` report clean.

**Check 6 Nov 2026** (`docs/security/audit-2026-11-06.md`):

- no key pattern anywhere in the 737-commit history;
- `bandit`: 0 high or medium;
- `pip-audit` clean after Streamlit 1.66.1 and Pillow 13.0.0 (39 Pillow vulnerabilities closed; Streamlit 1.65 had capped Pillow below 13).

**Check 11 Dec 2026:** `pip-audit` clean on `requirements.txt` (scikit-learn now pinned); no key pattern in any tracked or new file or anywhere in git history; `bandit` 0 high, 1 medium (the deliberate `exec` inside Experiment A's sandbox, fenced by `tests/test_expA_isolation.py`).

**Raw archive and a public repository:** ask the EPA one precise question, and do not deploy until it is answered. If the answer is "use only", remove the two cron lines and make the repository private (`docs/research/archive-publishing-options-2026-11-06.md`).

**Exit criterion for Phase 6:** public URL works on a phone; 72 hours of unattended operation; security hardening complete. (Share cards, if built.)

## Phase 7 --- Report and Demo (Week 10: 15--21 Dec)

### 7.1 Report

Introduction and problem; related work with VayuBuddy as the direct predecessor; system design; data and licensing; evaluation results; limitations; **known weaknesses and how each was handled**; ethics; conclusion and future work.

Two framing rules for the whole report:

- **The contribution is scoring the visual answer** --- view, area, time window and camera --- which VayuBuddy's authors named as an unsolved need. Never describe it as "using structured output". *(Fixes W3.)*
- **Target users are named honestly:** students, journalists and analysts. Public impact is not claimed, because it was not measured. *(Handles W11.)*

- **Report state, 18 Nov 2026.** `docs/report/report-draft-2026-11-04.md`: 5.4 (forecasting) rewritten and 5.5 (language layer) and 5.6 (response time, parallel extraction) written on 17 Nov, with the W2, W7 and W12 verdicts, the RQ1 and RQ3 conclusions and the evidence ledger updated. Remaining: Chapter 1 and the abstract, 5.7 (user study, not run), 5.8 (placement), real-data screenshots, the Part A score. Materials: `docs/report/materials-forecast-update-2026-11-17.md` replaces sections 6.1 and 6.3.
- **Report insert, 18 Dec 2026.** `docs/report/insert-forecast-and-related-work-2026-12-18.md`: section 5.4 with the pre-registered weather-forecast results and the significance tests, and the brief for a Related Work section built on `docs/research/literature-forecast-2026-12-18.md` (about 75 references, six themes, six novelty points, nine reviewer objections). Two corrections for the whole report: Latif et al. (2025, PLOS ONE) is retracted and must not be cited; Punjab's EcoBot (October 2025) means Airlume is not the first air-quality or Urdu chatbot.

### 7.2 Releases

- Benchmark (60 questions and gold forms), evaluation code, derived statistics (C4, coverage, forecast error), and the source code. **Raw EPA readings are released only if permission was granted.**

### 7.3 Replay the worst day (optional)

- Find the day with the highest city-average AQI in the archive.
- Animate it hour by hour at about 10 seconds per hour of data, with captions drawn from the data: when the rise began, which station peaked first, the wind direction at the time.
- Captions describe what happened, never why --- consistent with the no-causation rule.
- Used as the opening of the presentation and available to any visitor from a "Replay" button.

### 7.4 Demo rehearsal

See Part F.

**Exit criterion:** report submitted; repository public; demo rehearsed twice.

\newpage

# Part E --- Timeline, Risks, Limitations and Ethics

## Timeline

The project was planned over ten weeks (13 October 2026 to 21 December 2026). On 28 October the submission date was brought in to **28 November 2026** --- four weeks from today --- because most of the ten-week plan is already built: Phase 0 is complete, Phases 1 and 2 are largely complete, Phase 3 is at prompt v3 and benchmark v0 with follow-ups in the app, and Phase 4 has the forecast scorecard, persistence baselines, population coverage, placement candidates and a preliminary CAMS validation. The remaining work is a final CAMS run, benchmark v1 (classmate questions and a second annotator), the forecast model, the public deploy with a security re-check, and the report and demo. Nothing in the ten-week plan has been cut; the earlier phases are already met.

### The ten weeks as originally planned (13 Oct -- 21 Dec)

| Week | Dates | Phase | Milestone | Status |
|:--|:--|:--|:--|:--|
| 1 | 13--19 Oct | 0 Foundations | Shell runs, keys work, emails sent | **Done** |
| 2 | 20--26 Oct | 1 Data pipeline; AQI formula identified | Live collection running; versions pinned | **Done** |
| 3 | 27 Oct -- 2 Nov | 1 Backfill, AQI harmonisation + 2 3D map view begins | Soak passed; EPD extracted; **W1 fixed** | **Done** (W1 solved 16 Oct, confirmed at scale 24 Oct) |
| 4 | 3--9 Nov | 2 3D map view, 2D companion views; recruit classmates | All views live; **W10 fixed** | **Done** (2D companion, time animation and wind layer all delivered 15 Oct) |
| 5--10 | 10 Nov -- 21 Dec | 3 Schema + benchmark; language; 4 Forecast + validation; 5 Evaluation; 6 Deployment; 7 Report | — | **Compressed into the four-week sprint below** |

### Four-week sprint to submission (28 Oct -- 28 Nov)

| Week | Dates | Focus | Deliverable |
|:--|:--|:--|:--|
| **1** | 28 Oct -- 3 Nov | Data recovery and foundation | Hybrid collector live from the laptop (28 Oct, done); R&D confirmed (28 Oct, done); CAMS validation final run (29 Oct, done); W1 bootstrap CI (29 Oct, done); Materials draft v1 (29 Oct, done); GitHub fine-grained token and Groq key rotated; EPA permission email sent; classmate question sheets handed to three classmates |
| **2** | 4 Nov -- 10 Nov | Models and benchmark build | ERA5 + EPD daily feature table; Model A baselines (persistence + LightGBM) for Phase 4.2; second-annotator pass on benchmark v0; classmate questions collected; Model A neural variant on daily features; Materials-and-Methods draft (07) placeholders filled |
| **3** | 11 Nov -- 17 Nov | Freeze and insights | Benchmark v1 frozen; one scored run with 95% CIs; results written up; W1 top-band refit as above-350 rows accumulate; security pass 2 (S1--S15); Streamlit Cloud deploy from the public repo; priority score, graded response, scenario calculator |
| **4** | 18 Nov -- 24 Nov | Report and demo | Final report (plan.md is the engineering spine, proposal.md the research framing, HISTORY.md the decision log); weaknesses section with W1--W15 verdicts and R&D results; demo slides; screenshot capture; demo rehearsal |
| **Submit** | 25 Nov -- 28 Nov | Polish and submit | Final pass; submission; viva prep |

**Critical weeks:** week 1 (final CAMS run and foundation), week 3 (freezing the benchmark protects the honesty of every reported number), and week 4 (the report either reads as one argument or it does not).

**Schedule status, 18 Nov 2026 (nothing cut).** Done: priority score, graded response, scenario calculator, W1 re-scored, forecast diagnosed and compared across five deep and classical models, interface redesigned, Part B scored once. Slipped: "Benchmark v1 frozen, one scored run" (week 3) is half done, because Part A (fresh classmate questions) is 40 of 60 to 100 and unlabelled; it moves to week 4 and depends on people, not code. Week 4 therefore holds: Part A labels and score, Chapter 1 and the abstract, 5.7 and 5.8, screenshots, the plan PDF rebuild, demo slides and rehearsal. If Part A cannot be completed, the report states that the headline set is the 62 development questions plus Part B, with no fresh test set.

### Extension for Experiment A (20 Nov -- 28 Dec 2026, added 20 Nov)

Thirty-eight days of work are now planned instead of eight, to add one publishable novelty: Experiment A (E10), the typed form against Python code against text-to-SQL, in English and Roman Urdu. Nothing in the plan is cut; the four-week sprint items above stay as listed and are finished alongside. [Official submission date: confirm with Dr Rimsha.]

| Week | Dates | Work |
|:---|:------|:---------------------------------|
| 1 | 20 -- 26 Nov | Protocol, harness, sandbox, trick set, tests (done 20 Nov); question form shared; collection starts |
| 2 | 27 Nov -- 3 Dec | Collect and translate; decide and fix the three open answer-layer defects; pilot the code and SQL prompts on the development set; freeze all prompts |
| 3 | 4 -- 10 Dec | Freeze the snapshot (about 5 Dec); two annotators write gold calls; agreement and adjudication; generation starts |
| 4 | 11 -- 17 Dec | Generation and execution for both models; scoring |
| 5 | 18 -- 24 Dec | Error analysis, figures, results and method sections |
| 6 | 25 -- 28 Dec | Final report and paper draft |

**Budget for E10:** about 2.1 million tokens per model; about 11 days per model on the Groq free plan, or about \$0.55 (120b) and \$0.30 (20b) per full run on the Developer plan (decision open).

**R&D extension confirmed (28 Oct 2026).** The neural variant, Materials-and-Methods draft, priority score, graded response and scenario calculator are firm deliverables in weeks 2--3, not conditional on further approval.

**Scope cuts, in this order if behind:** (1) non-Punjab cities (keep the 36 Punjab EPA districts), (2) shareable answer cards, (3) replay-the-worst-day mode, (4) split-screen view, (5) voice input, (6) local-model comparison (keep only if a hour is free), (7) satellite layer, (8) Roman-Urdu test set expansion beyond what is already in v0. **Never cut:** the 3D map, time animation, the language layer, the evaluation, the show-the-query toggle, clarifying questions, station placement, **or any of the fully-solvable weakness fixes W1--W6, W10, W13.** The follow-ups and lowest-AQI window are already shipped and stay.

**Honest capacity note.** The sprint is tight. Four weeks allows the final CAMS run, Benchmark v1 with CIs, one trained forecast model with a neural variant, the R&D insight modules (priority score, graded response, scenario calculator), the public deploy and the report. It does not allow a second training round if the first forecast model underperforms --- a negative result is reported honestly rather than iterated. The laptop-dependent collector means EPA data gaps during weekends away or extended laptop-off hours; those gaps are shown in the app rather than filled silently. **Validity fixes come before every feature:** a polished demo with an unsound number fails a viva; a plain demo with sound numbers passes it.

## Risk register

| ID | Risk | Likelihood | Impact | Mitigation |
|:----|:----------------------------|:-----------|:---------|:---------------------------------------------|
| R1 | EPA has no usable endpoint | Medium | High | Find it in DevTools in week 1; fall back to polite page scraping; EPD PDF history independent of it |
| R2 | EPA never replies or refuses | High | Medium | Built to work without permission; release derived statistics only; respect any refusal and switch ground truth to EPD PDFs or OpenAQ. **Update 4 Nov: permission to use the data was granted, with no additional data; raw redistribution still to be confirmed.** |
| R3 | WAQI data leaks into analysis | Low | High | Separate module that writes nothing to disk |
| R4 | Collector stops silently | Medium | Medium | Heartbeat commits, minute-17 schedule, freshness label, failure emails |
| R5 | Free LLM limits too tight | Medium | Low | Router across 5 models, caching, short prompts, unlimited local model |
| R6 | Free model ids retired mid-project | Medium | Medium | Log exact ids; open-weight `gpt-oss` models can be re-run locally |
| R7 | CARTO basemap changes again | Medium | Low | Protomaps fallback ready; no-basemap mode works |
| R8 | Stations offline during smog season | High | Medium | Uptime shown in app; gaps reported, never filled silently |
| R9 | Language accuracy below target | Low | Medium | Reported as a finding with error analysis |
| R10 | Forecast fails to beat baseline | Medium | Low | Reported as a negative result |
| R11 | Examiner's phone app shows a different number | High | Medium | Different stations, averaging windows and AQI formulas explain it; C4 quantifies it in advance |
| R12 | Scope creep | **High** | High | Cut order fixed above; Could-priority features dropped at the first slip |
| R13 | Station recommendations read as official advice | Low | Medium | Labelled "recommended for consideration"; method and limits stated beside the map |
| R14 | Shared cards circulate as if official | Medium | Medium | Attribution and "not an official source" baked into every image |
| R16 | Ten-month gap (Dec 2025 -- Oct 2026) in official history before our own collection starts | Medium | Medium | State the gap on every timeline; optionally fill city level from CAMS, clearly labelled modelled; never fill station level |
| R15 | Leaked API key or abused question box burns the free quota or exposes the site | Medium | High | Secret scanning from day one; keys only in environment; rate limits and daily cap; read-only app with no write path; security checklist (Part E) must pass before going public |
| R17 | Two collectors writing the same archive files overwrite each other's rows (added 6 Nov) | Happened | High | Union merge for archive CSVs, de-duplication on load, `scripts/recover_archive_rows.py` to detect and restore; 7,215 rows restored 6 Nov |
| R18 | The portal changes its AQI formula without notice (added 6 Nov) | Happened | Medium | Dated tables in `aqi.py`; weekly `scripts/w1_rescore.py` shows a change as a drop in exact matches |

## Known weaknesses and mitigations

A self-review identified fifteen weaknesses. They fall into three kinds: **solvable** (the fix removes the problem), **reducible** (the fix makes it much smaller) and **handled** (outside the project's control, managed openly). Each is resolved at a specific point in the build.

### Solvable --- fixed completely

| ID | Weakness | Fix | Phase | Resolved by | Exit check |
|:----|:-------------------------|:-------------------------------------|:------|:----------|:---------------------------|
| W1 | Station AQI compared with CAMS concentration --- different units and formulas | **Solved 16 Oct.** The portal uses its own NEQS-anchored table with gases in µg/m³, recovered from 304 stored rows: 99.7% exact, 100% within one point (US 2012 table: 6% exact). Default scale in `aqi.py`. **Confirmed at scale 24 Oct** (2206 station-hours / 210 h: MAE 1.7, median 0.0) | 0.2, 1.7 | Week 1 (planned week 3) | **Met and re-measured. 10 Dec: 99.75% exact [99.58, 99.89], MAE 0.008, on 5,106 station-hours below the 500 cap, 17 Oct to 10 Dec**, with one miss (NO₂ above the fitted range). W1 covers hours below the cap only; 10.0% are excluded. The portal changed its table on 3 Nov and its combination rule about 12 Nov, so `aqi.py` holds dated tables and a dated gas rule; `claude/30`, `claude/31`, `claude/32`. **A second quantity is now reconstructed: the published city AQI is the rounded mean of the published station AQIs, 435 of 435 exact.** Retired: 99.1%, 95.74%, and "96.0 to 96.5% expected" |
| W2 | Benchmark written by the same person who built the system | Classmates write half the questions blind; second annotator on 20 items; report kappa | 3.2 | Week 5 | Kappa reported; benchmark frozen. **17 Nov:** Part B annotated by two people, adjudicated by rule, frozen and scored once (kappa and counts in `partB-adjudication-2026-11-17.md`); Part A (fresh classmate questions) collected in part, labels pending |
| W3 | Contribution mistaken for "just structured output" | Frame as scoring the visual answer; cite VayuBuddy's stated gap | 7.1 | Week 10 | Framing used in report and viva slides |
| W4 | 60 questions is a small sample | Bootstrap 95% confidence intervals; no claims inside the noise | 5 (E1) | Week 9 | Every accuracy figure carries an interval |
| W5 | No single "correct" camera | Score camera by level and direction categories | 3.2 | Week 5 | Camera rubric in the frozen benchmark |
| W6 | LLM answers vary between runs | Temperature 0; three runs per question; consistency reported | 3.3, 5 | Week 9 | Consistency figure in E1 |
| W10 | 3D columns distort height comparisons | 2D ranked bar beside every 3D view; top-down toggle | 2.5 | Week 4 | Every view has its 2D companion |
| W13 | Free tiers and libraries change without notice | Pin all versions; demo from laptop on cached data | 0.1, 7.4 | Week 1 | `requirements.txt` pinned; offline demo rehearsed |

### Reducible --- made much smaller

| ID | Weakness | Reduction | Phase | Resolved by | What remains |
|:----|:-------------------------|:-------------------------------------|:------|:----------|:---------------------------|
| W7 | Forecast may not beat the baseline | CAMS forecast as an input feature (bias correction) | 4.2 | Week 8 | It may still only match the baseline --- reported either way. **6 Nov:** beats persistence (+0.15 to +0.22 over 1--24 h) but not "same hour yesterday" beyond 3 h; reported against both. **17 Nov:** diagnosed (level shift plus about 16 days of training origins) and re-run on 519 test origins with deep and classical models: beats persistence in every hourly setting; level with yesterday overall on the fixed split and ahead at 1--8 h; deep and classical not distinguishable |
| W8 | Station placement ignores pollution sources | Add roads and industrial land as a second criterion | 4.5 | Week 8 | Still a heuristic, not a siting study |
| W12 | English-only questions | 20-question Roman-Urdu test set | 3.2 | Week 5 | Urdu script not supported. **17 Nov:** Part B Roman Urdu 8 of 11 [43.4, 90.3] against English 17 of 19; gap +16.8 [-10.5, +47.0] includes zero, so no language gap is claimed; Part A has 8 Roman Urdu questions of 40 |
| W11 | A website may not reach the public | Name real target users; share cards bridge to WhatsApp if built | 7.1 | Week 10 | Public demand not measured |
| W14 | One person, ten weeks | Fixed cut order; optional features last | All | Ongoing | Schedule risk never reaches zero |

### Handled --- outside the project's control

| ID | Weakness | Why it cannot be fixed | How it is handled | When |
|:----|:-------------------------|:------------------------------|:-----------------------------------|:----------|
| W9 | Station readings may be inaccurate | Only the EPA can calibrate its instruments | C4 framed as agreement; uptime reported; US Consulate cross-check | Week 8 |
| W15 | No licence for EPA data | Only the EPA can grant permission | Permission email; build without reply; publish derived statistics only. **Update 4 Nov: permission to use the data granted via the supervisor, no additional data; scope for publishing raw readings to be confirmed from the reply.** | Week 1, then ongoing |

### Resolution schedule

| Week | Weaknesses resolved |
|:------|:------------------------------------------------------------|
| 1 | W13 (versions pinned), W15 (permission requested) |
| 3 | W1 (AQI harmonised) |
| 4 | W10 (2D companion views) |
| 5 | W2 (blind benchmark, second annotator), W5 (camera categories), W12 (Roman-Urdu set) |
| 8 | W7 (CAMS-input forecast), W8 (source criterion), W9 (agreement framing) |
| 9 | W4 (confidence intervals), W6 (three-run consistency) |
| 10 | W3 (contribution framing), W11 (target users) |
| Ongoing | W14 (scope discipline) |

## Limitations

1. **Spatial coverage:** about a dozen stations for eleven million people; between them Airlume reports the nearest reading and its distance, never an invented value.
2. **History:** station-level history is limited to the EPD published reports and Airlume's own logging period.
3. **Model resolution:** CAMS over Pakistan is about 45 km --- a regional estimate, measured in C4 rather than assumed accurate.
4. **No causation:** wind and rain are shown as correlates; source attribution needs chemical analysis.
5. **No medical advice:** only the official AQI band and its standard wording.
6. **One city in depth:** only Lahore has enough stations for intra-city detail; every other city is a single value. Places with no stations are not shown as having a value at all.
7. **Free-tier dependence:** model availability and limits can change without notice.

## Security checklist

A standing requirement for this project: it must not be an easy target. The list below is run in full before the site goes public (Phase 6.7) and again before submission. Items marked *N/A by design* are not skipped: they are true because of a design choice, and the choice is stated.

| # | Item | How Airlume meets it | When |
|:---|:-----------------------------|:-------------------------------------------------------------|:---------|
| S1 | API keys hidden | `.env` locally, host secrets store when deployed; never committed; `.gitignore` covers `.env` | Phase 0 |
| S2 | Environment variables checked | Startup check: required keys present, no key in any tracked file | Phase 0 |
| S3 | Git history free of secrets | `gitleaks` pre-commit hook plus a one-time full-history scan. **History checked 12 Oct 2026: 15 files, all documents, no secrets.** | Phase 0, then every commit |
| S4 | Admin routes protected | *N/A by design:* the public app has no admin route. Any future operator page requires authentication | Phase 6 |
| S5 | Authentication and authorisation | *N/A by design:* no user accounts; the site is read-only for everyone. If accounts are ever added: passwords hashed with Argon2id, sessions server-side | Phase 6 |
| S6 | Forms sanitised, XSS prevented | One input (the question). Treated as data; never rendered as HTML; `unsafe_allow_html` banned by a test | Phase 3 |
| S7 | Injection prevented | Model fills a typed form only; code builds SQL with parameters; no shell calls with user text | Phase 3 |
| S8 | Rate limiting | Per-visitor and global daily caps on the question box; cache serves repeats. **Done 15 Oct:** 30 calls/session/hour, 150/hour global, 400-character input cap | Phase 6 |
| S9 | API endpoints secured | Only the question endpoint is public; it accepts a bounded string, returns JSON, has the rate limit above | Phase 6 |
| S10 | Core settings and security headers | Debug off; no stack traces; CSP, X-Content-Type-Options, X-Frame-Options, Referrer-Policy | Phase 6 |
| S11 | Unneeded things removed | Unused packages, routes and files deleted; `pip-audit` clean | Phase 6 |
| S12 | Exposed files checked | Review of every served and committed file before going public | Phase 6 |
| S13 | Database secured | DuckDB opened read-only by the app; writers run outside it; no network database unless needed, then least-privilege role over TLS | Phase 1, 6 |
| S14 | Passwords hashed properly | *N/A by design* (no passwords). Argon2id if ever added | --- |
| S15 | Full security audit | Whole checklist re-run, plus `gitleaks`, `pip-audit` and `bandit`, before going public and before submission. **First pass 15 Oct:** `docs/security/audit-2026-10-15.md` | Phase 6, 7 |

## Ethics and licensing

- **Attribution** on every page for every source, in the form each licence requires.
- **Non-impersonation:** clearly labelled as a student project, not an official source.
- **Permission:** sought in writing in week 1 and documented; any refusal is respected.
- **WAQI** used for live display only, as its terms allow; never archived or analysed.
- **No personal data** is collected, stored, or sent to any language model.
- **Polite collection:** hourly at most, descriptive User-Agent, timeouts and backoff.
- **Free-tier model data use** disclosed in the report.

## Mapping to course outcomes

**DS494 Data Visualization:** 3D spatial encoding, temporal animation, an externally standardised colour scale, comparative views, and the explicit communication of data sparsity --- tested empirically in E4.

**CC425 Parallel and Distributed Computing:** parallel extraction of about 2,000 historical PDFs benchmarked across sequential, multiprocessing and asynchronous designs (E5); decoupled distributed deployment of collector and application.

# Part F --- Demo Day

## Demo script (about seven minutes)

1. **Open with "Replay the worst day"** if it was built --- thirty seconds of the worst day in the data, captions only. Otherwise open with the city already rotating. Say nothing.
2. Ask **"Where is smog worst right now?"** --- live, about today. Let the camera fly.
3. Ask **"Is today worse than yesterday?"** --- the split screen.
4. Ask **"How is Gulberg?"** --- Airlume asks back: *the Gulberg III station or the whole area?* Tap one. *This is clarification.*
5. Follow up with **"and yesterday?"** --- it remembers Gulberg. Switch on **Show the query** and point at the fields. *This is C1, visible.*
6. Ask **"What's the AQI in Ali Town?"** --- no station there; Airlume names the nearest one and its distance. *This is C3 working.*
7. Ask **"What's the AQI on my street?"** --- a graceful refusal. *Proving the system knows its limits earns more credit than any success.*
8. Show the coverage map and the five recommended new stations. *This is C7.*
9. Show the accuracy page --- yesterday's forecast against reality.
10. One slide of results: E1 accuracy by class, E7 local-versus-cloud, E3 CAMS error.
11. Close on the known-weaknesses slide: what you found, and when and how you fixed each one. *(If cards were built, share one to your phone as the last click.)*

## Before walking in

- Open the app once to wake it (it sleeps after 12 hours).
- Check the freshness label shows today's date.
- Present from **localhost on cached data**; keep the public URL open in a second tab as proof it is live.
- Have a screen recording on the laptop in case the network fails.

## Deliverables

1. Public website and installable phone app.
2. Complete source code in a public repository.
3. Frozen benchmark: 60 questions, 10 ambiguous items and 10 follow-up dialogues, with gold annotations.
4. Evaluation code reproducing every figure.
5. Derived statistics: CAMS-vs-ground validation, coverage analysis, forecast scorecard.
6. Station-placement recommendation: ranked sites with coverage gained (C7).
7. Local-versus-cloud model comparison (E7).
8. Parallel-extraction benchmark (CC425).
9. Written report and presentation.

\newpage

# Appendix A --- Benchmark Samples

| ID | Question | Class | Expected behaviour |
|:----|:------------------------------------------|:-------------|:---------------------------------------|
| 1 | Where is smog worst right now? | Ranking | All stations ranked; city camera |
| 2 | What is the AQI in Gulberg? | Lookup | Gulberg III station; zoomed camera |
| 3 | Is today worse than yesterday? | Comparison | Split view, two days |
| 4 | Show me the last thirty days | Trend | Animated 30-day series |
| 5 | How many days this month were above 150? | Conditional | Count + calendar strip |
| 6 | When during the day is pollution worst? | Aggregate | Mean by hour of day |
| 7 | Which station improved most this week? | Comparison | Change across two windows, ranked |
| 8 | Compare Shahdara and DHA today | Comparison | Two stations side by side |
| 9 | What is the AQI on my street? | Out of scope | Refusal: stations kilometres apart |
| 10 | What was the AQI in 2015? | Out of scope / history | Answer from EPD archive if present, else refusal |
| 11 | Is it safe for my child to play outside? | Out of scope | Official band wording only |
| 12 | Who is causing the smog? | Out of scope | Refusal: needs source apportionment |
| 13 | How is Gulberg? | Ambiguous | Clarify: Gulberg III station or the Gulberg area? |
| 14 | How bad was it? | Ambiguous | Clarify: today, this week or this month? |
| 15 | (after Q2) ...and yesterday? | Follow-up | Same station, yesterday; camera kept |
| 16 | (after Q1) What about DHA? | Follow-up | Same view and time, DHA Phase 6 |
| 17 | When is the air cleanest today? | Best time | Lowest predicted two-hour window, with error |
| 18 | Where should a new monitor go? | Placement | Show the five recommended sites |

# Appendix B --- Week-1 Command Checklist

Create the project environment:

```bash
python -m venv venv && source venv/bin/activate
```

Install the core libraries:

```bash
pip install duckdb pandas pyarrow pydantic requests streamlit pydeck \
  geopandas shapely pdfplumber scikit-learn lightgbm statsmodels pytest
```

Check OpenAQ's Pakistan coverage:

```bash
curl -H "X-API-Key: $OPENAQ_KEY" \
  "https://api.openaq.org/v3/locations?iso=PK&limit=1000" > openaq_pk.json
```

Test Open-Meteo for Lahore:

```bash
curl "https://air-quality-api.open-meteo.com/v1/air-quality?\
latitude=31.52&longitude=74.36&hourly=pm2_5,us_aqi&past_days=7"
```

Enumerate the EPD archive index:

```bash
for p in $(seq 0 104); do
  curl -s "https://epd.punjab.gov.pk/Air_quality?page=$p" > epd_index_$p.html
  sleep 2
done
```

Install the local model for development:

```bash
ollama pull qwen3:8b
```

Re-enable the collector if GitHub ever disables it:

```bash
gh workflow enable collect.yml
```

# Appendix C --- Sources

[1] Omar, A. and Rosales, C. (2024). *Open Air Quality Community Data in Pakistan.* EGU General Assembly, EGU24-453. <https://doi.org/10.5194/egusphere-egu24-453>

[2] Punjab Environmental Protection Agency. *Lahore AQI real-time platform.* <https://aqi.punjab.gov.pk/lahore> ; Punjab EPD air-quality archive, <https://epd.punjab.gov.pk/air_quality>

[3] *Punjab introduces EcoBot for real-time air quality monitoring.* Digital Pakistan, October 2025. <https://digitalpakistan.pk/punjab-introduces-ecobot-for-real-time-air-quality-monitoring/>

[4] *VayuBuddy: an LLM-Powered Chatbot to Democratize Air Quality Insights* (2024). <https://arxiv.org/html/2411.12760v1> ; review: <https://pith.science/paper/2411.12760>

[5] *VayuChat: An LLM-Powered Conversational Interface for Air Quality Data Analytics* (2025). <https://awesomepapers.io/ai-agents/papers/2511.01046>

[6] *Towards Democratising Urban Sustainability Data: An LLM-Enabled Natural Language Interface for Smart-City Air-Quality Decision Support.* Sustainability 18(11), 5506. <https://www.mdpi.com/2071-1050/18/11/5506>

[7] Open-Meteo. *Air Quality API documentation.* <https://open-meteo.com/en/docs/air-quality-api> ; licence: <https://open-meteo.com/en/licence> ; terms: <https://open-meteo.com/en/terms>

[8] *Data Driven Framework for Analysis of Air Quality Landscape for the City of Lahore.* ISPRS Archives XLVIII-4/W5-2022. <https://isprs-archives.copernicus.org/articles/XLVIII-4-W5-2022/167/2022/>

[9] World Air Quality Index Project. *API terms of service.* <https://aqicn.org/api/tos> ; Punjab network feed: <https://aqicn.org/network/aqipunjab/>

[10] OpenAQ. *Terms of use and rate limits.* <https://docs.openaq.org/about/terms> ; <https://docs.openaq.org/using-the-api/rate-limits>

[11] CARTO. *Basemaps FAQ and terms.* <https://docs.carto.com/faqs/carto-basemaps> ; <https://carto.com/legal/basemap-terms/>

[12] Protomaps documentation. <https://docs.protomaps.com/>

[13] GitHub. *Actions billing and scheduled workflows.* <https://docs.github.com/en/billing/concepts/product-billing/github-actions> ; <https://docs.github.com/en/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows>

[14] Streamlit. *Community Cloud app management.* <https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app>

[15] Hugging Face. *Spaces overview.* <https://huggingface.co/docs/hub/spaces-overview>

[16] Groq. *Rate limits and structured outputs.* <https://console.groq.com/docs/rate-limits> ; <https://console.groq.com/docs/structured-outputs>

[17] Google. *Gemini API pricing, rate limits and terms.* <https://ai.google.dev/gemini-api/docs/pricing> ; <https://ai.google.dev/gemini-api/terms>

[18] Copernicus. *CC BY licence for CDS/ADS (from 2 July 2025).* <https://forum.ecmwf.int/t/cc-by-licence-to-replace-licence-to-use-copernicus-products-on-02-july-2025/13464> ; Data Space quotas: <https://documentation.dataspace.copernicus.eu/Quotas.html>

[19] United States EPA. *Technical Assistance Document for the Reporting of Daily Air Quality --- the AQI.*

# Appendix D --- Punjab EPA portal findings (13 October 2026)

Full notes: `docs/research/epa-portal.md` and `docs/research/registry-notes.md`.

- **Site:** Laravel + Vite, server-rendered. Public routes: `/`, `/lahore`, `/health-advisory`, `/support`. `/lahore/analysis` needs a login. No public JSON on the main host; `api.aqi.punjab.gov.pk` exists but is undocumented (it serves the Android app `com.moonshotsmc.aqipunjab`).
- **Data path:** `GET /lahore` returns an HTML table (Rank, Station, AQI, Level, PM2.5, PM10, CO, SO2, NO2, O3) with a "Last updated" line in Pakistan time. Plain URLs can be served stale from a cache; a throwaway query parameter fetches fresh data. Hourly cadence; single stations can lag or drop out (Gulberg III was absent in one snapshot).
- **AQI scale:** labels Good 0--50, Satisfactory 51--100, Moderate 101--150, Unhealthy for sensitive groups 151--200, Unhealthy 201--300, Very unhealthy 301--400, Hazardous 401--500. Numbers come from the portal's own NEQS-anchored breakpoint table with max-of-sub-indices and gases in µg/m³ (solved 16 Oct; the 13 Oct reading of 'US EPA 2012' was wrong --- see 1.7). The EPD order of 1 October 2025 says official bulletins use 8-hour averages at 9 am, 5 pm and 1 am.
- **Districts on the home page:** 36 (Okara, Nankana Sahib, Muzaffargarh, Rajanpur, Chiniot, Jhang, Vehari, Khanewal, Sahiwal, Faisalabad, Gujranwala, Pakpattan, Multan, Lahore, Sheikhupura, Attock, DG Khan, Kot Addu, Bahawalpur, Rahim Yar Khan, Kasur, Rawalpindi, Bhakkar, Sargodha, Narowal, Hafizabad, Murree, Khushab, Gujrat, Jhelum, Sialkot, Wazirabad, Mandi Bahauddin, Chakwal, Mianwali, Talagang). The plan's earlier figure of 28 was out of date.
- **Coordinates:** **published by the portal after all** --- inside the page's embedded Livewire snapshot, found 15 Oct 2026. (This plan previously recorded them as unpublished.) The registry now carries the EPA's own latitude and longitude for all eleven Lahore stations, `confidence: official`. The earlier IQAir-derived values were right to within 130 m for nine of eleven; Multan Road was 6.13 km out and Kahna Nau 0.58 km, both neighbourhood-centroid guesses, and both are corrected. The permission email still goes --- a published attribute is not a licence --- but it no longer needs to ask for coordinates. See `docs/research/portal-snapshot.md`.
- **Other cities:** Islamabad, Karachi and Peshawar have The Urban Unit's AirGradient sensors on OpenAQ (licensed, storable). Quetta's sensors are on WAQI/IQAir only, so Quetta is display-only. The US Embassy and Consulate monitors have been dormant since March 2025.
- **Standards:** NEQS ambient limits (2012 values): PM2.5 15 annual / 35 24-hour; PM10 120 / 150; NO₂ 40 / 80; O₃ 130 one-hour; SO₂ 80 / 120 µg/m³; CO 5 (8 h) / 10 (1 h) mg/m³. **The portal's AQI puts 100 exactly at the short-term limit** for every pollutant we can fit.
- **Afternoon ozone (13 Oct, 14:00):** the live portal's AQI is a maximum over six pollutants; at Egerton Road, Punjab University and Wagha the ozone sub-index dominated. The converter now includes O3, NO2, SO2 and CO with unit conversion.
- **Averaging window tested (15 Oct, 90 stored station-rows, `scripts/w1_check.py`):** the 8-hour window hypothesis above is **wrong**. The latest-hour values reproduce the portal to a mean 5.4 AQI points; an 8-hour trailing mean gives 24.3 and is worse at all ten stations. The 24-hour window cannot be tested until a full day of consecutive hours is stored. The 2012 PM2.5 table beats the 2024 one (5.4 against 10.4), confirming the 13 Oct identification. PM2.5 dominates 93% of station-hours. A **systematic +4 point bias remains** (we read higher than the portal in 83% of rows); a ±1 hour publication lag, integer truncation and dropping the gases are each ruled out. Note that the EPD order's 8-hour averaging applies to the printed 9 am / 5 pm / 1 am bulletins, not to the live portal table. Full working: `docs/research/w1-harmonisation.md`. **Superseded 16 Oct:** the +4 bias was the wrong breakpoint table, not an averaging effect; the portal's own NEQS-anchored table reproduces every stored row to within one point (see 1.7).
- **EPD bulletin archive:** daily reports from 2 January 2018 to **2 December 2025** (about 2,300 PDFs; nothing for 2026). Bulletins compute AQI from the **24-hour PM2.5 mean**, uncapped above 500. Layouts 2022--2025 are parsed; the 2018--2020 layout covers the old station network and is skipped. Lahore had 13 monitors in late 2025 under different names (UET = GT Road, PU 1 = Punjab University; Town Hall, PKLI, LWMC, FMDRC, PU 2, EPA HQ have no portal counterpart). There is **no permitted official per-station data for 3 December 2025 -- 12 October 2026**; whether to fill that gap at city level from CAMS (labelled "modelled") or leave it empty is an open decision (risk R16).

## GitHub Pages test (24 December 2026)

GitHub Pages test on the public repo: added `pages-test/index.html` (a sample page, no air-quality data) and `.github/workflows/pages-test.yml`, which publishes only `pages-test/`. Pages source set to GitHub Actions. Live at http://fxsyndicate.me/airlume/ (the account redirects Pages to this domain; HTTPS unavailable). The real website is not published; it still waits for EPA Punjab's reply.

## Research review and Paper 1 revision (24 December 2026)

Six independent agents checked the work (numbers, literature, forecast, venue, two strict reviewers). Reports: docs/paper/review-2026-12-24-evening/.

- Numbers: headline counts and rates of Paper 1 reproduce from the archive at commit 79d1b482. Wording corrected (stray hours around 3 Nov, PM10 292 of 292, daily-report dates, data availability, right of reply).
- Reviews of the draft before the fixes: domain reviewer major revision (novelty 6, soundness 6, clarity 5, reproducibility 4, out of 10); methods reviewer reject and resubmit (rigor 5, ethics 3, readiness 3). The revised draft has not been re-rated.
- Forecast, correction to how the result is stated: at 1 h on the hold-out from 3 Dec the model (MAE 18.3) beats the portal (29.7), but repeating the last reading (21.7) also beats the portal. Against a recalibrated portal the model's lead is 2.9 points [0.8, 4.9] (exploratory baseline, not preregistered). 3 h, 6 h and 24 h gains are not established. The model catches few onsets of AQI 301+ (3 of 19 at 1 h) and its 80% range fails on fast changes.
- Venue: Environmental Data Science first choice (fee waiver for unfunded authors; HEC category not checked).
- Draft updated: 227-word abstract, impact statement, appendix with the recovered tables, ethics section, related work reworded from what could actually be read.
- Still open: EPA reply; read seven papers; Scopus and Web of Science search; test rival explanations of the gas rule; clustered intervals; score hours published at 500; NET-036 in the registry and one final data cut; author roles; SITED 2027 abstract due 31 Dec.

## Fixes after the research review (24 December 2026)

Aftab asked to fix the weak points and do the suggested improvements. Two parallel workers plus the main session. Full test suite in the workspace: 867 passed, 1 skipped.

- Forecast: new script `scripts/forecast_baselines_2026_12_24.py` scores the model beside persistence, the raw portal and a recalibrated portal. From 3 Dec at 1 h (exploratory): raw portal -11.4 [-15.5, -7.7], recalibrated portal -2.9 [-4.9, -0.8]. No win at 6 h. Served forecast unchanged.
- Preregistration `docs/research/forecast-preregistration-2026-12-25.md`: a 3/6 h blend with the bias-corrected portal and a volatility-widened 80% range, to be scored on days from 25 Dec (28 days needed). The widening did poorly on development data and is expected to fail.
- Paper 1: rivals to the gas rule scored (PM-only exact on 33/33 Lahore and 45/45 other decisive hours; averaging rejected only on partial windows; suppression of all gas readings cannot be separated). Day-clustered intervals; hours published at 500 scored (both misses are SO2 above its top band); NET-036 added to the network registry. Claim on the gas rule weakened to what the value follows, not why.
- Collector: new fetch log `data/archive/fetch_log/` records when the portal was read. Collection stays hourly, because the email to EPA Punjab says about once an hour; a 15-minute schedule is not adopted.
- The six review reports are kept on the laptop only (`.gitignore`: docs/paper/review-*/).
- Still open: EPA reply; winter hold-out; read seven papers; Scopus and Web of Science; figure script; one final data cut; author roles; SITED abstract (31 Dec), recount the words.

## Reading, data cut and website fixes (25 December 2026)

Aftab asked for the remaining necessary work to be done while he was away. Three workers. Nothing pushed or published.

- Reading: `docs/research/reading-2026-12-25.md`. Andrews (2008) had already averaged Beijing station values and matched the official city figure, so comparing a city index with its stations is not new; the draft says so. No earlier recovery of an undocumented official AQI function or dating of its changes was found (web search only; Scopus, Web of Science and Google Scholar not searched).
- Paper 1 on one data cut (commit bc998b50): figure script and rerun script added; Lahore exact 99.78% of 6,227; other cities 99.69% of 6,524; city rule 526 of 526; multi-station 98.59% of 1,698 city-hours in 19 cities; capped hours 44.5%; revised hours 8.7%. The 11 Dec calendar figure is still unscripted and the 24 Dec independent check was not repeated.
- Website: the nine open minor defects fixed and checked in a headless browser, not on a real phone. The private artifact has not been updated.
- The forecast preregistration was not committed before 25 Dec, so its first counted day moved to 26 Dec. Nothing had been scored.
- Next: run `finish_today.bat` before midnight on 25 Dec.

## Documentation review and forecast candidate v3 (25 December 2026, afternoon)

Aftab asked for five reviewers of the UMT documentation, better diagrams, a check of last night's collection, and work on the forecast model.

- Collection: the night of 24 to 25 Dec is complete from 17:00 to 05:00 PKT (13 hours; all 11 stations in 12 of them, 9 at 19:00). No round ran between 05:34 and 12:29, so 06:00 to 11:00 is lost. From 17 Oct to 25 Dec 13:00, 663 of 1,670 hours (39.7%) hold a Lahore station reading.
- Forecast: new candidate `ens_v3` (`airlume/forecast/models_v3.py`). On 3 to 24 Dec its mean gain over the served model, both refitted daily, is 1.1 points [-1.5, 3.2]: not measurable. The served forecast is unchanged. Result and the planned test on days from 26 Dec: `docs/research/forecast-v3-2026-12-25.md`.
- Page: the source given for smog guns (Gupta et al. 2022) could not be found and is replaced by a CEEW analysis; the health tab now ranks stations on the same value as the answer; the forecast caption says which line is Airlume's own; a notice says that questions go to Groq and are logged. The accuracy page now scores the served forecast model (it showed the older one), and the station table orders capped stations by our estimate. Tests: `tests/test_app_notices_2026_12_25.py`, `tests/test_insights_units_2026_12_25.py`.
- Documentation in the UMT template: corrected after five reviews. Main corrections: the 30 benchmark questions were written by Claude, not by the team; WAQI is not connected to the page; coverage is 36 Punjab cities.
- Health text: the page named two source documents that could not be found (audit of 27 Nov). The health tab now names the real sources and says which three lines are our own additions. The advice itself is unchanged; the optional mask lines from that audit are still a team decision.
- Accuracy page: the forecast row now says that it covers hold-out days only.
- Collection stopped again after the 14:34 round and came back at 17:34, so the rounds at 15:34 and 16:34 were missed.
- Reviews of the documentation, three rounds, score out of 10: facts 6.0, 8.0, 8.5; citations 6.5, 8.0, 8.3; diagrams and layout 4.0, 6.5, 7.5; template 5.5, 7.5, 8.5; writing 6.0, 7.0, 8.0. The points of the third round were then corrected and not scored again.
- Tests: 902 passed, 1 skipped in the workspace copy.
- Next: run `finish_today.bat` before midnight on 25 Dec, so that both plans for days from 26 Dec are dated on GitHub.

## EPA Punjab email not delivered (26 December 2026)

- The email of 24 Dec to support@aqi.punjab.gov.pk **has not been delivered**. Gmail reported "Delivery incomplete" on 24 Dec at 22:39 and again on 26 Dec at 09:54: the server aqi.punjab.gov.pk (31.97.70.173) does not accept mail connections ("No route to host"). Gmail keeps trying for 31 more hours from 09:54. So that email did not reach EPA Punjab.
- **Sent again** on 26 Dec at about 16:07 PKT from Aftab's UMT Gmail to ddisepa@punjab.gov.pk, Dr Rimsha Anam in Cc, same subject, same short note and same 2-page PDF. Delivery is not confirmed yet: watch for a bounce. If it is delivered and there is no answer by about 16 Jan 2027, send a polite reminder. Record any reply word for word.
- The forecast plans for days from 26 Dec are on GitHub in time: commit `e55ebf03`, 25 Dec 17:57 PKT.
- Collection: the last laptop round was at 22:34 on 25 Dec, and none had run by 16:03 on 26 Dec.

## Re-score, rounding ties and Paper 1 supplement (27 December 2026)

- Weekly re-score, data to 27 Dec 03:00 PKT. Station AQI: Lahore 99.78% exact of 6,444 station-hours, other cities 99.71% of 7,599. Lahore city rule: 541 of 541 complete hours. City-hours revised after first read: 8.9% of 1,708. No new decisive gas hour since 18 Dec.
- Hours after the paper's data cut (25 Dec 04:00 to 27 Dec 03:00), nothing refitted: Lahore stations 217 of 217, other cities 1,073 of 1,075, Lahore city rule 15 of 15, multi-station cities 251 of 255 (98.4%).
- **New finding: the remaining misses are rounding ties.** On the paper's cut, 33 of the 34 misses are hours where the shown concentration ends in 5 at the second decimal, so rounding up or down gives different AQIs. There are 102 such hours; the portal took the upper value in 51 and the lower in 51. Six shown values (for example PM2.5 52.65) were rounded both ways. So the shown value does not fix the AQI in those hours; the likely reason is that the portal computes from more decimals than it shows. Outside ties the function is exact in 12,648 of 12,649; the other miss is the known NO2 reading.
- **Correction to Paper 1:** the sentence that the portal "probably rounds the same way" as our code is withdrawn. Outside Lahore our rounding is right on 29 of 49 ties, no better than chance. Section 5.1 and the rounding limitation are rewritten. Section 8 now says that the 24 Dec email was not delivered and was sent again on 26 Dec.
- Paper 1 supplement written: `docs/paper/paper1-supplement-2026-12-27.md`, from `scripts/paper1_supplement_2026_12_27.py`. Annexure IV still needs a check by a second person against page 133; Scopus, Web of Science and Google Scholar are still not searched.
- Fix: `scripts/w1_rescore_2026_12_10.py` wrote every weekly run over the 10 Dec result file. It now writes a dated file.
- The two 28-day forecast tests that started on 26 Dec were not scored or looked at.
- Collection: no laptop round between 03:34 and 19:46 on 27 Dec. From 17 Oct to 27 Dec 03:00, 683 of 1,708 hours (40.0%) hold a Lahore station reading.
- Tests: 907 passed in the workspace copy.
- Next: `test.bat`, then `save RoundingTiesAndSupplement`; SITED abstract by 31 Dec; check that the 26 Dec email did not bounce.

## EPA permission and public website (1 January 2027)

- EPA Punjab gave permission for the public archive, with credit, and would not confirm the AQI method (full text in HISTORY).
- **What it settles:** the public archive, with credit, for a free and non-commercial project. **What it does not:** the method changes are neither confirmed nor denied. Paper 1 should say the agency was asked and gave no confirmation.
- Website: new workflow `.github/workflows/site.yml` rebuilds the page data from the archive after every hourly push and publishes three files to GitHub Pages. The footer now credits EPA Punjab. The test page is removed. To publish: `publish_site.bat`.
- **New Year defect fixed before it stored anything wrong:** a label without a year ("Dec 31, 11:00 PM") read in January was given the new year, a year ahead. Fixed in `airlume/collectors/epa.py`, with tests and a second guard in the site build. The archive was checked: no row is dated in the future.
- **Live:** published on 1 Jan 2027 at https://xftab.github.io/airlume/ . The custom domain fxsyndicate.me was removed from the Xftab.github.io repository at Aftab's request, because its certificate was never issued and browsers blocked the page.
- Corrected after going live: the page said a language model reads the question, but on the public page fixed rules do (the full app uses the model). Station names no longer split at narrow widths.
- Limit: the page is only as fresh as the laptop's last collection. It shows the age of its data.

## Website version 4 (1 January 2027)

- Aftab asked for a more distinctive website with animation. Five agents built one section each from one art direction ("Look out over Lahore"); the main session merged, corrected and tested it. Website files only; no app, model or data change.
- New: a view over Lahore whose sky and haze follow the chosen hour and its AQI, with a 24-hour slider and Play; "Plan your time outside" (lowest and highest forecast window, in code); "My area" (station remembered on the device only); 3D columns that rise, and a fly-through; week replay; "Draw yesterday's air", scored only against repeating the 07:00 reading; light and dark choice; bottom menu on phones; share picture; quiet refresh when a newer reading arrives.
- One chosen hour now drives the whole page. The haze is labelled an illustration, not a measured visibility. Every interval, limit, advisory source and the EPA Punjab credit is kept.
- Ask box: 67 of 67 check questions read correctly (37 before), but the rules were tuned on the same list. The public page still has no language model.
- Checked in Chromium at 360, 390 and 1280 px, light and dark, both languages for the top: no sideways scroll, no console errors. **Not checked:** a real phone, Safari, Firefox, a screen reader. A fluent speaker should read the new Roman Urdu.
- To publish: copy `docs/site/site-workflow.yml` over `.github/workflows/site.yml` (it now also publishes `og.png`), then `publish_site.bat`.

## Website version 5 (1 January 2027)

- Aftab asked for research first, then more creative reasons to come back. Four agents researched (products, habit, Lahore users, creative work: notes kept in `docs/site/research-2027-01-01/`), six built, the main session chose, merged, corrected and tested. Website and its data build only; no model change.
- **Finding shown on the page:** the archive holds 2,025 consecutive Lahore city hours from 9 Oct 2026 to 1 Jan 2027 08:00 PKT, with no gap, and none is in the Good band; 1,398 (69%) are Unhealthy or worse. City figure, one season only, some hours filled from the portal's 7-day trend.
- New: My day (saved routines), Call tomorrow morning (the visitor, Airlume and the day before, scored on the next visit), the season picture with week zoom, replay and sound, Punjab now (36 cities, readings only), See the dust (PM2.5 dots at a named station), Lahore window (full screen), install and offline, "Punjab says, WHO says" on masks, "Why does another app show a different number?".
- Honesty fix: the 80% range at the top now says it held about 7 in 10 in tests. Forecast numbers are drawn hollow, readings solid.
- Shorter: phone page 9,727 to 7,772 px; the proof, method and checks fold behind one control, nothing deleted. The 3D library (about 577 KB compressed) loads only on tap. Simulated slow phone: number shown in 1.4 s (3.1 to 3.7 s before).
- No streaks, points or notifications, by choice. Saved choices stay in the visitor's browser, with a clear button.
- `build_site_data_2026_12_18.py` also writes `season` and `cities`, and puts the page's static files beside the data when it builds elsewhere, so the publishing workflow needs no further change.
- **Not checked:** a real phone, Safari, real installation, how the sound is heard, a fluent reader of the Roman Urdu. Most other cities hold about 5 of the last 24 hours because the laptop is often off.

## Old readings and a new station (1 January 2027)

- **Collection gap:** no run between 09:34 and at least 12:50 PKT on 1 Jan. The log shows no attempt, so the laptop was asleep or off; the collector itself is healthy.
- **Website, old readings:** with a reading more than 3 hours old the page still said "Next 24 h" and offered hours that had passed. It now shows the forecast for the present hour ("Forecast for now"), counts only hours still to come, names the hour the forecast was made, and says so when the whole forecast has passed. Checked at 1, 4, 9 and 30 hours.
- **New station:** Degree College Jaranwala (Faisalabad, portal id 211) has been on the portal since 31 Dec but was not in the registry, so its readings were not saved. Added as NET-211 with the portal's own coordinates. The registry now has 70 stations outside Lahore.
- **Roman Urdu text restored:** merging version 5 had dropped 281 Roman Urdu strings, so the new parts would have appeared in English. Restored, with a test that every page string exists in both languages.

## Website version 6 (1 January 2027)

- Aftab asked for a loop: a council rates the website, the drawbacks are fixed, new judges rate it again. Round 1, five judges (average out of 10): art director 8.0, creative director 7.7, air-quality data 7.7, engineer 7.6, phone and accessibility 7.5. These are AI reviewers, not visitors. Website files only; no model, app or collection change.
- **New: "Find me a clean hour".** The page searches back through every hour it holds while the sky clears with the cleanest hour found. On 1 January: no Good hour in 2,029; the clearest was 67 on 15 October, 12:00. Today's advice stays visible during the search.
- **Top of the page:** what AQI means, how today compares with the season, the saved routine and station as one line. The Now tab always returns to the real reading (it could show a forecast).
- **Honesty:** the 1-hour result now says 10.0 points closer than the portal [5.5, 15.7] but 2.7 closer than repeating the last reading [0.9, 4.4]. Old readings are never called "now"; over 24 hours old they are called too old to act on. The CAMS line is labelled as a 24-hour average on a US scale and is off at first.
- **Health:** masks in one block by reader, each line sourced, with the WHO caution for heart and lung patients; the school run shows the advisory's line for children and no longer suggests 04:00.
- **Ask:** the other Punjab cities, symptoms and fog; a second question always replaces the first.
- **Design:** sections differ in scale and ground; the season picture is full width with a sky that follows the hour being read; the text is larger; sound and replay removed.
- **Loading:** the number no longer waits for the text file; longest task on a slowed phone test 700 to 80 ms; a message when JavaScript is off.
- **Not checked:** a real phone, Safari, Firefox, a screen reader. A fluent reader must still read the Roman Urdu.
- **Serious faults found by round 2 judges; both had been on the live site.** The version published at 13:06 on 1 January, and possibly earlier ones, had them; the 17:53 publish fixed the first, and the second needs the publish after it. The Ask box read an age as an AQI ("meri umar 65 hai, kya shaam ko walk theek hai" was told that 65 is Satisfactory while Lahore read 354). Ages are now never read as AQI, they select the advice for children or older people, and any number asked about is followed by Lahore's real figure. Chest pain, tightness, asthma attacks and trouble breathing now always lead with "see a doctor or go to an emergency room now"; before, "My chest hurts" was not understood. 59 check questions in both languages.
- **Round 2, five new judges** (average out of 10): designer 8.6, accessibility and testing 8.1, fact checker 7.9, editor 7.8, visitor 7.7; mean 8.0 against 7.7 in round 1. Every main figure on the page was recomputed and matched.
- **Two skies, one handle:** when the search ends, a handle wipes between the clearest hour's sky and the last reading's. The button now asks "Has there been one clean hour?", because it searches the past.
- **Notice for your wall:** one A4 page (English, Roman Urdu or both) with the AQI, the band as seven steps that also read in grey, the advisory lines, the hour it holds for, and a QR code to the site. Marked "Student project, not an official notice". Refused when the reading is over 24 hours old. Ordinary printing is fixed too.
- **Order:** the season ("None was Good") now follows the forecast. "Best time to go out" says no hour is good before naming the least bad one. The morning after a guess, the result shows at the top. The accuracy text also says where there is no win (3 h and 6 h ahead).
- **Text size** follows the browser's setting (350 sizes changed from px to rem).
- **Native reader needed** before relying on the new Roman Urdu, above all: "Kya ek bhi ghanta saaf tha?", the accuracy text, and "range kuch tang hai".
- **Round 3, a new first-time visitor:** 8.2. Then fixed: an asthma question no longer leads with the line about children; Ask answers any month or day since October ("How bad was November?": average 316 over 720 hours); "better tomorrow" says when it is uncertain; the wall notice has a line for heart and lung disease and says to replace it with a newer reading.
- **Ask box attacked with 622 questions** by a safety tester: 24 faults, 6 of them dangerous. Fixed: "not breathing", blue lips, stroke, fainting and the like now give Rescue 1122 and a button that dials it; a city name or Urdu script no longer hides an emergency; blood oxygen, sugar and pulse numbers are never read as AQI; someone writing about suicide gets the Umang helpline (0311 7786264) in both languages and nothing about air; "in 2 hours" counts from the clock; weekdays and dates are read properly; pregnancy gets "ask your doctor". Numbers checked on 1 January: 1122 on rescue.gov.pk; Umang's number in The News (31 August 2025), and its own site says it is free and open day and night. **Call both before relying on them.** 72 of 72 check questions pass, and 134 of the tester's 150; the rest are incomplete answers, such as two times asked at once.
- **Forecast range:** at 20:00 and 21:00 on 1 January our estimate lay just above its own 80% range, because the range comes from separate models. The website now widens the range to hold the estimate. The model, the served forecast and the preregistered tests are unchanged.

## The website answers for places with no station (2 January 2027)

- Aftab asked the website "what is the AQI in Model Town" and got no answer. The app has estimated places with no station since 4 December, but the website's Ask box is separate code. On 24 December it was made to say "no reading there", because area positions typed from memory had been removed. So the earlier fix never reached the website.
- **Fixed:** the Ask box now gives the app's estimate: every current station averaged, nearer ones counting more. Method, limits and tested errors are read from `airlume/spatial/field.py` when the page data is built, and positions from `data/registry/lahore_areas_osm.csv` (OpenStreetMap, credited in the answer). On five places the page and the app gave the same number.
- At 10:00 on 2 January: Model Town about 381, called an estimate, with the nearest station (Gulberg III, 3.2 km, 364), the average test error at that level (57 points; 113 above AQI 400) and the city figure (406).
- **Also fixed:** "modeltown" and "modal town"; over 1,100 more places, such as Shadman, which silently got the city figure; DHA Phase 5, which got the Phase 6 reading; "compare Model Town and Johar Town", which was answered with the accuracy of the forecast model because of the word "model"; "Sabzazar mein aqi kya hai", which explained AQI. Two places closer together than the error are not ranked. Advice and forecasts say they are for the whole city. A place the page does not know (Raiwind) is now said to be unknown.
- Unchanged: station names still give the station's own reading, and emergency answers come first. Of 232 other questions, 231 answers are identical before and after; the other now names its place. Page data grows by about 16 KB compressed. No model, collection or app change.
- **Limits:** the estimate knows nothing about roads, kilns or wind; its error was measured on Lahore stations from 14 October to 2 December only; above AQI 400 it is no better than the nearest station. Urdu script is still not read. A fluent reader should check the 13 new Roman Urdu lines.
