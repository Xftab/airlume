# The portal's numbers outside Lahore, its daily calendar, and its own stated method

11 December 2026. Read from aqi.punjab.gov.pk through the built-in browser of the
Claude desktop app on the laptop (a Pakistan residential connection; the portal refuses
cloud addresses), page "Last updated: 12:00 PM, Dec 11" (07:00 UTC). Fixtures:
`tests/fixtures/epa_all_stations_2026-12-11T07Z.csv`,
`tests/fixtures/epa_cities_2026-12-11T07Z.json`,
`tests/fixtures/epa_calendar_lahore_2026-12-11.csv`. Tests:
`tests/test_portal_reconstruction_2026_12_11.py`. Scripts:
`scripts/portal_reconstruction_2026_12_11.py` (weekly, from the archive) and
`scripts/collect_calendar.py`. Project record: `claude/34`.

**One hour of the network is a first look, not a result.** The station and city findings
in sections 1 and 2 rest on a single published hour. They are reported because they are
the first test of either reconstruction outside the data it was fitted on, and because
the network collector (switched on today) will turn them into a series.

## 1. The station AQI function outside Lahore

The breakpoint table in `airlume/aqi.py` was fitted on the eleven Lahore stations. On
the 67 non-Lahore stations published at 07:00 UTC, in 39 cities:

| | n | exact | within 1 | MAE |
|---|---:|---:|---:|---:|
| Lahore | 11 | 11 | 11 | 0.000 |
| **Outside Lahore** | **67** | **66** | **67** | **0.015** |

The one miss is DC Office DG Khan (portal id 4): published 125, computed 124, PM2.5
54.25 ug/m3. Four stations reported PM10 without PM2.5 or PM2.5 without PM10 and all four
reproduce. The question file 31 closed off on 8 December ("the non-Lahore table gap
cannot be settled from this archive") now has a route: the network collector.

## 2. The city index outside Lahore, and which hour enters the mean

The Lahore result (city AQI = rounded-half-up mean of the published station AQIs; 439 of
439 hours to 11 December) left one thing open: which stations enter the mean when not
every station reports the same hour. The 11 December page settles it, and the first
answer written here was wrong — corrected after review the same day.

| Rule tried | cities reproduced (of 39) |
|---|---:|
| Mean over the stations reporting **that city's own latest published hour** | **39** |
| Mean over the stations reporting the province's newest hour (07:00 UTC) | 37 |
| Mean over every station listed for the city | 34 |

- **Why the strict rule misses two.** Gujrat and Rahim Yar Khan had no station at 07:00
  and only an hour-old one; the portal published that hour-old value for both.
- **Why averaging everything misses five.** Hafizabad, Kasur, Khanewal, Muzaffargarh and
  Narowal each had an hour-old station beside a current one; including the old one is
  wrong by 2 to 26 points.
- So the rule is: **the rounded-half-up mean over the stations reporting that city's own
  latest published hour.** The app already works that way (`Store.station_values_at`
  takes the rows of one hour, never each station's own latest row), so no code changes.

**And there is a freshness limit, bracketed rather than known.** Nankana Sahib's only
station was three hours stale: it appears on the station map and is **absent from the
published city ranking altogether**, while the two cities one hour behind are in it. One
observation on each side, so all that can be said is that the cut-off lies above one hour
and at or below three.

## 3. The daily calendar is the same rule, one level up

The portal serves a daily calendar per district from
`/api/aqi-calendar-data?year=&month=&district=` (12 months per request, from 1 Oct 2025,
41 districts from `/api/districts`). Each day carries the published AQI, the station
count and the portal's own station list. **The endpoint answers only from inside the
portal's own pages:** requested directly it returns 403 "Request not allowed" (section
9). The Lahore series below was read through the page in the ordinary way; nothing is
being collected from it.

Against the archive's hourly Lahore city series, on days with all 24 hours present:

| Candidate rule | days exact (of 63) | MAE |
|---|---:|---:|
| **Rounded-half-up mean of the 24 hourly city AQIs, Pakistan calendar day** | **62** | 0.05 |
| Floor of that mean | 29 | 0.57 |
| Ceiling of that mean | 34 | 0.51 |
| Median of the hours | 1 | 17.2 |
| Maximum of the hours | 0 | 88.7 |
| Rounded mean, UTC day | 2 | 10.8 |

9 October to 10 December 2026. The miss is 17 November (published 239, mean 242.25), the
one day in the span on which the calendar itself reports 10 stations rather than 11.
**Three published quantities now reproduce from one order of operations: average the
published indices, then round half up — stations to city each hour, hours to day each
Pakistan calendar day.**

### 3.1 What that order of operations does to the daily figure

The conventional daily index is computed from the 24-hour mean concentration. On the 41
days where the archive also holds all 24 city-level PM2.5 and PM10 values, the published
daily figure sits a median of **21 points above** an index of the daily mean
concentration (bootstrap 95% CI 15 to 27; range −78 to +43), and in a different band on
**8 of 41** days. The two large negatives are 500-cap artefacts.

**This is a mechanical consequence of the order of operations, not evidence that the
portal overstates anything** (the first draft of this note implied otherwise and was
corrected on review). Averaging hourly indices and averaging concentrations are different
functions, and the first exceeds the second whenever the index is convex over the day's
range or the dominant pollutant changes within the day. What it does establish is that
**the choice of order is worth about 21 points and one band in eight**, which is the
reason it belongs in the paper: an undocumented choice with a measurable effect on public
advice. The assumption that the portal's city-level concentrations are station means was
checked on review and holds on 240 of 240 hours.

### 3.2 The Lahore network changed size in May 2026

The calendar's station count is 29 from 1 December 2025 to 10 May 2026 and 11 from 11 May
2026 (once 10, on 17 November). The station names change with it: the earlier list mixes
EPD stations, mobile units and other sites. Any comparison of Lahore before and after May
2026 compares different networks, and the paper must say so.

## 4. The portal's own stated method contradicts what it does

The portal's support page, read live at 07:23 UTC on 11 December 2026
(aqi.punjab.gov.pk/support, "How is AQI calculated?"), says the AQI is calculated from
PM2.5, PM10, O3, NO2, SO2 and CO, that each becomes a sub-index, and that **the highest
sub-index becomes the overall AQI**. The literature search the same day found the same
description in EPA Punjab Order No. 355 of 1 October 2025 ("AQI Calculation &
Dissemination mechanism"). Since about 12 November 2026 the portal has not done this
whenever PM is reported: on 28 of 28 decisive station-hours its own dominant-pollutant
field names PM, and the out-of-sample hour of 8 December published 147 (PM10) where the
stated method gives 154 (NO2). **For Paper 1 this is stronger than "no method is
published": the portal publishes a method and, since 12 November, departs from it.**

## 5. The top PM10 band is validated to the cap — a five-week-old caveat corrected

The report (3.3, the W1 row) and the plan (2 December update) say the PM10 401–500 band
"is itself unvalidated". The archive says otherwise. On Lahore station-hours from 17
October to 11 December where PM10 sets the index:

| Published AQI | n | exact | PM10 range, ug/m3 |
|---|---:|---:|---|
| 301–400 | 414 | 414 | 450.2–549.9 |
| **401–499** | **242** | **242** | **550.2–648.6** |

(PM2.5-dominant: 415 of 418 at 301–400, 106 of 106 at 401–499.) `aqi.py`'s own header
already recorded PM10 as confirmed to 650 on 6 November (22 of 22). **What remains an
assumption is only the slope above the cap**: the estimate continues a band that is
validated up to 500, and no published number can test it beyond. The EPD daily bulletins
cannot help — their highest PM10 is 400 ug/m3 (AQI 250) — except possibly the 2025
style-A bulletins, which print AQIs above 500 (Egerton Road 559 on 1 December 2025) but
were parsed without concentrations, and whose run stops at 2 December 2025 although
bulletins exist to at least 23 December 2025.

## 6. The EPD bulletins agree a year earlier

On the 10 bulletin days (22 November to 2 December 2025, style A) where the EPD printed
every Lahore station's AQI and the Lahore average, the rounded mean reproduces the
printed average **10 of 10**. The two misses in the set are style-D days where the parser
recovered 8 and 11 of the stations. Most printed averages (163 style-E) come without
station rows and cannot be tested.

## 6.1 How exact is "exact"? The reconstruction is specified down to the rounding

Raised on review. `aqi.py` rounds each concentration to one decimal with Python's
`round()`, which rounds a binary float and therefore breaks ties by what the float
actually is, not by the decimal the portal prints. **1,202 of the 5,148 scored
station-hours (23%) carry a concentration where that differs from exact decimal
half-up**, and the choice is worth about a fifth of a point of W1: the shipped code
scores **99.75% exact**, and the same code with exact decimal half-up rounding scores
about **99.5%**.

Two things follow. The reported figure is reproducible only with the rounding stated, so
the paper must state it. And the shipped behaviour fits the portal **better**, which is
weak but real evidence that the portal's own implementation rounds binary floats the same
way — the kind of detail that distinguishes a reconstruction of a specific system from a
fit to a table. Neither is a reason to change the code: it is scored against the portal,
and it is closer.

## 7. What was built because of this

- `scripts/collect_network.py` is now run every hour by `collect_push.bat` (built 4 Dec,
  never scheduled), with `archive.lahore_only` applied at every reader that means Lahore
  and a guard test (`tests/test_lahore_only_2026_12_11.py`). Without the filter, one hour
  of network rows turned the Lahore city test from 439 of 439 into 255 of 256.
- `scripts/collect_calendar.py` and `airlume/collectors/epa_calendar.py`: the calendar
  for all 41 districts, once a day, back to October 2025 on the first run; a revised past
  day is printed, never silently overwritten. **Scheduled that morning and removed the
  same afternoon: see section 9.**
- `scripts/portal_reconstruction_2026_12_11.py`: sections 1–3 from the archive, weekly.

## 8. What an independent check changed (same day)

Every figure above was re-derived from the raw files by a reviewer working from its own
code, and the diff was read. The headline numbers reproduced. Four things changed:

1. **The city rule was stated wrongly** and is corrected in section 2: it is each city's
   own latest published hour, not a single province-wide hour (37 of 39, not 39).
2. **The daily-versus-concentration gap was framed as if it showed the portal
   overstating**; it is mechanical, and section 3.1 now says so and reports the interval.
3. **The rounding dependence** of W1 was undocumented: section 6.1.
4. **Four real defects** in the day's code, all fixed and covered by tests: the Lahore
   guard test could be bypassed (it allowed whole files and grepped for a string
   anywhere, so the app's wind input could lose its filter and pass — there is now one
   named loader, `archive.load_lahore_readings`, and the allowlist is keyed on the
   reading line); `scripts/recover_archive_rows.py`, the project's data-loss check, would
   have raised `KeyError` the first time the newly scheduled network collector committed
   a `station_presence` file; a half-failed first calendar run would have left October
   and November 2025 missing for good, and a mostly-failed run would still have marked
   the day collected; and a hanging calendar endpoint could have delayed the hourly
   commit and push by about twenty minutes, so the run now has a time budget.

The accuracy page also had a verdict bug: a forecast significantly **worse** than the
portal's would have been labelled "not distinguishable". It now says "worse".

## 9. The calendar endpoint refuses direct requests (afternoon, 11 Dec)

The 13:34 hourly run was the first with the network and calendar steps in it. The network
step worked in production: 67 non-Lahore station rows (65 at 08:00 UTC, 2 still at 07:00)
and 67 presence rows were committed and pushed. The calendar step wrote nothing and left
no stamp, and because `collect_push.bat` kept no log, nothing said why.

Opened directly in the laptop's browser — a top-level request, not from inside a portal
page — `/api/districts` returns **HTTP 403 `{"message":"Request not allowed"}`**. The same
request made from inside the portal's page succeeds, with or without cookies, which is all
the morning test had checked. The portal loads a guard script (`web-guard.js`, with
`/api/guard/challenge` and `/api/guard/verify`), and the API is behind it.

**Decision: the calendar is not collected.** Getting past the guard with browser-like
headers would be circumventing an access control the agency chose to put there. That is
not acceptable in itself, and it would be indefensible in a paper whose subject is the
agency's own transparency. The step is removed from `collect_push.bat`; the module and its
tests stay for the day access is granted; the Lahore series read through the page is a
fixture and the 62-of-63 result stands on it. **The request for the calendar data belongs
with the redistribution question already drafted for EPA Punjab.**

Two things changed in the hourly job as a result:

- **It now keeps a log**, `K:\airlume_work\logs\collect_push.log`, outside the repository,
  appended each run and rolled over at about 5 MB. A step that fails every hour is now
  visible on the first read of one file.
- **It sets `PYTHONUTF8=1`.** With output redirected to a file, Windows Python writes in the
  locale code page, and one non-ASCII character in a collector's message would crash that
  collector. Logging without this would have made the job less reliable, not more.

**The new batch file passed its real test**: the 18:34 run committed and pushed, and the
log shows every step. Its first block also showed a new station on the portal, Chiniot
(portal id 182), now in the network registry (68 stations, 40 cities).

**Also observed:** no hourly run committed between 13:34 and 17:27, while the
laptop was asleep. Capture remains the largest data problem, and
`powercfg /change standby-timeout-ac 0` remains the fix.

## 10. The US EPA computes above 500, and reports the highest monitor (checked 11 Dec)

The literature review had flagged this for checking before citation. The EPA's May 2026
*Technical Assistance Document for the Reporting of Daily Air Quality*
(EPA-403/B-26-003; https://document.airnow.gov/technical-assistance-document-for-the-reporting-of-daily-air-quailty.pdf)
says:

- AQI values **above 500 are calculated** with the same equation and the concentration that
  defines AQI 500 (footnote 4 to Table 6, p. 15), on the same linear slope as the 301–500
  range (FAQ, p. 24). AQI-500 concentrations given: PM2.5 325.4 µg/m³ (24 h), PM10 604
  µg/m³ (24 h), O3 0.604 ppm (1 h), CO 50.4 ppm, SO2 1004 ppb (1 h), NO2 2049 ppb (1 h).
- A reporting area with several monitors reports the **highest concentration among all
  monitors** (p. 14). Averaging is not mentioned for this purpose.

Two consequences. **For Paper 1:** the November defence of Punjab's cap ("other countries,
the United States included, also stop at 500") is contradicted by the EPA's current
guidance, and Punjab's city figure (a mean of stations) is the opposite of the EPA's
highest-monitor rule — a mean understates the worst-exposed area by construction. **For
the app and the report:** Airlume's above-cap estimate, which continues the top published
band's slope, is the method the US EPA prescribes, which is a stronger footing than
"extrapolation".

Caveats: read from the PDF's extracted text (a stored copy dated 10 Dec), not from page
images; the cover number (EPA-403/B-26-003, May 2026) differs from the number in the
closing block (EPA-454/B-24-002, May 2024). **Check pages 14, 15 and 24 by eye before
citing.**
