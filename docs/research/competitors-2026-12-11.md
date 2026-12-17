> Produced 11 Dec 2026 by a research agent working from a short brief of Airlume, so several of its suggested improvements already exist in the project (forecast skill to 24 h in docs/research/forecast-model-2026-12-03.md, leave-one-station-out spatial scoring in scripts/score_spatial.py, the frozen Part B benchmark, Urdu interface labels in docs/ui/urdu-strings-2026-12-04.md). It could not reach the live Punjab portal; that was read directly from the laptop the same day: 78 stations in 40 cities (docs/research/portal-reconstruction-2026-12-11.md). Reconciled in claude/34.

# Airlume competitive research

Prepared 11 December 2026. Every competitor fact below comes from a page opened with WebFetch on 11 December 2026 (list in section E). Airlume facts come from the project brief and were not re-checked here. A blank or "[not found]" means the opened page did not state it; it does not mean the feature is absent.

**Limits of this research (read first)**
- **Punjab EPA portal.** I could not load aqi.punjab.gov.pk live. The sandbox network blocks the host, and WebFetch returned a stored copy last updated "6:00 PM, July 30" (the page gave no year). I checked newer features (satellite layer, ICIMOD partnership, 59 stations) against September 2026 news. If something on the portal changed after that copy, check it by hand.
- **arXiv 2511.03706 (MCP air-quality interface).** The full text was rate-limited, so I used the abstract page only.
- **Not opened at all:** Breathe Pakistan (no product found under that name), the Urban Unit's own map page (no URL found), and AQLI country pages (robots.txt unreachable; only the index shell loaded).

---

## A. Feature comparison tables

### A1. Pakistan-facing products and the closest conversational systems

| Feature | **Airlume** (brief) | Punjab EPA portal (aqi.punjab.gov.pk) | EcoBot (Punjab EPCCD, WhatsApp) | AQIPunjab app (3rd-party) | IQAir AirVisual (Lahore page + app) | WAQI / aqicn (+ MCP connector) | AQI.in | VayuChat (IIT Gandhinagar) | VayuBuddy (IIT Gandhinagar) |
|---|---|---|---|---|---|---|---|---|---|
| Operator | UMT student team | Punjab EP&CCD / EPA, with ICIMOD | Punjab EP&CCD | Individual developer (M. Muneeb Ul Haq), says it is authorised by EPCCD | IQAir (Swiss company) | World Air Quality Index Project | AQI.in (New Delhi; Prana Air) | IIT Gandhinagar + CEEW | IIT Gandhinagar + UrbanEmissions |
| Coverage | 11 Lahore govt stations; 36 Punjab cities | ~38 cities in nav; 59 AQMS in Punjab (Sep 2026); 10 Lahore stations in stored copy | Lahore, Faisalabad, Rawalpindi, Multan (Oct 2025) | Punjab stations | Lahore: 53 stations, 30 contributors (incl. Punjab EPA); global | >500k stations worldwide; Pakistan list dominated by Urban Unit sensors | 5 Lahore stations listed; global | India, CPCB daily 2017-2024 | India, 537 stations, 279 cities, PM2.5 2017-2023 |
| Map type | **3D** (pydeck), station + city level | 2D; station wind map; satellite layer added Sep 2026 | None (text) | 2D interactive map | 2D world map | 2D map, embeddable "Maplet" | 2D map | Charts only, no map mentioned | 2D plots incl. choropleth of India |
| Forecast and horizon | Own gradient boosting; beats portal's 1-h forecast by ~12 AQI | Lahore forecast + 7-day hourly heatmap; official system says hourly for 7 days | [not found] | Hourly AQ + weather forecast | ~2 days hourly, 7-day daily | Daily forecast (horizon [not found]) | None shown | None | None |
| Chat / natural language | Yes. LLM fills a typed form; no SQL or code | No (EcoBot is separate) | Yes, conversational; model not named | No | **None found** | Via MCP: Claude, ChatGPT, Gemini get live AQ (posted 28 Nov 2026) | No (only a "chat with us" icon) | Yes. LLM writes Python, run in a sandbox | Yes. LLM writes Python |
| Urdu / Roman Urdu | Roman Urdu questions | English only seen | **English and Urdu input** (Dawn); Roman Urdu [not found] | [not found] | [not found] | **Urdu page available**; Roman Urdu n/a | No Urdu | [not found] | [not found] |
| Shows AQI above 500 | Yes, labelled estimate | **No.** Scale tops at Hazardous 401-500 | [not found] | [not found] | **Yes.** News cites IQAir 535 (2 Nov 2026) and 1000+ (Nov 2024) | [not found] | Scale ends "301+"; cap [not found] | n/a (µg/m3) | n/a |
| Method transparency | Reconstructed portal AQI function (99.75% exact) and city index (435/435) | **No methodology linked** | None | None | Data contributors listed | Converts to US EPA AQI; data flagged unvalidated; NowCast guide | [not found] | Paper published; code shown to user | Paper + 45-question benchmark |
| Data download / API | [not in brief] | None on portal; daily AQI PDFs on epd.punjab.gov.pk/aqi | No | No | API listed in nav | Free API token, historical platform, widgets, MCP | Download + API on request | [not found] | [not found] |
| Health advice | Yes | Yes. 7 bands × general / vulnerable | Yes, tips and alerts | Yes | Yes, 4 tips + alerts | Yes, band table | Yes, detailed by condition | No | No (paper says no advisories) |
| Estimate for unmonitored areas | Yes (spatial estimate) | [not found] | No | [not found] | [not found] | No | [not found] | No | No |
| Cost | [not in brief] | Free | Free | Free (store listing) | [not found] on page | Free API | [not found] | Free HF demo (running 11 Dec 2026) | Research |

### A2. Global platforms, data services and research prototypes

| Feature | **Airlume** | Google Air Quality API (ex-BreezoMeter) | AccuWeather AQI (Plume Labs data) | PurpleAir | AirNow (US EPA) | OpenAQ | Windy (CAMS layers) | CAMS global forecast (ADS) | Microsoft Aurora | Ambee API | Newcastle NL interface (Booth et al. 2026) | TUM UDT + LLM (Kanna & Kolbe 2025) | CityLLM (UNSW 2026) | MCP AQ interface (Pan & Nipu 2025) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Coverage | Lahore + 36 Punjab cities | 100+ countries; Pakistan uses US EPA index | Lahore page exists; global | Sensor network; Pakistan [not found] | US (Canada/Mexico maps) | Thousands of locations worldwide | Global | Global, 0.4° | Global, 0.4° (pollution) | Global, 5 km standard | Smart-city AQ, city not named | One district, city not named | Rotterdam, 853 buildings | Real-time sensors, region not named |
| Map | 3D | 2D heatmap tiles, 500 m | 2D | 2D, 2-min updates | 2D + fire/smoke map | 2D Explorer | 2D animated | Charts / files | none (model) | none (API) | Auto-generated charts | **3D CityGML** | 2D map of results | Dashboard |
| Forecast | Own model, short horizon | 96 h hourly | 4 days daily + 24 h hourly | No | Today + tomorrow | No | Yes (horizon [not found]) | 5 days, twice daily | 5 days | 4 days hourly | No | No | No | No |
| Chat / NL | Typed form | No | No | No | No | No (3rd-party MCPs exist, not opened) | No | No | No | "Ambee MCP" for agents | **NL to SQL + auto visualisation** | **NL to geospatial and temporal ops** | **NL to SQL/Cypher, with "cannot answer" action** | **LLM calls MCP tools** |
| Urdu | Roman Urdu | [not found] | [not found] | [not found] | Spanish only | [not found] | [not found] | n/a | n/a | n/a | No | No | No | [not found] |
| Above 500 | Yes | [not found] | Own scale (250+ "Dangerous") | [not found] | Scale tops 301+ | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| Unmonitored estimate | Yes | Yes (modelled 500 m grid) | [not found] | No | No | No | Yes (model grid) | Yes (model grid) | Yes (model grid) | Yes (ML gap-filling) | No | No | No | No |
| Health advice | Yes | Yes, by group | Yes | [not found] | Yes | No | No | No | No | [not found] | No | No | No | [not found] |
| Download / API | [not in brief] | Paid API (free quota; price not on page) | No | API docs linked | API | Free open API | No | CC-BY download | MIT open model | Paid API (price not shown) | n/a | n/a | n/a | n/a |
| Evaluation reported | AQI 99.75%, city 435/435, forecast −12 AQI | n/a | n/a | n/a | n/a | n/a | n/a | n/a | Claims match/beat CAMS | Self-reported >90% accuracy | GPT models best on text-to-SQL | Qualitative | 100% (gpt-oss-120b) on 54 queries | Expert 4.78-4.84 / 5 |

---

## B. Competitor notes (2-4 lines each)

### Pakistan

**1. Punjab EPA portal (aqi.punjab.gov.pk) and EPA forecasting.** Run by Punjab EP&CCD.
- Pages: health advisory (7 bands, general and vulnerable advice), a Lahore station table (PM2.5, PM10, CO, SO2, NO2, O3), a city ranking, a Lahore forecast and a wind map.
- The scale tops at 500. No methodology, API or Urdu was visible.
- Forecast:
  - EPA's September 2025 letter describes an "AI-powered" hourly forecast for 7 days, with no accuracy figures.
  - Dawn (Oct 2025) reported a 5-day model approved by the EPA technical committee.
- On 7-8 September 2026, satellite and forecasting layers were added with ICIMOD, on 59 AQMS (planned 100).
- URLs: https://aqi.punjab.gov.pk, https://aqi.punjab.gov.pk/health-advisory, https://dawn.com/news/2028267, https://www.thenews.pk/print/1436189-punjab-launches-modern-air-quality-forecast-system, https://epd.punjab.gov.pk/system/files/AQI%20FORECASTING%20AND%20ADVISORIES%20SYSTEM%20BY%20EPA%20PUNJAB_1.pdf, https://www.dawn.com/news/1946393

**2. EcoBot (Punjab EP&CCD, WhatsApp 0304-1373000 / QR code). This is Airlume's closest local competitor.**
- Launched about 9-11 October 2025.
- Answers "how is my air?" with live AQI and hour-by-hour station levels, plus protection tips.
- Covers Lahore, Faisalabad, Rawalpindi and Multan. Noise, waste and violation reporting are planned.
- Dawn says it accepts English and Urdu input. The AI model is not disclosed. It has no map, and no forecast was confirmed.
- URLs: https://www.dawn.com/news/1947985, https://propakistani.pk/2025/10/10/punjab-citizens-can-now-check-real-time-air-quality-with-new-ecobot/, https://www.pakwheels.com/blog/punjab-launches-first-ever-ai-powered-ecobot-to-fight-smog-and-pollution, https://dailytimes.com.pk/1381986/punjab-launches-first-ever-environment-whatsapp-chat-box/

**3. AQIPunjab app (iOS, also listed on Google Play).**
- Built by an individual developer, first released 12 November 2025.
- Live Punjab station AQI, hourly AQ and weather forecast, alerts, health advisories and an interactive map.
- Rated 4.8 from 170 ratings, under 1,000 downloads.
- A Dawn/Anadolu piece also names an "Air Quality Index Punjab app" and the Green Punjab app (complaints).
- URLs: https://mwm.ai/apps/aqipunjab/6754648514, https://www.dawn.com/news/1955667/pakistan-bets-on-ai-to-tackle-smog-crisis

**4. Green Punjab app and Punjab AI enforcement.**
- Per a sponsored Tribune piece, readings are on the portal and the Green Punjab app, alongside a separate "eco-chatbot" and helpline 1373.
- The AI is used for enforcement (8,500 units, drones, satellite), not for public Q&A.
- URLs: https://tribune.com.pk/story/2576340/mapping-the-smog-punjabs-real-time-strategy-for-cleaner-air, https://tribune.com.pk/story/2571075/punjab-launches-ai-based-system-to-tackle-smog-and-improve-air-quality

**5. Urban Unit network.**
- 160 open, real-time PM2.5 monitors in 14 cities (October 2025, EPIC Air Quality Fund).
- Feeds IQAir (30 stations on its profile) and WAQI (77 of 80 visible Pakistan stations).
- Lahore WAQI sites include Gulberg III, Model Town, DHA Phase 5 and Punjab University.
- This is a denser Lahore network than the 11 government stations Airlume uses.
- URLs: https://aqfund.epic.uchicago.edu/news/the-urban-unit-of-pakistan-installs-160-air-quality-monitors-first-effort-of-its-kind-in-the-country/, https://www.iqair.com/profile/theurbanunit, https://aqicn.org/station/country/pk/pakistan, https://epic.uchicago.edu/?p=24541

**6. PAQI (Pakistan Air Quality Initiative) dashboard.**
- An Observable dashboard built 3 January 2025.
- Its features are marked "under development". No map, forecast or download was described.
- It looks dormant.
- URL: https://pakairquality.github.io/paqi_dashboard/about

**7. IQAir AirVisual (Lahore).**
- 53 stations from 30 contributors, including Punjab EPA.
- Hourly forecast for about 2 days, plus 3- and 7-day daily views. The app advertises a 7-day ML forecast and 80,000+ sensors.
- No AI assistant was found.
- It reports values above 500: Tribune cited IQAir at 535 on 2 November 2026, and Bol cited 1000+ in November 2024.
- URLs: https://www.iqair.com/us/pakistan/punjab/lahore, https://www.iqair.com/air-quality-monitors/air-quality-app, https://tribune.com.pk/story/2638247/lahores-aqi-soars-to-535-early-morning-as-air-pollution-reaches-hazardous-levels, https://bolnews.com/pakistan/lahores-air-toxic-rises-as-aqi-hits-1000-sparking-health-alarms

**8. WWF-Pakistan.**
- AirVisual outdoor sensors at 15 offices in Karachi, Lahore, Quetta, Multan and Peshawar, published on IQAir.
- It has no platform of its own.
- URL: https://www.iqair.com/us/newsroom/revealing-the-invisible-wwf-pakistan

**9. AQI.in (Lahore page).**
- An Indian company that also sells purifiers.
- Detailed health do's and don'ts, cigarette-equivalent figures, data download and API on request.
- 14 languages, none of them Urdu. No forecast was shown.
- URL: https://www.aqi.in/dashboard/pakistan/punjab/lahore

**10. PMD / RMC Punjab "Air Quality & Weather Bulletin".**
- A Lahore table template (temperature, RH, wind, AQ status) on the 0-500 Smog Policy 2017 scale.
- It was empty, dated 01-Jan-1970, so it is effectively not maintained.
- URL: https://rmcpunjab.pmd.gov.pk/WWW/AirQualityUpdate.php

**11. SaafHawa (Code for Pakistan AI hackathon 2026).**
- A two-person, one-week build.
- Personalised advice in English and Urdu (Nastaliq) from open AQI data, using a free LLM in JSON mode with SQLite.
- WhatsApp/SMS is planned. No map, forecast or Roman Urdu.
- URL: https://vikraamkumar-ds.github.io/SaafHawa/about.html

**12. Urdu ClimateGPT (FAST-NUCES, IJACSA 2026).**
- LLaMA 3.1 fine-tuned with LoRA plus RAG for Urdu-script climate Q&A, with air quality as one minor category.
- Scored 0.82 overall against a 0.52 baseline, judged by GPT-4. Roman Urdu is not covered.
- URL: https://thesai.org/Downloads/Volume17No5/Paper_77-Urdu_ClimateGPT_Adapting_LLM_for_Climate_Data.pdf

**13. AQLI (EPIC).**
- Per EPIC, Pakistan's PM2.5 cuts life expectancy by about 3.3 years.
- The interactive map page loaded only as a shell, so its features were not verified.
- URLs: https://epic.uchicago.edu/?p=24541, https://aqli.epic.uchicago.edu/the-index/

### Global platforms

**14. WAQI / aqicn.**
- Lahore page with an Urdu version, a health table, daily forecast, free API and historical platform.
- Data is flagged as unvalidated.
- New (FAQ posted 28 Nov 2026): an MCP connector with 4 read-only tools (city AQI, AQI by location, search stations, stations in a map area). It lets Claude, ChatGPT and Gemini answer live AQ questions for Lahore.
- URLs: https://aqicn.org/city/lahore/, https://aqicn.org/api/mcp/, https://aqicn.org/faq/air-quality-api-maplet-and-mcp/

**15. Google Air Quality API (BreezoMeter technology; the opened pages do not name BreezoMeter).**
- 500 m resolution, 96 h hourly forecast, 30-day history, heatmap tiles and group-specific health recommendations, in 100+ countries.
- Pakistan defaults to the US EPA index.
- The consumer Google Maps layer launched in the US in June 2022 (EPA + PurpleAir data).
- URLs: https://developers.google.com/maps/documentation/air-quality/overview, https://developers.google.com/maps/documentation/air-quality/coverage, https://mapsplatform.google.com/maps-products/air-quality/, https://blog.google/products/search/get-some-fresh-air-outdoors-with-google/

**16. Plume Labs (AccuWeather).**
- AccuWeather's Lahore AQI page uses Plume Labs data and its own 0-250+ scale.
- 24 h hourly plus a 4-day forecast. Data may not be quality-checked.
- The Plume Labs app page claims street-level maps and an ML forecast.
- URLs: https://www.accuweather.com/en/pk/lahore/260622/air-quality-index/260622, https://plumelabs.com/en/air

**17. PurpleAir.**
- A real-time map of low-cost sensors (2-minute updates), with API documentation linked. Sensors are sold.
- The map shell did not load data, so Pakistan coverage was not seen.
- URL: https://map.purpleair.com/

**18. AirNow (US EPA).**
- US only: today and tomorrow forecasts, fire and smoke map, Spanish resources, API.
- Not relevant to Pakistan except as a design reference.
- URL: https://www.airnow.gov/

**19. OpenAQ.**
- A free open API and Explorer map with pollutant and provider filters.
- No AI features on its own site. Pakistan locations were not visible in the captured page.
- URLs: https://openaq.org/, https://explore.openaq.org/

**20. Windy and CAMS.**
- Windy shows CAMS PM2.5, NO2, ozone, SO2 and fire layers for free (since 2020).
- The CAMS global forecast is 5 days at 0.4°, issued twice daily, CC-BY, with downloads from the ADS.
- URLs: https://atmosphere.copernicus.eu/new-cams-layers-windy-platform, https://ads.atmosphere.copernicus.eu/datasets/cams-global-atmospheric-composition-forecasts, https://www.windy.com/ (main layer page did not show AQ details)

**21. Microsoft Aurora.**
- An MIT-licensed research model, not a consumer product.
- 5-day global pollution forecast at 0.4°, which Microsoft says matches or beats CAMS. Managed access is through Foundry.
- URL: https://www.microsoft.com/en-us/research/project/aurora-forecasting/faq/

**22. Ambee.**
- A B2B global API: 5 km standard resolution, 4-day hourly forecast, archive from 2015.
- ML gap-filling for unmonitored areas, plus an "Ambee MCP" for agents. Prices are not shown.
- URL: https://www.getambee.com/api/air-quality

### Conversational and LLM systems (closest research competitors)

**23. VayuChat (Acharya, Pisharodi, Mondal, Batra, Rafiuddin; CODS 2025).**
- The LLM gets the schema, writes Python and runs it in a sandbox, producing charts and tables.
- Models: gpt-oss-20b/120b, Qwen3, Llama, DeepSeek-R1 (via Groq) and Gemini; the UI default is gpt-oss-120b.
- India CPCB daily data 2017-2024 plus census and NCAP funding.
- No maps, forecast, health advice or stated Indic language support. No benchmark scores are published in the paper.
- URLs: https://arxiv.org/html/2511.01046v1, https://huggingface.co/spaces/SustainabilityLabIITGN/VayuChat

**24. VayuBuddy (Patel et al. 2024).**
- The predecessor: code generation over 537 Indian stations.
- Best model Llama 3.1 70B, 39/45 correct. Plots include choropleth maps.
- No advisories. PM2.5 only.
- URL: https://arxiv.org/html/2411.12760v1

**25. Newcastle NL interface (Booth, James, Solaiman; *Sustainability* 18(11), June 2026).**
- An LLM turns plain-language questions on smart-city air-quality data into executable database queries, then auto-generates charts.
- It benchmarks LLMs on text-to-SQL, where GPT models were best.
- This is the direct contrast to Airlume's "never SQL" rule.
- URL: https://eprints.ncl.ac.uk/312205

**26. TUM urban digital twin + LLM (Kanna & Kolbe, ISPRS Annals, July 2025).**
- An LLM translates natural-language questions into geospatial and temporal operations over a 3D CityGML twin and SensorThings sensor data.
- It is the nearest "3D digital twin + NL" precedent, though not air-quality specific.
- URL: https://isprs-annals.copernicus.org/articles/X-G-2025/469/2025/

**27. CityLLM (UNSW, arXiv July 2026).**
- A LangGraph agent writes SQL/Cypher over Rotterdam 3D city data.
- Uses an explicit "cannot answer" action and shows results on a map.
- gpt-oss-120b scored 100% on 54 queries.
- No air-quality data.
- URL: https://www.alphaxiv.org/abs/2607.14542.md

**28. LLM AQ interface via MCP (Pan & Nipu, ISAECT 2025).**
- The LLM operates MCP tools over real-time sensor data on a Django backend.
- Expert ratings: 4.78 accuracy, 4.82 completeness and 4.84 low-hallucination, out of 5.
- URL: https://arxiv.org/abs/2511.03706v3

**29. Instructor-Worker LLM over Google AQ API (Gao et al. 2025).**
- A reasoning LLM writes API calls (safety-checked, then run with exec), and workers summarise the results.
- Case study: LA wildfires, with health advice compared to Google's using BERTScore (lowest F1 0.793).
- No spatial analysis.
- URL: https://arxiv.org/html/2503.00566v1

**30. AirGPT (Song, Ma, Ran; npj Climate and Atmospheric Science 8:179, May 2025).**
- Literature-grounded LLM plus analysis tools, with Beijing case studies.
- Reports higher accuracy than GPT-4o on AQ tasks; no figures on the page.
- URL: https://scholars.hkbu.edu.hk/en/publications/airgpt-pioneering-the-convergence-of-conversational-ai-with-atmos/

**31. Other LLM work found.**
- **EnQyMo (PUC-Rio):** RAG-based LLM alerts for indoor AQ, lab proof of concept only. https://arxiv.org/pdf/2609.17954
- **Kraków study:** multimodal LLMs reading kriged PM2.5 maps; commercial models were better, and an AQI-style colour scale helped by up to 32%. https://www.mdpi.com/2073-4433/17/1/2
- **GPT4AP:** a GPT-2 forecasting backbone, not conversational. https://arxiv.org/html/2603.29974v1

---

## C. Where Airlume is ahead, where it is behind, and what is not a differentiator

### Ahead (verified gaps in every competitor checked)

1. **Reverse-engineered, published method for the official Punjab AQI and city index.**
   - The portal links no methodology. EPA's forecast letter gives no accuracy figures. No other product claims to reproduce the portal's numbers.
   - 99.75% / 435-of-435 exactness is Airlume's strongest and most defensible contribution, because it lets anyone audit the government figures.
2. **Above-500 values on the government network, using the government's own formula.**
   - The portal caps at 500.
   - The claim is narrow: IQAir already shows values above 500 for Lahore (535 on 2 Nov 2026), but from its own US-EPA computation over mixed sensors.
   - What is unique is "what the portal would show if uncapped", not "above 500" in general.
3. **A forecast benchmarked against the official forecast.**
   - Nobody else publishes skill for the Punjab forecast.
   - The −12 AQI result is at a 1-hour horizon only, which is the easiest horizon (see "behind").
4. **Roman Urdu questions.**
   - No competitor I opened states Roman Urdu support. EcoBot takes Urdu, Urdu ClimateGPT uses Urdu script, and SaafHawa outputs Nastaliq.
   - Caveat: EcoBot runs on WhatsApp, where Pakistanis commonly type Roman Urdu. Its handling is undocumented, not disproven. Test it before claiming exclusivity.
5. **No-code, no-SQL structured form for an air-quality chat.**
   - This is a real contrast with VayuChat and VayuBuddy (Python), Newcastle (SQL) and CityLLM (SQL/Cypher).
   - It gives verifiability and safety: the answer sentence is written by code, so it cannot hallucinate numbers.
   - See "not a differentiator" below for the limit on this.

### Behind

1. **Reach and distribution.**
   - EcoBot is government-run, free and on WhatsApp, with no install, and has been live since Oct 2025.
   - The portal is official. IQAir and WAQI are global brands with apps and alerts.
   - Airlume is a Streamlit web app with no mobile app, no push alerts and no WhatsApp.
2. **Station density in Lahore.**
   - Airlume uses 11 government stations. IQAir aggregates 53 in Lahore. The Urban Unit's open network (160 monitors in 14 cities) is visible on WAQI and IQAir.
   - Airlume's spatial estimate rests on far fewer points.
3. **Forecast horizon.**
   - Competitors: IQAir 7 days, Google 96 h, CAMS and Aurora 5 days, AccuWeather 4 days, and the EPA claims hourly for 7 days.
   - Beating a 1-hour forecast by 12 points does not show useful skill at the horizons people plan around (6-48 h).
4. **Archive length.**
   - About 2 months (since Oct 2026), part of one smog season.
   - VayuChat has 2017-2024. IQAir, WAQI, OpenAQ and Ambee (from 2015) all have multi-year history.
   - Any seasonal claim from Airlume is thin.
5. **The "ask AQ in plain English" value is now commoditised.**
   - Since 28 Nov 2026, any Claude, ChatGPT or Gemini user can attach WAQI's MCP connector and ask "how is Lahore's air?" with live data.
   - Airlume must win on correctness, government-formula fidelity, maps and refusal behaviour, not on conversation itself.
6. **Published evaluation of the language layer.**
   - VayuBuddy (45 questions), CityLLM (54) and Pan & Nipu (expert ratings) report numbers. The brief gives none for Airlume's form-filling or refusals.
7. **Data access.**
   - WAQI, OpenAQ, Google, Ambee and CAMS offer APIs or downloads. Airlume's brief mentions none.
8. **Urdu-script output.**
   - WAQI has an Urdu page and SaafHawa writes Nastaliq. Airlume's answers appear to be English only (brief unclear).

### Not a differentiator (do not claim these as novel)

- **A chat interface:** EcoBot, VayuChat, VayuBuddy, WAQI MCP, Pan & Nipu and Newcastle all have one.
- **Using gpt-oss-120b on Groq:** VayuChat offers exactly this, and CityLLM used gpt-oss-120b.
- **Refusing questions it cannot represent:** CityLLM has an explicit "cannot answer" action.
- **The typed-form design.** It is a form of constrained tool or function calling, the same family as MCP tools (WAQI, Pan & Nipu) and API-call generation (Gao et al.). The novelty lies only in the combination and a measured comparison against code generation.
- **Health advisory:** the portal, EcoBot, IQAir, Google, AQI.in and AirNow all provide one.
- **CAMS use:** Windy shows CAMS free, and the EPA forecast already uses CAMS as an input. Validating CAMS against Punjab stations has some value; displaying CAMS has none.
- **Estimates for unmonitored areas.** Google (500 m), Ambee (5 km ML gap-filling), CAMS and Aurora grids already do this. It only counts if Airlume shows leave-one-station-out error.
- **Showing above 500 in general:** IQAir does it (see "ahead" item 2 for the narrow claim).
- **"3D" by itself.** Extruded columns on 11 points look good but add no analytic capability. The TUM work uses real 3D city models. The "digital twin" label may draw examiner pushback without simulation or what-if capability.

---

## D. Cheap improvements, ranked by value

1. **Publish a frozen language-layer benchmark. Highest value, 2-4 days.**
   - About 120-150 questions: English and Roman Urdu, a mix of answerable and deliberately unanswerable.
   - Report form-fill exact match, answer correctness, and refusal precision/recall, each with a 95% CI.
   - Run the same questions through a VayuChat-style code-generation baseline with the same gpt-oss-120b on Groq.
   - This answers "chat is not novel" with evidence, and gives the paper its main table.
2. **Extend forecast evaluation to 3, 6, 12, 24 and 48 h. 1-2 days.**
   - Compare against persistence, the portal's forecast where it exists, and CAMS.
   - Report MAE with CIs and hit rate on threshold categories (e.g. "will it exceed 300?").
   - Without this, the forecast claim is weak next to the 4-7-day horizons everywhere else.
3. **Validate the spatial estimate with leave-one-station-out. 1 day.**
   - Use the 11 Lahore stations. Report MAE with a CI, and compare with CAMS at the same points.
   - Label the map with the error. This turns a commodity feature into a measured one.
4. **Release the reconstructed AQI and city-index functions as an open method note or small package, plus a "portal audit" panel. 1-2 days.**
   - Example panel: count of station-hours in Nov 2026 where the true value exceeded 500 but the portal showed 500.
   - This is Airlume's one unique asset. Making it citable and visible strengthens both the paper and the viva.
5. **Add code-written Urdu-script answers and a head-to-head Roman Urdu test against EcoBot. 1 day.**
   - Templates keep the "code writes the sentence" rule, so no LLM translation risk.
   - Run 20 identical Roman Urdu questions to EcoBot on WhatsApp and record the outcomes. This turns an unverified exclusivity claim into evidence.
6. **Offer a CSV download of the archive (portal-derived data only, never WAQI). Half a day.**
   - Optionally add a read-only JSON endpoint, rate-limited.
   - Closes the data-access gap and makes the archive useful to others. Also note in the report, as a future option, ingesting the Urban Unit open network if its licence permits; it is denser than the government network.

---

## E. URLs opened (all 11 December 2026)

Failures and stored copies are marked.

1. https://arxiv.org/html/2511.01046v1 (VayuChat)
2. https://arxiv.org/html/2411.12760v1 (VayuBuddy)
3. https://arxiv.org/html/2503.00566v1 (Instructor-Worker LLM)
4. https://aqi.punjab.gov.pk (stored copy, last updated "July 30"; live fetch blocked)
5. https://huggingface.co/spaces/SustainabilityLabIITGN/VayuChat
6. https://dawn.com/news/2028267
7. https://tribune.com.pk/story/2576340/mapping-the-smog-punjabs-real-time-strategy-for-cleaner-air (labelled native advertising)
8. https://tribune.com.pk/story/2571075/punjab-launches-ai-based-system-to-tackle-smog-and-improve-air-quality
9. https://epd.punjab.gov.pk/aqi
10. https://mwm.ai/apps/aqipunjab/6754648514
11. https://aqfund.epic.uchicago.edu/news/the-urban-unit-of-pakistan-installs-160-air-quality-monitors-first-effort-of-its-kind-in-the-country/
12. https://www.iqair.com/us/pakistan/punjab/lahore (opened twice)
13. https://www.aqi.in/dashboard/pakistan/punjab/lahore
14. https://pakairquality.github.io/paqi_dashboard/about
15. https://www.iqair.com/air-quality-monitors/air-quality-app
16. https://aqi.punjab.gov.pk/health-advisory (stored copy)
17. https://aqicn.org/city/lahore/
18. https://developers.google.com/maps/documentation/air-quality/overview
19. https://www.purpleair.com/map (redirect) and https://map.purpleair.com/
20. https://developers.google.com/maps/documentation/air-quality/coverage
21. https://explore.openaq.org/
22. https://aqicn.org/api/mcp/
23. https://arxiv.org/html/2603.29974v1 (GPT4AP)
24. https://arxiv.org/pdf/2609.17954 (EnQyMo)
25. https://scholars.hkbu.edu.hk/en/publications/airgpt-pioneering-the-convergence-of-conversational-ai-with-atmos/
26. https://arxiv.org/html/2511.03706v3 (rate-limited twice; not read)
27. https://isprs-annals.copernicus.org/articles/X-G-2025/469/2025/
28. https://www.alphaxiv.org/abs/2607.14542.md (CityLLM)
29. https://www.airnow.gov/
30. https://www.windy.com/-PM2-5-pm2p5?pm2p5,31.520,74.358,8 (no AQ details in fetched HTML)
31. https://atmosphere.copernicus.eu/charts/packages/cams/ (JavaScript shell, no content)
32. https://ads.atmosphere.copernicus.eu/datasets/cams-global-atmospheric-composition-forecasts
33. https://atmosphere.copernicus.eu/new-cams-layers-windy-platform
34. https://www.microsoft.com/en-us/research/project/aurora-forecasting/faq/
35. https://www.aqli.epic.uchicago.edu/country-spotlight/pakistan/ (failed: robots.txt unreachable)
36. https://rmcpunjab.pmd.gov.pk/WWW/AirQualityUpdate.php
37. https://www.dawn.com/news/1946393
38. https://plumelabs.com/en/air
39. https://epd.punjab.gov.pk/system/files/AQI%20FORECASTING%20AND%20ADVISORIES%20SYSTEM%20BY%20EPA%20PUNJAB_1.pdf
40. https://www.thenews.pk/print/1436189-punjab-launches-modern-air-quality-forecast-system
41. https://tribune.com.pk/story/2628062/real-time-air-quality-dashboard-launched
42. https://propakistani.pk/2025/10/10/punjab-citizens-can-now-check-real-time-air-quality-with-new-ecobot/
43. https://www.dawn.com/news/1955667/pakistan-bets-on-ai-to-tackle-smog-crisis
44. https://www.iqair.com/us/newsroom/revealing-the-invisible-wwf-pakistan
45. https://dailytimes.com.pk/1381986/punjab-launches-first-ever-environment-whatsapp-chat-box/
46. https://www.pakwheels.com/blog/punjab-launches-first-ever-ai-powered-ecobot-to-fight-smog-and-pollution
47. https://www.accuweather.com/en/pk/lahore/260622/air-quality-index/260622
48. https://support.google.com/maps/answer/12156048 (failed)
49. https://www.getambee.com/api/air-quality
50. https://blog.google/products/search/get-some-fresh-air-outdoors-with-google/
51. https://arxiv.org/abs/2511.03706v3
52. https://eprints.ncl.ac.uk/312205
53. https://link.springer.com/article/10.1007/s44274-025-00412-6 (failed)
54. https://www.mdpi.com/2073-4433/17/1/2
55. https://vikraamkumar-ds.github.io/SaafHawa/about.html
56. https://thesai.org/Downloads/Volume17No5/Paper_77-Urdu_ClimateGPT_Adapting_LLM_for_Climate_Data.pdf
57. https://www.dawn.com/news/1947985
58. https://tribune.com.pk/story/2638247/lahores-aqi-soars-to-535-early-morning-as-air-pollution-reaches-hazardous-levels
59. https://bolnews.com/pakistan/lahores-air-toxic-rises-as-aqi-hits-1000-sparking-health-alarms
60. https://mapsplatform.google.com/maps-products/air-quality/
61. https://www2.purpleair.com/pages/api (failed)
62. https://openaq.org/
63. https://aqicn.org/faq/air-quality-api-maplet-and-mcp/
64. https://www.iqair.com/profile/theurbanunit
65. https://aqicn.org/station/country/pk/pakistan
66. https://epic.uchicago.edu/?p=24541
67. https://aqli.epic.uchicago.edu/the-index/ (navigation shell only)
