# Airlume forecast: literature review and positioning note

Written 18 Dec 2026 for the Airlume team (FYP, BS Data Science, UMT Lahore). Purpose: place the 18 Dec 2026 forecast-met result (see `docs/research/forecast-met-2026-12-18.md` and its pre-registration) against published work, so the team can adapt it for report Chapter 2 and a paper.

How this was compiled. Every source below was opened (abstract page, full text, publisher record or bibliographic index) during this session with web search and fetch. Numbers are quoted from those pages. Where a detail could not be confirmed from the page that was read, it is marked **[unverified]**. Many 2024 to 2026 items are arXiv preprints or news reports, not peer-reviewed papers; this is stated next to each one. Error figures from different studies are **not comparable** with Airlume's: most report PM2.5 in µg/m³, Airlume reports the Punjab portal's AQI (0 to 500, capped), and targets, horizons and periods differ.

Airlume's result, in one paragraph (from the scored file). Lahore city AQI (Punjab EPA portal index), hourly, 8 Oct to 17 Dec 2026. Gradient-boosted per-lead models using AQI history, the Open-Meteo Previous Runs weather forecast issued two days before each target hour, and the portal's and CAMS's published forecasts (only issues available at the origin). Candidate chosen on 30 Oct to 2 Dec (34 test days), scored once on 3 to 17 Dec (15 to 16 test days), whole-day bootstrap 95% intervals. On the hold-out at 24 h the weather-aware model (`gbm_met_src`) had 6.9 AQI points less mean absolute error than the 3 Dec model without weather [95% CI -13.0, -1.5] and 8.5 less than persistence [-18.1, -2.5]; at 1 h it had 10.0 less than the portal's own forecast [-15.7, -5.5]; at 3 h and 6 h it was not measurably different from the portal (-3.2 [-8.2, 2.3]; +5.8 [-3.8, 16.6]). A daily-profile baseline (`diurnal_blend`) matched it at 24 h (MAE 50.2 vs 51.2). The 80% range (quantile boosting plus split-conformal widening) covered 81.0 to 83.3% in development but 66.6 to 82.2% on the hold-out (12 h lowest). Separately, Airlume reproduces the portal's station AQI exactly on 99.74% of 5,436 station-hours and its city index on 464 of 464 hours, and has documented unannounced method changes by the portal.

---

## Part 1. What the literature contains, by theme

### Theme 1. PM2.5 and AQI forecasting for Lahore, Pakistan, the Indo-Gangetic Plain and South Asia (2019 to 2026)

**Lahore and Pakistan, statistical and machine learning**

| Study | Place, target | Method | Horizon | Weather input | Evaluation design | Reported error | Note for Airlume |
|---|---|---|---|---|---|---|---|
| Bhatti et al. (2021), IEEE Access | Lahore, PM2.5 | SARIMA, factor analysis, HYSPLIT | next year | none (pollutants only) | not stated on abstract page | no accuracy metric in abstract | Long-range trend, not operational forecasting |
| Waseem et al. (2022), Processes | Lahore, Islamabad, Karachi; PM2.5 (US embassy monitors via AirNow) | Prophet, LSTM, LSTM encoder-decoder | 30 days (daily), 72 h (hourly) | World Weather Online weather (temperature, humidity, wind, etc.); the paper does not say whether test-period weather was a forecast or an archive of observed weather | temporal split, hourly test set is the last 72 h only | Lahore hourly MAPE 11.7% (encoder-decoder), daily 28.2%; no MAE/RMSE, no significance tests (authors list both as limitations) | Tiny hourly test set; weather vintage unstated, so look-ahead cannot be ruled out |
| Imtiaz, Nakamura, Nasim & Rezaee (2023), IGC policy brief | Lahore, PM2.5 | day-ahead model using government and private (PAQI) monitor data | 1 day | not described | randomised SMS experiment with about 1,000 residents | forecast accuracy not reported in the brief; residents valued forecasts (mean willingness to pay PKR 238 for two more months) | Evidence that Lahore residents value forecasts; also says official data was seen as unreliable and inaccessible |
| Iftikhar et al. (2024), Frontiers in Environmental Science | Islamabad, Lahore, Karachi, Peshawar; daily PM2.5 | AR, ARMA, exponential smoothing, Theta, NNAR and weighted ensembles | 1 day | none (authors list this as a limitation) | chronological 60/20/20 split, expanding window | Lahore forecast-observation correlation 0.86; validation-weighted ensemble best in all cities | Univariate; no persistence baseline reported on the page read |
| Qureshi, Hashem, Iftikhar & Rodrigues (2025), Symmetry | same four cities; daily PM2.5 (IQAir) | STL decomposition plus SVR, XGBoost, NNETAR, ELM | 1 day | none (stated) | "out-of-sample validation" (split not visible on page) | Lahore RMSE 12.5, MAE 10.1 µg/m³ | Univariate; no naive baseline seen |
| Qadir et al. (2025), PeerJ Computer Science | Lahore; six-level smog class from AQI | CNN, LSTM, RF, DT, SVM, KNN | none stated (concurrent inputs) | none (weather not available, per authors) | 80/20 stratified **random** split | PM2.5 class accuracy up to 0.99 | Random split of hourly series plus concurrent pollutant inputs: these scores do not measure forecasting skill |
| Zeeshan & Malik (2025 preprint; published in Gases 2026 per preprint page) | Lahore, daily AQI, Oct to Nov | RF, XGBoost | not defined | temperature, wind; source vague (one cited source is a forecast website) | 80/20 **random** split | R² 0.987 to 0.988 | Random split; not an operational test |
| Sadiq & Uddin (2025), EQA | Lahore and Karachi, PM2.5 (Pak-EPA, 2021 to 2023) | one-hidden-layer ANN | next day ("previous day's value") | Pakistan Meteorological Department daily temperature, humidity, wind; appear to be observed records | split proportions not given | Lahore test R² 0.908, RMSE 39.2 | Observed same-period weather used as predictor: look-ahead likely for a forecast use |
| Haseeb et al. (2026), Atmosphere | Lahore, daily PM2.5 | weighted RF/XGBoost/CatBoost ensemble | short-term daily | **ERA5 reanalysis** plus MODIS AOD and Sentinel-5P gases | train 2019 to 2023, test 2024 (chronological) | ensemble R² 0.77, RMSE 23.4 µg/m³; Diebold-Mariano tests vs single models | Good chronological split, but reanalysis and same-day satellite inputs are not available at forecast time |
| PeshGo (Kanwal & Khan, 2026), Devpost project page, not peer reviewed | Lahore, PM2.5 (OpenAQ, 78 monitors) | quantile gradient boosting (10/50/90th) plus conformal calibration | 24 h | "Open-Meteo ERA5 weather", CAMS PM2.5, NASA FIRMS fires | split fixed in config before training, 24 h purge; test April 2025 to October 2026 | MAE 19.19 µg/m³; 3.7% worse than persistence over the whole test, 15.8% better in winter; raw 10 to 90% band covered 54%, calibrated 92%; 68% on hazardous hours | Closest competitor. ERA5 is a reanalysis, so if it supplies the target-hour weather the test is not operational [whether ERA5 is used at future hours is not stated on the page] |
| Naveed, Ahmad & Omar (2026), EGU abstract | Pakistan, hourly PM2.5 maps | gradient-boosted tree ensemble | estimation, not forecasting | ERA5-Land | cross-validation (no metrics given) | none reported | Spatial estimation, shows ERA5 is the default met source in Pakistan work |

Also opened: Ahmad et al. (2025), Environmental Science: Advances (Lahore 2019 PM-meteorology regressions, no forecasting); Majeed et al. (2026), PLOS ONE (Karachi and Peshawar AQI regression; horizon not stated on the page read). One Pakistan-authored AQI paper found in search, Latif et al. (2025), PLOS ONE, was **retracted** in February 2026 and uses Italian data; do not cite it.

**Indo-Gangetic Plain and South Asia, chemical transport and operational systems**

| Study | System | Horizon | Weather | Reported skill | Note |
|---|---|---|---|---|---|
| Jena et al. (2021), Scientific Reports | Delhi Air Quality Early Warning System: WRF-Chem at 10 km/2 km/400 m with assimilation of MODIS AOD and 37 surface PM2.5 stations | 72 h, issued daily | operational IITM-GFS analysis and forecast | hourly PM2.5 day 1 to 3: normalised mean fractional error 36.3 / 38.1 / 40.5%, r about 0.52 / 0.53 / 0.40; EDGAR-HTAP emissions under-predicted Delhi PM2.5 by about 52% | Operational and honest about day-3 decay; no persistence comparison |
| Yadav et al. (2025), JGR Atmospheres | Delhi: WRF-Chem (AQEWS), SILAM, DM-Chem, IFS, GEOS-FP, GEFS-Aerosols, GEOS-ML vs 39 CPCB stations | operational forecasts | operational | WRF-Chem/AQEWS highest performance index (87), GEOS-ML 70, IFS 60, GEFS-Aerosols 47 | Multi-model operational comparison; CAMS not named on the page read |
| Ignatious & Rafiuddin (2025), CEEW issue brief | Delhi AQEWS (WRF-Chem 400 m) and IMD SILAM, day-1 forecasts, winters 2023-24 and 2024-25 | day 1 | operational | WRF-Chem PM2.5 MAPE 35% (SILAM 49%); AQI above 400 caught on 1 of 15 days in 2023-24 and 5 of 14 in 2024-25 | Independent audit of a government forecast; also reports modelled data cannot be downloaded. No persistence baseline in the text read |
| Agarwal, Stevenson & Heal (2024), ACP | WRF-Chem over northern South Asia, Sep to Nov 2016 | hindcast (not a forecast) | ERA5 | November PM2.5 under-estimated by 26% over Delhi; night-time wind over-estimated by up to 1.5 m/s | Peaks under-predicted, consistent with Airlume's finding that CAMS runs low |
| Zhou et al. (2026), ACP | WRF-Chem for India 2022, source attribution | hindcast | ERA5 | annual bias 0.2 ± 16.9 µg/m³ at 288 sites; transboundary 27% of population-weighted PM2.5 | Hindcast; emissions focus |
| Shahid et al. (2025), Natural Hazards | MERRA-2 aerosols, north-east Pakistan, Nov 2021 haze, Lahore lidar and AERONET | hindcast | reanalysis | model AOD 0.2 to 0.3 low vs MODIS in November | Boundary-layer control of Lahore haze |
| Cambridge Judge Business School (2026), "Delhi air quality forecast, Issue 02" | statistical model: calendar climatology ±9 days plus festival and crop-calendar terms plus history | 14 days, daily | none described | earlier issue: daily network PM2.5 bias +16.0 µg/m³, WAPE 17.8%; 90% intervals held 81 of 83 observations | A climatology-based forecast with published interval coverage; close in spirit to Airlume's diurnal baseline |
| Islam et al. (2026), arXiv preprint (CAFE-AQI) | Bangladesh, next-day maximum AQI | day ahead | not mentioned on page | MAE 9.76 AQI; 3.63 lower than persistence [3.49, 3.76]; 90% conformal intervals covered 92.09% | South Asian AQI forecast with persistence baseline and conformal intervals; random vs time split not stated on page |

Punjab's own forecast. EPA Punjab announced an "AI-powered" AQI forecasting and advisory system by letter of 26 Sep 2025, using station data, PMD, SUPARCO, NASA and CAMS inputs, with hourly AQI for 7 days and a weekly Friday review by a working group and technical committee (EPA Punjab, 2025). Its technical committee approved a five-day model on 4 Oct 2025 (Dawn, 2025a; Express Tribune, 2025). None of these documents gives an accuracy or validation figure. In September 2026 the department launched an AQI Punjab dashboard with ICIMOD, adding forecasting and satellite features, on 59 stations (Dawn, 2026).

### Theme 2. Look-ahead leakage: observed or reanalysis weather used as if it were a forecast

- General: Kapoor and Narayanan (2023) catalogue leakage in machine-learning-based science; their survey found leakage reports covering 294 papers in 17 fields, and their taxonomy includes temporal leakage (test data from before the training data) and features not legitimately available. Hewamalage, Ackermann and Bergmeir (2023) give forecast-specific advice: leakage from normalising or decomposing the whole series before splitting, and from using future information in features.
- Size of the effect for sequence models: Albelali and Ahmed (2025, arXiv) found leaky sequence construction inflated LSTM accuracy by up to 20.5% in RMSE under 10-fold cross-validation, and under 5% with ordinary 2-way and 3-way splits.
- Concurrent inputs: Wang and Du (2026, arXiv) separate "same-hour estimation" from forecasting for Beijing PM2.5; same-hour XGBoost reached RMSE 14.0, while true forecasts at 1, 6 and 24 h had RMSE 20.2, 54.1 and 80.8 and beat persistence by only 5.7%, 11.8% and 17.6%. This is the clearest published illustration we found that concurrent inputs make a model look much better than a forecast can be.
- Reanalysis as a forecast surrogate is common and usually stated: PM2.5-GNN (Wang et al., 2020) uses ERA5 offline and GFS forecasts only in its online deployment; MDSTNet (Yin et al., arXiv, 2025) uses the next 48 h of ERA5 as "forecast surrogates"; Feng et al. (2023) run a deep-learning model on ERA5 in hindcast mode and say a real system would need real-time NWP input. Kleinert, Leufen and Schultz (2021) use COSMO-REA6 reanalysis for German ozone.
- Operational inputs done properly: Fan et al. (2023) train and evaluate ozone and PM2.5 models on archived operational WRF ensemble forecasts in the US Pacific Northwest (but with 10-fold cross-validation); Jena et al. (2021) and Yadav et al. (2025) evaluate operational chemical-transport forecasts.
- Rolling origin changes conclusions: Garcia Crespi, Yubero Funes and Alfosea Simon (2026, arXiv) report that XGBoost looked good under a static split for PM10 but was not consistently better than persistence under rolling-origin evaluation; da Silva and Monahan (2026, arXiv) report that switching between static and rolling-origin protocols changed the winning model at 35.3% of European and 31.5% of US stations.
- Weather archive available: Open-Meteo's Previous Runs API returns what each model run predicted 24 to 168 h before the valid time (`_previous_day1` to `_previous_day7`), with most models archived from January 2024; the provider lists forecast-skill assessment and bias-correction training as intended uses (Open-Meteo, n.d.).
- Gap found: **we did not find a published study that measures, for PM2.5 or AQI in South Asia, how much skill is lost when observed or reanalysis weather is replaced by archived forecast weather of the correct vintage.** Searches used: "air quality forecasting machine learning reanalysis meteorology versus forecast meteorology skill overestimated operational"; "PM2.5 machine learning forecast using observed meteorology instead of forecast meteorology overestimates performance perfect prognosis"; "air quality forecasting deep learning forecast meteorology observed meteorology accuracy decrease"; "PM2.5 forecast neural network trained with reanalysis tested with GFS forecast meteorology error increase"; "Lahore PM2.5 forecast archived weather forecast previous runs OR forecast meteorology OR GFS forecast machine learning".

### Theme 3. Evaluation practice

- Rolling origin: Tashman (2000) is the standard review of out-of-sample tests and the fixed vs rolling origin distinction (as cited by Hewamalage et al., 2023); Hyndman and Athanasopoulos (Forecasting: Principles and Practice, 3rd ed.) call it "evaluation on a rolling forecasting origin".
- Baselines: Hewamalage et al. (2023) describe the naive (persistence) forecast as trivial yet competitive and the seasonal naive as the minimum benchmark for seasonal series. Kleinert et al. (2021) report that their neural ozone model added no value over a monthly-mean climatology after two days, the same pattern as Airlume's 24 h tie with the daily-profile baseline. Ryan, Piety and Luebehusen (2000) set a benchmark for operational ozone forecasts as about 40% skill over persistence.
- Skill scores: skill relative to a reference (1 minus the ratio of errors) is standard; Murphy (1988) is the usual citation for MSE-based skill scores [unverified: bibliographic details not opened in this session].
- Significance: Diebold and Mariano (1995) test equal predictive accuracy and allow serially correlated, non-Gaussian loss differentials; Haseeb et al. (2026) and Nicolaysen (2026) use it in air-quality and energy forecasting.
- Dependence-aware intervals: Künsch (1989) introduced the block bootstrap for stationary series (resampling blocks of consecutive observations). Airlume's whole-day bootstrap is a block bootstrap with 24-hour blocks.
- Pre-registration: Nosek et al. (2018) argue that confusing postdiction with prediction inflates confidence and that registering the analysis before seeing outcomes keeps them apart; Hofman et al. (2023, arXiv) adapt pre-registration to predictive modelling to prevent test-set reuse; Nicolaysen (2026, arXiv) is an example of a timestamped preregistered forecast comparison (carbon intensity). **We found no pre-registered air-quality forecast evaluation** (search: "preregistered air quality forecast evaluation PM2.5 pre-registration hold-out study").

### Theme 4. Uncertainty: quantile regression and conformal prediction

- Foundations: split conformal prediction gives finite-sample marginal coverage for any regression model under exchangeability (Lei et al., 2018); conformalised quantile regression combines quantile models with conformal calibration so interval width adapts to the input (Romano, Patterson and Candès, 2019); calibration and sharpness are the two goals of a probabilistic forecast (Gneiting, Balabdaoui and Raftery, 2007).
- Why split conformal under-covers in time series: exchangeability fails under drift. Barber et al. (2023) bound the coverage loss and propose weighted quantiles that weight recent data; Gibbs and Candès (2021) propose adaptive conformal inference (ACI), which updates the miscoverage level online and achieves the target long-run coverage without distributional assumptions; Zaffran et al. (2022) study ACI's learning rate and propose AgACI, a parameter-free aggregation, demonstrated on day-ahead electricity prices; Angelopoulos, Candès and Tibshirani (2023) add a control-theory (PID) view that tracks trend and seasonality in the scores; Xu and Xie (2021) propose EnbPI for dynamic time series.
- Air-quality evidence: under spatial covariate shift, split conformal for African PM2.5 maps covered 65.3% at a 90% target in East Africa (Adjei et al., 2026, arXiv); PeshGo's raw 10 to 90% gradient-boosting band covered 54% before conformal calibration and its calibrated range held only 68% of hazardous hours (Devpost, 2026); CAFE-AQI reports 92.09% at 90% in Bangladesh (Islam et al., 2026, arXiv); Murad et al. (2021) compare Bayesian neural networks, deep ensembles, MC dropout and SWAG for air-quality forecast uncertainty.
- Airlume's hold-out under-coverage (66.6 to 82.2% for an 80% target, after 81 to 83% in development) is what this theory predicts when the calibration window (last 7 days of each training fold) is followed by a change in regime in December.

### Theme 5. Official AQI forecasts and AQI methods: evaluations, transparency, audits

- Official forecasts vs simple baselines: Ryan et al. (2000) (mid-Atlantic ozone, about 40% skill over persistence); Berlinghieri et al. (2026), Bulletin of the American Meteorological Society, evaluated HRRR-Smoke, CAMS, GEOS-CF, NAQFC, an ensemble and Aurora against persistence over 30 US urban areas in 2023 and found that for deciding whether to go out no forecast reliably beat the morning monitor reading, while most beat persistence for choosing when to go out; Ignatious and Rafiuddin (2025) audited Delhi's operational forecast (above). **We found no published evaluation of the Punjab EPA's forecast** (searches: "evaluation of Punjab EPA AQI forecast accuracy Lahore government forecast compared observations"; "Lahore AQI forecast evaluation persistence baseline hold-out").
- Method documents: US EPA Technical Assistance Document for the Reporting of Daily Air Quality, EPA-454/B-24-002, May 2024, with the AirNow page showing a later modification in May 2026 (US EPA, 2024; AirNow page); the PM2.5 AQI breakpoints changed from 6 May 2024 (Good now 0 to 9.0 µg/m³, Hazardous from 225.5) (US EPA, 2024 fact sheet). India's National AQI (launched 17 Oct 2014) needs at least three pollutants including PM2.5 or PM10 and at least 16 hours of data per sub-index (Indian Economic Service, n.d., Arthapedia). China revised its AQI technical regulation as HJ 633-2026, effective 1 Mar 2026, replacing the 2012 trial standard, with revised PM sub-index limits and new data-completeness rules (Ministry of Ecology and Environment, 2026).
- Audits and reporting integrity: Ghanem and Zhang (2014) found that about half of Chinese cities reported dubious PM10 values with a discontinuity at the "blue sky" cutoff; Stoerk (2015) used Benford's law to argue that Beijing's statistical misreporting likely ended in 2012; Greenstone et al. (2022) found reported PM10 rose 35% immediately after Chinese monitoring was automated. India's CPCB acknowledged in Nov 2026 that hourly PM readings above 999 µg/m³ are excluded from the AQI as out of instrument range and that the 2015 method is under review (Free Press Journal, 2026).
- Lahore specifically (news reports, not peer reviewed): EPA Lahore adopted a new AQI formula in Dec 2021 that reportedly lowered figures by about 25% (The News, 2021); in Oct 2025, analysts alleged stations were switched off at night, which the department called a technical glitch (Dawn, 2025b); the Punjab dashboard showed the same PM2.5 giving different AQI values, AQI shown with PM2.5 missing, the wrong dominant pollutant, and a removed 24-hour trend section (Minute Mirror, 2025); the department's headline figure was an 8 am to 3 pm daytime average (Pakistan Today, 2025).

### Theme 6. Conversational and natural-language interfaces to environmental data

- Surveys: Shen et al. (2022) review 57 visualisation-oriented natural language interfaces and describe the pipeline (query interpretation, data transformation, visual mapping, dialogue management) and open problems (ambiguity, context, discoverability).
- LLM pipelines that write code: LIDA (Dibia, 2023) generates, executes and filters visualisation code; VayuBuddy (Patel et al., 2024, arXiv) has an LLM write Python over Indian government sensor data and benchmarks 7 LLMs on 45 questions; VayuChat (Acharya et al., 2025, arXiv) returns executable Python and charts over CPCB data.
- Structured specifications and tools: Sah et al. (2024, arXiv) have the LLM produce an analytic specification (attributes, tasks, recommended charts) to make the translation explainable; Pan and Nipu (2025, arXiv; ISAECT 2025) expose air-monitoring functions to an LLM as Model Context Protocol tools, reporting expert ratings of 4.78 to 4.84 out of 5 for accuracy and hallucination.
- Risk of generated queries: Pedro et al. (2025, ICSE) show prompt-to-SQL injection in LangChain and LlamaIndex applications, find it in five real-world apps and propose four defences. This is the security case for Airlume's rule that the model fills a typed form and never writes SQL or code.
- Local deployment: Punjab's EPCCD launched "EcoBot", a WhatsApp chatbot answering messages such as "meri hawa kaisi hai?" with current AQI, in English and Urdu, for four cities (Dawn, 2025c). So a conversational AQI service already exists in Punjab; Airlume's difference must be stated in terms of what it answers (history, comparisons, forecasts, maps) and how (typed form, code-written answers), not in terms of being the first chatbot.

---

## Part 2 (a). Related Work (draft for Chapter 2 or the paper; about 800 words)

**Forecasting air quality in Lahore and the Indo-Gangetic Plain.** Operational forecasting in the region is dominated by chemical transport models. Delhi's Air Quality Early Warning System couples WRF-Chem with data assimilation and operational weather forecasts, and its day-1 to day-3 PM2.5 error grows from 36% to 41% normalised fractional error (Jena et al., 2021). A multi-model comparison found WRF-Chem the strongest of seven regional and global systems for Delhi (Yadav et al., 2025), yet an independent audit found it caught only one of fifteen severe-AQI days in winter 2023-24 (Ignatious & Rafiuddin, 2025). Simulations that underestimate peak smog appear repeatedly, linked to emissions and night-time mixing (Agarwal et al., 2024). For Lahore, published data-driven work is mostly univariate statistical or machine-learning forecasting of daily PM2.5 (Iftikhar et al., 2024; Qureshi et al., 2025), deep recurrent models with weather from historical archives (Waseem et al., 2022), and classifiers or regressors evaluated on random splits (Qadir et al., 2025; Zeeshan & Malik, 2025). The most recent Lahore study uses a chronological test year but takes its meteorology from ERA5 reanalysis (Haseeb et al., 2026). The Punjab EPA has announced an AI-based seven-day forecast (EPA Punjab, 2025), but we found no published measure of its accuracy.

**Leakage and operational evaluation.** Leakage, where information unavailable at prediction time enters training or testing, is widespread in machine-learning-based science (Kapoor & Narayanan, 2023), and forecast-evaluation guides warn against preprocessing the whole series and against future information in features (Hewamalage et al., 2023). In air-quality forecasting, reanalysis or observed weather is often used for the target period as a stand-in for a forecast, usually with the limitation stated (Wang et al., 2020; Feng et al., 2023; Yin et al., 2025). Concurrent inputs inflate apparent skill sharply: for Beijing, same-hour estimation reached an RMSE of 14 while a 24-hour forecast had 81 (Wang & Du, 2026). Evaluation protocol also changes conclusions; rolling-origin tests reversed a static-split ranking of XGBoost over persistence (Garcia Crespi et al., 2026) and changed the winning model at about a third of monitoring stations (da Silva & Monahan, 2026). Studies that train on archived operational weather forecasts exist (Fan et al., 2023), and archives of past forecast runs are now publicly available (Open-Meteo, n.d.).

**Baselines, tests and pre-registration.** Rolling-origin evaluation (Tashman, 2000; Hyndman & Athanasopoulos, 3rd ed.) and simple benchmarks such as persistence and seasonal naive forecasts (Hewamalage et al., 2023) are standard in forecasting but often missing from air-quality papers. Where they are used, machine-learning gains over climatology tend to vanish beyond a day or two (Kleinert et al., 2021), and operational US smoke forecasts did not reliably beat the morning monitor reading for go/no-go decisions (Berlinghieri et al., 2026). Differences in accuracy are tested with the Diebold and Mariano (1995) test, and dependence is handled with block resampling (Künsch, 1989). Pre-registration separates prediction from postdiction (Nosek et al., 2018) and has been proposed for predictive modelling (Hofman et al., 2023), but we found no pre-registered air-quality forecast evaluation.

**Uncertainty under shift.** Split conformal prediction gives finite-sample coverage under exchangeability (Lei et al., 2018) and can be combined with quantile regression (Romano et al., 2019). Time series break exchangeability, and coverage then falls; weighted conformal methods bound the loss (Barber et al., 2023), and adaptive conformal inference restores long-run coverage by updating the miscoverage level online (Gibbs & Candès, 2021; Zaffran et al., 2022; Angelopoulos et al., 2023). Air-quality applications report both success (Islam et al., 2026) and under-coverage under covariate shift (Adjei et al., 2026). A Lahore student project found raw quantile-boosting ranges covered 54% before conformal calibration (Kanwal & Khan, 2026).

**Official indices and their audit.** AQI methods are national choices that change over time: the US revised PM2.5 breakpoints in 2024 (US EPA, 2024), China replaced its 2012 AQI regulation in 2026 (Ministry of Ecology and Environment, 2026), and India's index has minimum-data rules and excludes out-of-range readings (Free Press Journal, 2026). Economists have detected misreporting in official pollution data through discontinuity tests (Ghanem & Zhang, 2014), Benford's law (Stoerk, 2015) and automation natural experiments (Greenstone et al., 2022). In Lahore, concerns about the official index have so far been raised by journalists (Minute Mirror, 2025; Dawn, 2025b), not by reproducible analysis.

**Natural-language access.** Natural-language interfaces to visualisation have a long history (Shen et al., 2022). Recent air-quality chatbots let a language model write Python over monitoring data (Patel et al., 2024; Acharya et al., 2025), while others constrain the model to tool calls (Pan & Nipu, 2025) or to an analytic specification (Sah et al., 2024). Generated queries are an attack surface (Pedro et al., 2025), which motivates designs where the model fills a validated form and code writes the answer. Punjab already offers a WhatsApp AQI chatbot for current readings (Dawn, 2025c).

---

## Part 2 (b). Where Airlume is new (stated carefully)

1. **An operational-vintage forecast evaluation for Lahore.** Airlume's weather inputs are archived forecasts issued two days before each target hour, so every input existed at the forecast origin. The Lahore and Pakistan studies we read use no weather (Iftikhar et al., 2024; Qureshi et al., 2025), reanalysis (Haseeb et al., 2026; Kanwal & Khan, 2026), weather records of unstated vintage (Waseem et al., 2022; Sadiq & Uddin, 2025), or random splits (Qadir et al., 2025; Zeeshan & Malik, 2025). **We found no published Lahore or Pakistan AQI/PM2.5 forecast evaluated with archived forecast weather of the correct vintage on a rolling origin.** Searches: "Lahore PM2.5 forecasting machine learning LSTM study"; "Lahore smog PM2.5 prediction deep learning ERA5 meteorology 2023 2024"; "Pakistan air quality index forecasting Lahore XGBoost random forest AQI prediction journal"; "Lahore PM2.5 forecast archived weather forecast previous runs OR forecast meteorology OR GFS forecast machine learning". Limit: one city, one season, 15 to 16 hold-out days.
2. **The first independent score of the Punjab EPA's own published forecast that we could find.** Airlume scored the portal's forecasts, issue by issue, against what the portal later published, alongside persistence and its own model: better at 1 h (-10.0 AQI [-15.7, -5.5]), not measurably different at 3 and 6 h. EPA Punjab's announcements give no accuracy figures (EPA Punjab, 2025; Dawn, 2025a). The nearest analogue is the Delhi audit (Ignatious & Rafiuddin, 2025), which used no persistence baseline in the text we read. Searches: "evaluation of Punjab EPA AQI forecast accuracy Lahore government forecast compared observations"; "Lahore AQI forecast evaluation persistence baseline hold-out". Limit: only issues archived since Airlume started collecting; short leads only (1 to 6 h); Airlume's model uses the portal forecast as an input at 1 to 8 h.
3. **Exact reproduction of a government AQI as an audit method.** Airlume recomputes the portal's published station AQI exactly on 99.74% of 5,436 station-hours and the city index on all 464 hours checked, and dates method changes from the data. Published audits of official pollution data infer misreporting statistically (Ghanem & Zhang, 2014; Stoerk, 2015; Greenstone et al., 2022); Lahore criticism is journalistic (Minute Mirror, 2025; Pakistan Today, 2025; Dawn, 2025b). **We found no published exact recomputation of Punjab's AQI, nor of another national AQI from its own station data.** Searches: "reproducing official air quality index from published station data audit transparency study"; "recalculated AQI from raw CPCB station concentrations discrepancy with officially reported AQI bulletin analysis"; "independent verification official air quality index reported values reproducibility audit government data quality study paper". Limit: reproduction shows internal consistency of published numbers, not that the instruments measure correctly.
4. **A pre-registered, score-once hold-out for an air-quality forecast, with negative results reported.** The protocol, candidates, selection rule and success criteria were written before scoring. Airlume reports where the model did not win (24 h tie with the daily-profile baseline; 3 and 6 h tie with the portal; the 80% range under-covered). Pre-registration has been proposed for predictive modelling (Hofman et al., 2023) and used in energy forecasting (Nicolaysen, 2026). **We found no pre-registered air-quality forecast evaluation.** Search: "preregistered air quality forecast evaluation PM2.5 pre-registration hold-out study". Limit: the pre-registration is a dated file in the project repository, not a public registry entry with a third-party timestamp.
5. **Interval coverage reported out of sample for Lahore smog.** Airlume's 80% range met its target in development but covered 66.6 to 82.2% on the hold-out, which matches the theory of conformal coverage loss under drift (Barber et al., 2023; Gibbs & Candès, 2021). This is a documented case, not a new method. Search: "conformal prediction air quality PM2.5 forecast prediction intervals coverage". Do not claim novelty of method here.
6. **A typed-form conversational interface with code-written answers, set beside an audited data layer.** Unlike chatbots where the language model writes Python (Patel et al., 2024; Acharya et al., 2025), Airlume's model fills a validated form and code queries the data and writes the sentence; the nearest published design uses MCP tool calls (Pan & Nipu, 2025). Punjab's EcoBot already answers current-AQI questions in English and Urdu (Dawn, 2025c), so **do not claim the first air-quality chatbot or the first Urdu one.** Searches: "LLM conversational agent air quality data question answering chatbot environmental monitoring 2024 2025"; "Roman Urdu natural language interface air quality chatbot Pakistan LLM". Limit: a paper needs a user or accuracy evaluation of the question box (for example a fixed question set with the share of answers that match the database), which Airlume has not published.

---

## Part 2 (c). What reviewers will ask

1. **"Fifteen or sixteen test days in one season is too few."** The evidence supports narrow claims only: the 24 h gain over the 3 Dec model and over persistence has 95% intervals that exclude zero, but they are wide ([-13.0, -1.5] and [-18.1, -2.5]). What settles it: keep scoring live forecasts every day through the rest of winter 2026-27 with no changes to the model (a second, larger hold-out), and report again at the end of February, then again across a non-smog season.
2. **"Is the difference statistically significant, and did you correct for many comparisons?"** The whole-day bootstrap handles dependence within days. Add a Diebold-Mariano test with the Harvey-Leybourne-Newbold small-sample correction on daily-mean loss differentials (Diebold & Mariano, 1995), and correct across the five leads and three references (for example Holm). Report both; if a win disappears after correction, say so.
3. **"Your model beats the portal by using the portal's own forecast."** True at 1 to 8 h: `gbm_met_src` takes the portal forecast as an input. Report the 3 Dec model `gbm` too (it beat the portal at 1 h with -9.5 [-16.3, -4.3] without portal inputs at that comparison set) and state the claim as "a statistical correction of the published forecast plus history improves on it at 1 h", not "replaces it". Ablate: score `gbm_met` (no portal, no CAMS) against the portal on the same rows.
4. **"Did weather really help, or did selection on the development period find noise?"** Four candidates were compared on the development period and one was chosen; the hold-out then confirmed a 24 h gain. Still: report the hold-out for all candidates (already in the file: `gbm_met` alone was -4.6 [-11.3, 1.1] at 24 h, not a clear win), so readers see that the published-forecast inputs carried part of the gain. Add a feature-ablation table and permutation importance computed on the hold-out only.
5. **"How large is the look-ahead effect you claim to avoid?"** Airlume has not measured it. Re-run the identical protocol with reanalysis (ERA5) or observed weather for the target hour in place of the two-day-old forecast and report the difference in hold-out MAE. This would turn a methodological rule into a measured result and fill the gap in Theme 2. Also test `_previous_day1` for leads under 24 h, since the two-day-old forecast is more conservative than needed.
6. **"A daily-profile baseline does as well at 24 h, so why use machine learning?"** The evidence supports that at 24 h the model is not measurably better than `diurnal_blend` (51.2 vs 50.2 MAE). This matches Kleinert et al. (2021). Report skill against `diurnal_blend` with an interval at every lead, and consider an ensemble or a lead-dependent switch chosen on development data only, scored on the next hold-out.
7. **"Your 80% range under-covers; why should anyone trust it?"** Split conformal assumes exchangeability; the hold-out (66.6 to 82.2%) shows the drift. Implement adaptive conformal inference (Gibbs & Candès, 2021) or its aggregated form AgACI (Zaffran et al., 2022), or weighted conformal with recency weights (Barber et al., 2023), pre-register it, and score coverage on the next hold-out, including coverage by AQI band (hazardous hours are where PeshGo's range failed). Report the interval score or CRPS as well as coverage and width (Gneiting et al., 2007).
8. **"You forecast the portal's index, which you say is capped at 500 and changes method without notice. Is the target meaningful?"** The target is defined as what the public sees, and the reconstruction (99.74% of station-hours, 464 of 464 city-hours) shows Airlume knows exactly how it is computed. Report how many hold-out hours were at the 500 cap and score separately with capped hours removed; mark method-change dates and test that errors do not jump at them. Repeating the forecast for station PM2.5 (µg/m³) would make results comparable with the literature.
9. **"Does it generalise beyond Lahore?"** Not yet shown. The portal publishes other Punjab cities; apply the frozen protocol unchanged to two or three of them (for example Faisalabad, Multan) and report per-city results without re-tuning.

---

## Part 2 (d). References (APA 7; links were opened in this session)

Acharya, V., Pisharodi, A., Mondal, R., Rafiuddin, M., & Batra, N. (2025). *VayuChat: An LLM-powered conversational interface for air quality data analytics* (arXiv:2511.01046) [Preprint]. https://arxiv.org/abs/2511.01046

Adjei, Y. O., Opoku, D., Abotsi, E., Amanqua, K. O., Kornyo, O., Soglo-Ahianyo, E., Abbey, C. A., & Oppong, R. (2026). *Conformal PM2.5 mapping under spatial covariate shift: Satellite-reanalysis fusion for Africa's green industrial transition* (arXiv:2604.22787) [Preprint]. https://arxiv.org/abs/2604.22787

Agarwal, P., Stevenson, D. S., & Heal, M. R. (2024). Evaluation of WRF-Chem-simulated meteorology and aerosols over northern India during the severe pollution episode of 2016. *Atmospheric Chemistry and Physics, 24*, 2239-2266. https://acp.copernicus.org/articles/24/2239/2024/

Ahmad, S., Zeb, B., Ditta, A., Alam, K., Ahmad, I., & Usman, F. (2025). Seasonal variations of particulate matter in two size fractions (PM2.5 and PM10) and their relationship with meteorological parameters in Lahore, Pakistan. *Environmental Science: Advances, 4*, 1103-1116. https://pubs.rsc.org/en/content/articlepdf/2025/va/d5va00004a

AirNow. (n.d.). *Technical assistance document for the reporting of daily air quality* (page last modified May 2026). https://www.airnow.gov/publications/air-quality-index/technical-assistance-document-for-reporting-the-daily-aqi/

Albelali, S., & Ahmed, M. (2025). *Hidden leaks in time series forecasting: How data leakage affects LSTM evaluation across configurations and validation strategies* (arXiv:2512.06932) [Preprint]. https://arxiv.org/abs/2512.06932

Angelopoulos, A., Candès, E., & Tibshirani, R. J. (2023). Conformal PID control for time series prediction. In *Advances in Neural Information Processing Systems 36* [volume and pages unverified]. https://mlanthology.org/neurips/2023/angelopoulos2023neurips-conformal

Barber, R. F., Candès, E. J., Ramdas, A., & Tibshirani, R. J. (2023). Conformal prediction beyond exchangeability. *Annals of Statistics, 51*(2), 816-845. https://doi.org/10.1214/23-AOS2276

Berlinghieri, R., Burt, D. R., Giani, P., Fiore, A. M., & Broderick, T. (2026). Are hourly PM2.5 forecasts sufficiently accurate to plan your day? Individual decision-making in the face of increasing wildfire smoke. *Bulletin of the American Meteorological Society, 107*(3), E598-E614. https://doi.org/10.1175/BAMS-D-24-0291.1 (preprint: https://arxiv.org/abs/2409.05866)

Bhatti, U. A., Yan, Y., Zhou, M., Ali, S., Hussain, A., Qingsong, H., Yu, Z., & Yuan, L. (2021). Time series analysis and forecasting of air pollution particulate matter (PM2.5): An SARIMA and factor analysis approach. *IEEE Access* [volume and pages unverified]. https://ieeexplore.ieee.org/document/9359734/

Cambridge Judge Business School. (2026). *Delhi air quality forecast, 16-29 November 2026* (Issue 02) [Forecast bulletin]. https://www.jbs.cam.ac.uk/wp-content/uploads/2026/11/faculty-kattuman-air-quality-forecasts-delhi-issue-2-nov-2026.pdf

da Silva, R., & Monahan, K. (2026). *Quantifying protocol-induced uncertainty in comparative predictive-model evaluation: Evidence from large-scale daily PM10 forecasting* (arXiv:2609.26288) [Preprint]. https://arxiv.org/abs/2609.26288

Dawn. (2025a, October 4). EPA body okays new Air Quality Index forecasting model in Punjab. https://www.dawn.com/news/1946393

Dawn. (2025b, October 31). Punjab govt under fire for 'manipulating' air quality data. https://www.dawn.com/news/1952369

Dawn. (2025c, October 11). [Punjab EPCCD launches EcoBot WhatsApp chatbot; headline not recorded, unverified]. https://www.dawn.com/news/1947985

Dawn. (2026, September 8). Punjab Environment Protection launches real-time air quality dashboard. https://dawn.com/news/2028267

Dibia, V. (2023). LIDA: A tool for automatic generation of grammar-agnostic visualizations and infographics using large language models. In *Proceedings of the 61st Annual Meeting of the Association for Computational Linguistics (Volume 3: System Demonstrations)* (pp. 113-126). https://aclanthology.org/2023.acl-demo.11

Diebold, F. X., & Mariano, R. S. (1995). Comparing predictive accuracy. *Journal of Business & Economic Statistics, 13*(3), 253-263. https://econpapers.repec.org/RePEc:bes:jnlbes:v:13:y:1995:i:3:p:253-63

EPA Punjab. (2025, September 26). *AQI forecasting and advisories system by EPA Punjab* (Letter No. 350/PA/DG/EPA/2025). https://epd.punjab.gov.pk/system/files/AQI%20FORECASTING%20AND%20ADVISORIES%20SYSTEM%20BY%20EPA%20PUNJAB_1.pdf

Express Tribune. (2025, October 4). Improvements in air quality forecast urged. https://tribune.com.pk/story/2570472/improvements-in-air-quality-forecast-urged

Fan, K., Dhammapala, R., Harrington, K., Lamb, B., & Lee, Y. (2023). Machine learning-based ozone and PM2.5 forecasting: Application to multiple AQS sites in the Pacific Northwest. *Frontiers in Big Data, 6*, 1124148 [volume inferred from DOI, unverified]. https://doi.org/10.3389/fdata.2023.1124148

Feng, J., Li, Y., Qiu, Y., & Zhu, F. (2023). Capturing synoptic-scale variations in surface aerosol pollution using deep learning with meteorological data. *Atmospheric Chemistry and Physics, 23*, 375-388. https://acp.copernicus.org/articles/23/375/2023/

Free Press Journal. (2026, November 11). CPCB admits PM readings above 999 µg/m³ excluded from AQI calculation; reviews 2015 methodology. https://www.freepressjournal.in/india/cpcb-admits-pm-readings-above-999-gm-excluded-from-aqi-calculation-reviews-2015-methodology

Garcia Crespi, F., Yubero Funes, E., & Alfosea Simon, M. (2026). *Rolling-origin validation reverses model rankings in multi-step PM10 forecasting: XGBoost, SARIMA, and persistence* (arXiv:2603.20315) [Preprint]. https://arxiv.org/abs/2603.20315

Ghanem, D., & Zhang, J. (2014). "Effortless perfection:" Do Chinese cities manipulate air pollution data? *Journal of Environmental Economics and Management, 68*(2), 203-225. https://doi.org/10.1016/j.jeem.2014.05.003

Gibbs, I., & Candès, E. (2021). Adaptive conformal inference under distribution shift. In *Advances in Neural Information Processing Systems 34* (pp. 1660-1672). https://proceedings.neurips.cc/paper/2021/hash/0d441de75945e5acbc865406fc9a2559-Abstract.html

Gneiting, T., Balabdaoui, F., & Raftery, A. E. (2007). Probabilistic forecasts, calibration and sharpness. *Journal of the Royal Statistical Society Series B, 69*(2), 243-268. https://doi.org/10.1111/j.1467-9868.2007.00587.x

Greenstone, M., He, G., Jia, R., & Liu, T. (2022). Can technology solve the principal-agent problem? Evidence from China's war on air pollution. *American Economic Review: Insights, 4*(1), 54-70. https://doi.org/10.1257/aeri.20200373

Haseeb, M., et al. (2026). Ensemble artificial intelligence fusing satellite, reanalysis, and ground observations for improved PM2.5 prediction. *Atmosphere* [volume 17 and article 411 inferred from DOI; full author list unverified]. https://doi.org/10.3390/atmos17040411

Hewamalage, H., Ackermann, K., & Bergmeir, C. (2023). Forecast evaluation for data scientists: Common pitfalls and best practices. *Data Mining and Knowledge Discovery, 37*(2), 788-832. https://doi.org/10.1007/s10618-022-00894-5

Hofman, J. M., Chatzimparmpas, A., Sharma, A., Watts, D. J., & Hullman, J. (2023). *Pre-registration for predictive modeling* (arXiv:2311.18807) [Preprint]. https://arxiv.org/abs/2311.18807

Hyndman, R. J., & Athanasopoulos, G. (n.d.). *Forecasting: Principles and practice* (3rd ed.). OTexts [publication year not stated on the page read; 2021 is the usual citation, unverified]. https://otexts.com/fpp3/

Iftikhar, H., Qureshi, M., Zywiołek, J., López-Gonzales, J. L., & Albalawi, O. (2024). Short-term PM2.5 forecasting using a unique ensemble technique for proactive environmental management initiatives. *Frontiers in Environmental Science, 12*. https://doi.org/10.3389/fenvs.2024.1442644

Ignatious, S. M., & Rafiuddin, M. (2025). *How well can Delhi predict air quality? Insights for India's decision support systems* [Issue brief]. Council on Energy, Environment and Water. https://www.ceew.in/sites/default/files/ceew-how-well-can-delhi-predict-air-quality.pdf

Imtiaz, I., Nakamura, S., Nasim, S., & Rezaee, A. (2023). *Public versus private air quality information in Lahore, Pakistan* (Policy brief PAK-22039). International Growth Centre. https://www.theigc.org/sites/default/files/2024-01/Imtiaz%20et%20al%20Policy%20brief%20October%202023.pdf

Indian Economic Service. (n.d.). *National Air Quality Index* (Arthapedia). https://ies.gov.in/arthapedia/concept/national-air-quality-index

Islam, M. R., Jany, R., Zaman, R. B., Islam, M. F., & Rahman, H. A. (2026). *CAFE-AQI: Coverage-aware day-ahead AQI forecasting with early warning and conformal uncertainty in Bangladesh* (arXiv:2611.23815) [Preprint]. https://arxiv.org/abs/2611.23815

Jena, C., Ghude, S. D., Kumar, R., Debnath, S., Govardhan, G., Soni, V. K., Kulkarni, S. H., Beig, G., Nanjundiah, R. S., & Rajeevan, M. (2021). Performance of high resolution (400 m) PM2.5 forecast over Delhi. *Scientific Reports, 11* [article number unverified]. https://doi.org/10.1038/s41598-021-83467-8

Kanwal, A., & Khan, E. A. (2026). *PeshGo* [Software project page, Devpost; not peer reviewed]. https://devpost.com/software/peshgo

Kapoor, S., & Narayanan, A. (2023). Leakage and the reproducibility crisis in machine-learning-based science. *Patterns, 4*(9), 100804. https://doi.org/10.1016/j.patter.2023.100804

Kleinert, F., Leufen, L. H., & Schultz, M. G. (2021). IntelliO3-ts v1.0: A neural network approach to predict near-surface ozone concentrations in Germany. *Geoscientific Model Development, 14*(1), 1-25. https://doi.org/10.5194/gmd-14-1-2021

Künsch, H. R. (1989). The jackknife and the bootstrap for general stationary observations. *The Annals of Statistics, 17*(3), 1217-1241. https://projecteuclid.org/euclid.aos/1176347265

Lei, J., G'Sell, M., Rinaldo, A., Tibshirani, R. J., & Wasserman, L. (2018). Distribution-free predictive inference for regression. *Journal of the American Statistical Association, 113*(523), 1094-1111. https://doi.org/10.1080/01621459.2017.1307116

Majeed, F., Saleha, S., Abbas, L., Ghalib, S. A., Hamid, M., Saleem, M., Aman, M., & Ahmad, A. (2026). Air quality index prediction using machine learning regression models: A comparative analysis. *PLOS ONE, 21*(7). https://doi.org/10.1371/journal.pone.0349858

Ministry of Ecology and Environment of China. (2026). *Technical specifications on ambient air quality index (AQI)* (HJ 633-2026) [announcement page]. https://www.mee.gov.cn/ywgz/fgbz/bz/bzwb/jcffbz/202602/t20260225_1144441.shtml

Minute Mirror. (2025, November 7). Punjab's air quality dashboard shows inconsistent readings, incomplete data. https://minutemirror.com.pk/punjabs-air-quality-dashboard-shows-inconsistent-readings-incomplete-data-667768/

Murad, A., Kraemer, F. A., Bach, K., & Taylor, G. (2021). Probabilistic deep learning to quantify uncertainty in air quality forecasting. *Sensors, 21*(23), 8009 [venue inferred from DOI 10.3390/s21238009, unverified]. https://arxiv.org/abs/2112.02622

Murphy, A. H. (1988). Skill scores based on the mean square error and their relationships to the correlation coefficient. *Monthly Weather Review* [unverified: not opened in this session].

Naveed, M., Ahmad, R., & Omar, A. (2026). *Spatiotemporal estimation of PM2.5 across Pakistan using machine learning methods* (EGU26-833) [Conference abstract]. https://meetingorganizer.copernicus.org/EGU26/EGU26-833.html

Nicolaysen, E. B. (2026). *Zero-shot time-series foundation models against the Khepri v1.5 baselines for 96-hour carbon-intensity forecasts in nine Nordic bidding zones: A preregistered comparison* (arXiv:2611.02895) [Preprint]. https://arxiv.org/abs/2611.02895

Nosek, B. A., Ebersole, C. R., DeHaven, A. C., & Mellor, D. T. (2018). The preregistration revolution. *Proceedings of the National Academy of Sciences, 115*(11), 2600-2606. https://doi.org/10.1073/pnas.1708274114

Open-Meteo. (n.d.). *Previous runs API* [Documentation]. https://open-meteo.com/en/docs/previous-runs-api

Pakistan Today. (2025, November 14). 'Below 300' but still hazardous? Unpacking Lahore's conflicting smog numbers. https://www.pakistantoday.com.pk/2025/11/14/below-300-but-still-hazardous-unpacking-lahores-conflicting-smog-numbers

Pan, Y.-E., & Nipu, A. S. (2025). *LLM-enhanced air quality monitoring interface via Model Context Protocol* (arXiv:2511.03706; accepted at ISAECT 2025) [Preprint]. https://arxiv.org/abs/2511.03706

Patel, Z. B., Bachwana, Y., Sharma, N., Guttikunda, S., & Batra, N. (2024). *VayuBuddy: An LLM-powered chatbot to democratize air quality insights* (arXiv:2411.12760) [Preprint]. https://arxiv.org/abs/2411.12760

Pedro, R. R., Coimbra, M. E., Castro, D., Carreira, P., & Santos, N. (2025). Prompt-to-SQL injections in LLM-integrated web applications: Risks and defenses. In *Proceedings of the IEEE/ACM 47th International Conference on Software Engineering (ICSE 2025)* [pages unverified]. https://conf.researchr.org/details/icse-2025/icse-2025-research-track/31/Prompt-to-SQL-Injections-in-LLM-Integrated-Web-Applications-Risks-and-Defenses

Qadir, [first names unverified], et al. (2025). Leveraging deep learning and ensemble learning for air quality forecasting in smart urban environment. *PeerJ Computer Science, 11*, e3162. https://doi.org/10.7717/peerj-cs.3162

Qureshi, M., Hashem, A. F., Iftikhar, H., & Rodrigues, P. C. (2025). A hybrid STL-based ensemble model for PM2.5 forecasting in Pakistani cities. *Symmetry, 17*(11), 1827. https://doi.org/10.3390/sym17111827

Romano, Y., Patterson, E., & Candès, E. J. (2019). Conformalized quantile regression. In *Advances in Neural Information Processing Systems 32* (pp. 3543-3553). https://proceedings.neurips.cc/paper_files/paper/2019/file/5103c3584b063c431bd1268e9b5e76fb-Paper.pdf

Ryan, W. F., Piety, C. A., & Luebehusen, E. D. (2000). Air quality forecasts in the mid-Atlantic region: Current practice and benchmark skill. *Weather and Forecasting, 15*(1), 46-60. https://pure.psu.edu/en/publications/air-quality-forecasts-in-the-mid-atlantic-region-current-practice/

Sadiq, N., & Uddin, Z. (2025). Prediction of PM2.5 via precursor method using meteorological parameters. *EQA - International Journal of Environmental Quality, 67*, 45-50. https://eqa.unibo.it/article/download/21009/19324/89117

Sah, S., Mitra, R., Narechania, A., Endert, A., Stasko, J., & Dou, W. (2024). *Generating analytic specifications for data visualization from natural language queries using large language models* (arXiv:2408.13391) [Preprint]. https://arxiv.org/abs/2408.13391

Shahid, M. Z., Shahzad, M. I., Sundas, J., Javed, S., et al. (2025). Characteristics of aerosols and planetary boundary layer dynamics during biomass burning season. *Natural Hazards, 121*, 12531-12549. https://doi.org/10.1007/s11069-025-07295-z

Shen, L., Shen, E., Luo, Y., Yang, X., Hu, X., Zhang, X., Tai, Z., & Wang, J. (2022). Towards natural language interfaces for data visualization: A survey [journal unverified; IEEE TVCG is the usual venue]. arXiv:2109.03506. https://arxiv.org/abs/2109.03506

Stoerk, T. (2015). *Statistical corruption in Beijing's air quality data has likely ended in 2012* (Working Paper No. 194). Grantham Research Institute on Climate Change and the Environment. https://www.lse.ac.uk/granthaminstitute/wp-content/uploads/2015/05/Working-Paper-194-Stoerk.pdf

Tashman, L. J. (2000). Out-of-sample tests of forecasting accuracy: An analysis and review. *International Journal of Forecasting, 16*(4), 437-450. https://ideas.repec.org/a/eee/intfor/v16y2000i4p437-450.html

The News. (2021, December 16). EPA to adopt new formula to bring down AQI. https://www.thenews.com.pk/print/917082-epa-to-adopt-new-formula-to-bring-down-aqi

US EPA. (2024). *Technical assistance document for the reporting of daily air quality: The Air Quality Index (AQI)* (EPA-454/B-24-002) [document number confirmed via an EPA correction request; document itself not opened]. https://www.airnow.gov/publications/air-quality-index/technical-assistance-document-for-reporting-the-daily-aqi/

US EPA. (2024, February). *Final updates to the Air Quality Index for particulate matter* [Fact sheet; title as recorded unverified]. https://www.epa.gov/system/files/documents/2024-02/pm-naaqs-air-quality-index-fact-sheet.pdf

Wang, S., Li, Y., Zhang, J., Meng, Q., Meng, L., & Gao, F. (2020). PM2.5-GNN: A domain knowledge enhanced graph neural network for PM2.5 forecasting. In *Proceedings of the 28th International Conference on Advances in Geographic Information Systems (SIGSPATIAL '20)*. https://doi.org/10.1145/3397536.3422208

Wang, Y., & Du, R. (2026). *Same-hour estimation and multi-horizon forecasting of PM2.5 in Beijing: Model comparison and feature-group contributions* (arXiv:2607.07279) [Preprint]. https://arxiv.org/abs/2607.07279

Waseem, K. H., Mushtaq, H., Abid, F., Abu-Mahfouz, A. M., Shaikh, A., Turan, M., & Rasheed, J. (2022). Forecasting of air quality using an optimized recurrent neural network. *Processes, 10*(10), 2117. https://doi.org/10.3390/pr10102117

Xu, C., & Xie, Y. (2021). Conformal prediction interval for dynamic time-series. In *Proceedings of the 38th International Conference on Machine Learning* (PMLR 139, pp. 11559-11569). https://proceedings.mlr.press/v139/xu21h.html

Yadav, P. P., Jat, R., Ghude, S. D., et al. (2025). Evaluating the performance of regional and global forecasting models for accurate PM2.5 prediction and air quality index assessment in Delhi, India. *Journal of Geophysical Research: Atmospheres, 130*(19), e2025JD043719. https://doi.org/10.1029/2025JD043719

Yin, H., Zhang, Y.-M., Xu, J., Chang, J.-L., Li, Y., & Liu, C.-L. (2025). *Air quality prediction with a meteorology-guided modality-decoupled spatio-temporal network* (arXiv:2504.10014) [Preprint; year from arXiv identifier]. https://arxiv.org/abs/2504.10014

Zaffran, M., Féron, O., Goude, Y., Josse, J., & Dieuleveut, A. (2022). Adaptive conformal predictions for time series. In *Proceedings of the 39th International Conference on Machine Learning* (PMLR 162, pp. 25834-25866). https://proceedings.mlr.press/v162/zaffran22a.html

Zeeshan, S., & Malik, M. A. I. (2025). *Artificial intelligence integrated analysis of weather and emission parameters for characterizing smog dynamics and mitigation policy design* [Preprint 202512.1674; published version in Gases 2026, 6(1), 10 per preprint page, unverified]. https://www.preprints.org/manuscript/202512.1674

Zhou, M., Mauzerall, D. L., Velamuri, V., Kota, S. H., Nambiar, M., & Xie, Y. (2026). Surface PM2.5 air pollution in 2022 India: Emission updates, WRF-Chem model evaluation, and source attribution. *Atmospheric Chemistry and Physics, 26*, 10533-10556. https://acp.copernicus.org/articles/26/10533/2026/

---

## Items to check before submission

- Every item marked [unverified] above: open the publisher page and complete the reference.
- Do not cite Latif et al. (2025), PLOS ONE e0336241: retracted 4 Feb 2026.
- News items are evidence of public concern, not of fact; cite them as such.
- arXiv preprints from 2025 to 2026 may be revised or withdrawn; re-check versions before the paper is submitted.
- The Delhi CEEW brief was read only to about 80% of its length; the statement that it uses no persistence baseline applies to the text read.
