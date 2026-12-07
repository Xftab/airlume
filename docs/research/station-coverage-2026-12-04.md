# Station coverage: the gap against the Punjab portal, and how collection closes it

4 December 2026. Evidence: `tests/fixtures/epa_all_stations_2026-12-03.json` (all 74
stations read from the portal's home page on 3 Dec 2026, 06:50 PKT),
`tests/fixtures/epa_home_stations_2026-12-02.json` (2 Dec), `data/archive/readings/` and
`data/registry/stations_network.csv`. Code: `airlume/collectors/epa_network.py`,
`scripts/collect_network.py`, `scripts/station_presence_report.py`. Tests:
`tests/test_network_collection_2026_12_04.py`.

## 1. The gap, in numbers

| | Punjab portal (aqi.punjab.gov.pk) | Airlume archive |
|---|---|---|
| Stations published / held | **74** | **11** |
| Cities | **38** | **1** (Lahore) |
| Station-hours on record | none public (current hour only) | **5,395** |
| Period on record | — | 14 Oct 2026 – 2 Dec 2026 |

The portal publishes the current hour and nothing else: it serves no history, so an hour
not collected is lost for good. Of its 74 stations, 11 are in Lahore and **63 are not**.
The archive holds those 11 Lahore stations only (`LHR-BR`, `LHR-DHA6`, `LHR-EG`,
`LHR-GB3`, `LHR-GT`, `LHR-KN`, `LHR-MR`, `LHR-PU`, `LHR-SHD`, `LHR-SP`, `LHR-WB`).

**The exact gap: 63 of 74 stations (85%) and 37 of 38 cities have zero archived history.**
Every claim Airlume can make today about Multan, Faisalabad, Rawalpindi, Gujranwala or any
other city is a claim about one live reading, not about a series. That is the single
biggest weakness against the portal, and the only way to close it is elapsed time with
the collector running.

The registry (`data/registry/stations_network.csv`) now holds **67** non-Lahore stations
across **39** cities: the 63 on the 3 Dec page plus four the portal has stopped
publishing, which are kept rather than deleted so their series survives the outage.

## 2. The portal's roster moves, and that is now measured

Between the 2 Dec and 3 Dec reads the page changed without any notice:

| Change | Station | Portal id | City |
|---|---|---|---|
| Added | DD Development Bahawalnagar | 209 | Bahawalnagar |
| Dropped | Attok | 179 | Attock |
| Dropped | Kot Addu | 180 | Kot Addu |
| Dropped | Khushab | 184 | Khushab |
| Dropped | Mianwali | 185 | Mianwali |

Kot Addu and Mianwali were the only station in their city, so the portal's city count fell
from 40 (2 Dec, counting Lahore) to 38. Station 209 was added to the registry with the
coordinates and city the portal published (30.00898, 73.25332, Bahawalnagar).

**Verified against the 3 Dec snapshot, row by row, there is no other drift.** All 62
stations present in both the registry and that page match exactly on name and city, and
every coordinate agrees to within 100 m (the snapshot's coordinates are rounded, so the
residual is rounding, not movement). No renames, no city changes, no moved sites.
`test_every_registry_row_matches_the_published_station_exactly` keeps that true.

### The presence log

"The portal silently drops stations" was an anecdote from two reads. It is now a dated
series. Every collection run writes one row per station per day to

```
data/archive/station_presence/punjab_epa/2026-12.csv
```

the same convention as the rest of the archive: plain CSV, one file per source per month,
line appends, keyed so a re-run rewrites a row instead of adding one, and covered by the
union merge driver in `.gitattributes`. Columns:

| Column | Meaning |
|---|---|
| `date` | the run's UTC date — presence is a fact about the page, not about the reading |
| `source`, `station_id`, `portal_station_id` | key and identity |
| `name`, `city` | **as published that day**, so a rename shows in the series before the registry is updated |
| `published` | 1 if the page carried the station that day, 0 if the registry expected it and the page did not |
| `n_hours`, `hours_utc` | that date's collected hours, e.g. `01,02,03` — stored as a set so two runs in one day union instead of overwriting |
| `latest_ts` | the latest hour the page published for it (an earlier date here means a stale station) |

`scripts/station_presence_report.py` turns the log into what a paper needs — first seen,
last seen, days present, days absent, days logged, hours collected, on the page on the
last logged day:

```
python scripts\station_presence_report.py            summary, one line per station
python scripts\station_presence_report.py --churn    only stations that came or went
python scripts\station_presence_report.py --daily    one line per day: stations and cities published
```

Absent stations are logged with no hours and no `latest_ts`: an absence never inherits the
last value the station had.

## 3. What collection now does

`scripts/collect_network.py` reads the home page's embedded `window.owmMapData` once per
run, writes the 63 non-Lahore stations into the `readings` table of the CSV archive under
source `punjab_epa`, and writes the presence log. Lahore keeps its own writer
(`scripts/collect_hourly.py`), so every station has exactly one.

Hardened for an unattended hourly task:

| Failure | What happens |
|---|---|
| The page shape changes | Every occurrence of the marker is tried, and the object, a bare list and a dict keyed by station id all parse. If nothing parses, the page is saved to `data\raw\network_empty_<time>Z.html`, nothing is written, exit 1. A page that parses but holds under half the expected stations is written and shouted about. |
| The fetch fails | One line naming the error type, exit 1, no traceback into the task log. |
| A station has no coordinates | `lat`/`lon` written blank and the station named in the run report. The registry's coordinates are **not** copied into the reading: that would store a position the portal did not publish. |
| A null pollutant | Stored blank. `pollutant_flags` (one station carried `{"co": "D"}`) is kept as raw text and never changes a value. A station with nothing measured is still written: "present, nothing measured" is information. |
| A station at the 500 ceiling | Stored as **500**, as published, and flagged in the report. `aqi.aqi_estimate`'s above-ceiling extrapolation stays display-only and is never written to the archive. A portal AQI above 500 (the agency has printed 607) is stored as printed, not clipped. |
| A duplicate (station, hour) | Collapsed to the record carrying more published numbers, deterministically and independently of page order; the ids are named. The archive key is `(station_id, ts, source)`. |
| A local-time timestamp | An offset is honoured. A naive string is read as UTC, which is what the portal has always meant — but refused if that puts the reading in the future, because a naive 06:00 PKT read as UTC lands five hours ahead and a reading stored five hours off is worse than one not stored. Refused rows are named with the reason, never shifted by a guess. |
| A stale station | The portal keeps showing a station's last reading for hours. It is written under **its own hour**, never restamped onto the current one, and named in the report. |
| The task fires twice in an hour | A lock file (`data\raw\.collect_network.lock`, atomic, 30-minute staleness) stops two overlapping runs, and an hour stamp skips the second fetch entirely: exit 0, nothing written, no request to the portal. `--force` overrides. A `--dry-run` never claims the hour. |

One caveat on the hour guard: the stamp lives in `data\raw\`, which is git-ignored, so it
is per machine. If this collector is ever added to `.github/workflows/collect.yml` — which
fires twice an hour, at :17 and :47, on a fresh runner each time — the stamp will not
persist and both slots will fetch. That is still harmless, because the archive key
`(station_id, ts, source)` collapses the second catch and the presence log unions its
hours, but it means two requests an hour to the portal instead of one. Keep all-network
collection on the laptop task, which is where the Lahore collector has lived since 28 Oct.

The project rule holds everywhere: **missing stays missing.** No gap is filled with a
stale or an interpolated value, nothing is carried forward from the previous hour, no
registry coordinate becomes a reading, and no estimate is stored where a published number
is expected. Running the collector twice over the same page leaves both files byte for
byte identical.

Offline replay, for checking a change without touching the portal:

```
python scripts\collect_network.py --from-file tests\fixtures\epa_all_stations_2026-12-03.json --dry-run --now 2026-12-03T01:20Z
```

## 4. What Aftab runs on the laptop

Command Prompt, not PowerShell. One round by hand, to see the report before scheduling:

```
K:
cd K:\airlume
K:\airlume\.venv\Scripts\activate.bat
python K:\airlume\scripts\collect_network.py --dry-run
```

If the report looks right, collect for real:

```
python K:\airlume\scripts\collect_network.py
```

That writes `K:\airlume\data\archive\readings\punjab_epa\2026-12.csv` and
`K:\airlume\data\archive\station_presence\punjab_epa\2026-12.csv`. Then save:

```
K:\airlume\save "collect all-network stations and the daily presence log"
```

To collect every hour, add the one line to `K:\airlume\collect_push.bat` next to the
`collect_hourly.py` line (that file belongs to the collection session, so ask before
editing it), so the existing `Airlume hourly collect` scheduled task carries both:

```
python scripts\collect_network.py
```

`schedule.bat` already registers that task and clears the power conditions. Its measured
lesson applies here unchanged: the laptop collected on only 4 to 13 hours a day with 8 to
16-hour gaps every night, so leave it plugged in with

```
powercfg /change standby-timeout-ac 0
```

Every missed hour is a permanently missing hour for all 63 stations at once.

## 5. How long until the archive is useful for all-city analysis

Sizes measured, not guessed: a network row is 118 bytes of CSV, so 63 stations at 24 hours
a day is about **1,512 rows and 175 KiB a day**, or **5.1 MiB a month**; the presence log
adds about 175 KiB a month. The repository's archive is 4.0 MiB today, so a month of
all-network collection roughly doubles it — fine for git, but worth re-checking after a
week, as the repository is public.

At **24 hours a day**:

| Elapsed | Station-hours per station | What it supports |
|---|---|---|
| 1 day | 24 | A day's profile. Nothing comparative. |
| 3 days | ~72 | A first diurnal shape per city; no weekday/weekend split. |
| **7 days** | ~168 | **The usable floor**: city rankings over a week, diurnal cycle, station-vs-station within a city, and coverage/uptime per station. Matches the window the portal itself shows for Lahore. |
| 14 days | ~336 | Weekday against weekend, a persistence forecast baseline per city, and enough to state a confidence interval that is not embarrassing. |
| 30 days | ~720 | A month's series: the forecast work in `docs/research/forecast-model-2026-12-03.md` could be refitted per city rather than for Lahore alone. |

So: **about a week of unbroken hourly collection before all-city analysis is honest, two
weeks before it is comparable with the Lahore work, a month before per-city modelling.**

At the laptop's **measured** 4 to 13 hours a day, multiply by roughly two to three: 7
calendar days gives 30 to 90 hours per station, not 168, and the gaps are all at night,
which biases the diurnal cycle towards daytime. The honest statement for the report, until
the series exists, is the uptime per station straight out of the presence log —
`hours_collected` against `days_logged` × 24 — not a round claim about days elapsed.

Nothing in this document changes the Lahore series, the app, or the forecast work.

## 6. Not tested here

The sandbox this was written in has no route to `aqi.punjab.gov.pk`, so **nothing below is
verified against the live site**:

- `epa.fetch_home_html` itself: the User-Agent, the cache-busting parameter, the HTTP
  status path and the real page's byte shape. Every parser test replays a saved snapshot.
- Whether the live page's `timestamp` field is still ISO UTC with a `Z`. The 3 Dec
  snapshot was condensed by hand and its timestamps were shortened, so the naive-string
  branch of `parse_timestamp` is exercised only by fixtures, not by the portal's own bytes.
- Whether the portal rate-limits or challenges an hourly home-page fetch from one address
  over days, and whether `window.owmMapData` survives the next front-end deploy.
- The first real churn event after 3 Dec: the presence log's first/last-seen arithmetic is
  tested on the two snapshots, but no live day has been logged yet.

First live step, before scheduling: one `--dry-run` round on the laptop, compared against
the 3 Dec numbers in section 1.
