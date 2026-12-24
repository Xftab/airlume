> Exported 24 Dec 2026 from the claude.ai doc "Paper 1 draft" (https://claude.ai/artifact/MYX7WYpHhnvC4h4sVpc2LB). The doc is the working copy; this file is the record.

# Paper 1 draft: Reconstructing and auditing Punjab’s official air quality index

Dec 24, 2026 · @Xftab

**Working title:** Auditing an official air quality index from its own output: undocumented method changes, a capped city average and post-publication revisions in Punjab, Pakistan

**Authors:** Muhammad Aftab Ahmad, Kiran Saif, Tehreem Fatima, Rimsha Anam. Department of \[department\], University of Management and Technology, Lahore, Pakistan. Corresponding author: \[name, email\]. Author order and roles to be agreed by all four.

**Status:** full draft for supervisor review, 24 Dec 2026. Not for submission until the checklist at the end is done.

## Abstract

Official air quality indices (AQIs) decide what the public is told about the air they breathe, yet the method behind a published number is often unstated and changes to it are rarely announced. We show that such an index can be audited from its own output. From 17 October to 24 December 2026 we read the Punjab (Pakistan) government’s AQI portal every hour and kept each read in version control. A piecewise-linear function recovered from the portal reproduces its published station AQI exactly in 99.77% of 6,111 Lahore station-hours below the 500 cap, and in 99.70% of 5,734 station-hours at 69 stations in 40 other cities where it was never fitted. The published city AQI is the rounded mean of the published station AQIs: exact in 514 of 514 Lahore hours where our station set is complete, against 4.1% for an index of the mean concentration. The reconstruction dates three unannounced changes to the arithmetic. The agency’s only published breakpoint table (2022) is out of date at two PM2.5 edges, one of which moved around 3 November 2026, when the index’s top band also opened. From about 12 November, gases stopped setting the index whenever particulates were reported, contrary to the portal’s own description of its method: its dominant-pollutant field named a gas in 132 of 132 decisive Lahore hours before and in 0 of 33 after, and all 51 decisive hours recorded after we wrote the rule down follow it. It also exposes two effects the public cannot see. Since 3 November, 42.3% of complete hours average in a station capped at 500, which lowers the city figure by an estimated median of 17 points (up to 113). And 8.8% of Lahore city-hours were revised after publication, without a flag. The method needs only public output and a continuous archive, so it can be applied to any opaque index.

**Keywords:** air quality index; data transparency; reproducibility; algorithm audit; environmental information; Pakistan

## 1. Introduction

An AQI turns pollutant concentrations into one number and a band name, and the band decides the advice: whether schools stay open, whether people with asthma stay indoors. In Punjab, Pakistan, the number also triggers administrative action. EPA Punjab’s 2026 crisis plan starts departmental measures when the index reaches set thresholds (Order 475/PA/DG/EPA/2026). So the function that maps concentrations to the index is a policy instrument, not a technical detail.

Punjab’s portal (aqi.punjab.gov.pk) publishes an hourly AQI for every monitoring station and every monitored city, with the concentrations behind it. Its support page says the index is the highest of six pollutant sub-indices. The order that governs the index (Order 355/PA to DG/EPA/2025, effective 3 October 2025) names the six pollutants and an 8-hour averaging basis, but gives no breakpoints, no formula and no rule for combining stations into a city figure. A breakpoint table was published once, as an image in an annex of the 2022 State of Environment Report. The index has also been at the centre of public dispute. In November 2026 the provincial government defended the portal’s 500 cap by saying that the United States also stops at 500; the US EPA’s own guidance computes values above 500.

When a method is not documented, a user cannot tell whether a change in the number reflects the air or the formula. We ask whether the method can be recovered from the published output alone, and what a continuous record of that output reveals.

**Contributions.**

1. **An exact reconstruction of an operating official index from its own output.** The recovered station function reproduces the portal exactly in 99.77% of 6,111 Lahore station-hours, and in 99.70% of 5,734 station-hours in 40 other cities to which it was never fitted.
2. **The city aggregation rule, identified as a point hypothesis with no fitted parameter.** It is the rounded-half-up mean of the published station AQIs: 514 of 514 Lahore hours exact, and 98.45% of 1,486 multi-station hours in 35 other cities. Its accuracy falls in order as our station set becomes less complete, which rules out a filtering artefact.
3. **Three dated, unannounced changes to the arithmetic**, each confirmed on the agency’s own output and, for the gas rule, on its own dominant-pollutant label and on 51 decisive hours recorded after the rule was written down. A PM2.5 breakpoint moved between the agency’s 2024 reports and the start of our archive; a second moved, and the top band opened, around 3 November 2026; and from about 12 November gases are ignored whenever particulates are reported. A fourth change, to the band names, is documented from the agency’s own reports.
4. **Two consequences that the public cannot see.** The cap propagates into the city headline (since 3 November, 42.3% of complete hours average in a capped station), and 8.8% of Lahore city-hours are revised after publication, with no flag.
5. **A general audit method**: an hourly archive with every read kept in version control, a reconstruction scored on hours that could tell rival rules apart, a cross-check against the source’s own metadata, and a hold-out of hours archived after the rule was written down.

The portal is reproducible, which is to its credit: a deterministic function, applied consistently, recovered to the last point. The findings are about documentation, versioning and display, not about the measurements.

## 2. Background and related work

**How an AQI is built.** Most national indices follow the US EPA design: each pollutant’s concentration is mapped to a sub-index by linear interpolation within bands, and the highest sub-index is the AQI ([Plaia and Ruggieri 2011](https://doi.org/10.1007/s11157-010-9227-2) (not read in full)). The US EPA documents its tables, averaging periods, rounding and reporting rules in a technical assistance document. Its May 2026 edition computes values above 500 on the top band’s slope and reports an area’s highest monitor rather than an average ([US EPA 2026](https://document.airnow.gov/technical-assistance-document-for-the-reporting-of-daily-air-quailty.pdf)). When the US changed its PM2.5 breakpoints in 2024 it published the old and new tables, the reason and an effective date ([US EPA 2024](https://www.epa.gov/system/files/documents/2024-02/pm-naaqs-air-quality-index-fact-sheet.pdf)). WHO Europe’s 2026 roadmap on AQIs asks agencies to publish concentrations beside the index and to move toward health-based multipollutant indices ([WHO Regional Office for Europe 2026](https://www.who.int/publications/i/item/9789289062701)).

**Auditing official air data.** A line of work tests whether reported air quality has been manipulated, from the distribution of published values. Beijing’s daily index showed an excess of days just below the “blue sky” threshold ([Andrews 2008](https://doi.org/10.1088/1748-9326/3/3/034009) (not read in full)), and similar discontinuities were found across Chinese cities ([Chen et al. 2012](https://doi.org/10.1515/1935-1682.3227) (not read in full); [Ghanem and Zhang 2014](https://doi.org/10.1016/j.jeem.2014.05.003) (not read in full)). Automating monitoring raised reported pollution in China ([Greenstone et al. 2022](https://doi.org/10.1257/aeri.20200373) (not read in full)), and in the US, pollution fell on the days monitors were known to sample ([Zou 2021](https://doi.org/10.1257/aer.20181346) (not read in full)). This work asks whether the measured values are honest. We ask a different question: given honest measurements, what function turns them into the published number, and when did it change? The two are complementary. Our method needs no statistical model of manipulation, because the function is recovered exactly.

**Pakistan.** A breakpoint table built from Pakistan’s national standards was published for Lahore about a decade ago ([Munawar et al. 2017](https://doi.org/10.6000/1927-5129.2017.13.21) (not read in full)). EPA Punjab printed its own table once, as Annexure IV of the Punjab State of Environment Report 2022 (p. 133), an image that text search does not find. A 2021 press report described a new formula expected to lower published values by about a quarter, without breakpoints (The News, 16 Dec 2021). A four-week watch of the 2025 dashboard found inconsistent readings and the 500 cap (Minute Mirror, 7 Nov 2025). That watch was observational. It did not recover the function, give an exactness rate or date any change.

**City aggregation.** India’s national bulletin averages a city’s stations and notes that averaging is not a sound approach (CPCB bulletin, 18 Nov 2025). A 2026 study of Indian observations reports bias in city-level reporting ([Sharma et al. 2026](https://doi.org/10.1038/s41598-026-40057-w) (not read in full)). The closest technique to ours inverts India’s published sub-index to recover PM2.5 (Ramadas 2026, working paper on GitHub). That formula is known; ours was not.

We searched for prior recovery of an undisclosed official AQI function or detection of unannounced method changes (web search and Crossref, 27 Nov, 11 Dec and 24 Dec 2026; exact queries in the supplement) and found none. We did not search Scopus or Web of Science, so we state this as what we searched, not as an absolute.

## 3. Data: an hourly archive with every read kept

A collector reads the portal’s public station map and city table about once an hour and commits what it reads to a public git repository. Each commit is therefore one dated read of the portal. The archive file keeps the last value read for each station-hour or city-hour, but the git history keeps every value ever read, which is what lets us measure revisions (Section 4.5).

| Series | Span | Size | Used for |
| --- | --- | --- | --- |
| Lahore stations: AQI, six concentrations, the portal’s dominant-pollutant label | 17 Oct to 24 Dec 2026 | 6,727 station-hours, 11 stations | Station function, the three changes |
| Lahore city AQI, with the portal’s station count when it states one | 17 Oct to 24 Dec 2026 | 1,644 city-hours | City rule, cap effect, revisions |
| Stations and cities outside Lahore | 11 to 24 Dec 2026 | 5,853 station-hours, 5,734 below the cap (69 stations); 2,909 city-hours (35 cities) | Out-of-sample tests |
| EPA Punjab daily station reports (PDF), concentration and AQI printed together | Dec 2020 to Dec 2025 | 3,089 readings | The published table and its history |

**Coverage.** The collector runs on a laptop and misses hours when it sleeps. Of 1,644 calendar hours from 17 October, 646 (39.3%) hold at least one Lahore station reading. Capture is lowest at night: 13% to 16% of hours between 02:00 and 05:00 local time, against 62% to 72% between 19:00 and 21:00. The Lahore city series holds all 1,644 hours. Every rate below is over hours the archive holds, and no result depends on night-time hours being present. The series starts on 17 October because the first three days predate the recovered table.

**The portal’s own metadata.** Each station row carries the portal’s statement of which pollutant set the index. This field is independent of our arithmetic, so it gives a second test of any rule we infer. The city table sometimes states how many stations were averaged and sometimes leaves the field blank (211 of 646 matched hours).

## 4. Methods

**4.1 The station function.** For pollutant p with concentration C in the band \[C\_lo, C\_hi\] that maps to \[I\_lo, I\_hi\], the sub-index is the usual linear interpolation, rounded half up:

```latex
I_p = \operatorname{round}\!\left(\frac{I_{hi}-I_{lo}}{C_{hi}-C_{lo}}\,(C - C_{lo}) + I_{lo}\right), \qquad \mathrm{AQI} = \max_{p} I_p
```

Concentrations are taken as the portal shows them (µg/m³, CO in mg/m³), rounded to one decimal. The bands were first fitted from 304 archived rows on 16 October by regressing concentration on published AQI within each band. The SO2 and CO bands were later set to Annexure IV after it was found. For O3 and NO2 the archive gives bands up to AQI 200 only; above that the sub-index is refused rather than taken from Annexure IV, because too few archived hours lie there to confirm that the portal uses the printed bands, so a guess can never set a value. Several choices were made on this archive: the O3 and NO2 bands to AQI 200, the PM2.5 401 to 500 band, the two dated rules and the rounding. The Lahore rate is therefore partly in-sample; the hold-out and the 40 other cities are the out-of-sample tests.

We score two versions against the published station AQI. The **table-only** version takes the maximum over all six pollutants, as Annexure IV and the portal’s support page prescribe. The **dated** version adds the two rules found in the data (Section 5.2): the PM2.5 table in force at that hour, and from 12 Nov 2026 the maximum over PM2.5 and PM10 alone whenever either is reported. Hours the portal published at exactly 500 are excluded, because a capped value cannot be scored.

**4.2 Decisive hours and the portal’s label.** A rule about gases can only be tested on hours where it matters. We call a station-hour **decisive** when its highest gas sub-index exceeds its highest particulate sub-index on the published table. On those hours we compare the published value with both, and we tabulate the portal’s own dominant-pollutant label. The hold-out is every hour archived after 7 Dec 2026 18:00 PKT, the last hour available when the gas rule was written down (it was committed to the repository on 7 Dec 2026 at 20:14 PKT, commit 3bfb5596). The split dates themselves were found from the data, so the before and after counts describe the change; the hold-out and the decisive hours outside Lahore test it.

**4.3 Band edges.** For PM2.5-set hours (by the portal’s label) below 500, we regress concentration on published AQI within each band, separately before and after 3 Nov 2026 06:00 UTC, and read off the concentration at each band’s top edge.

**4.4 The city rule.** We compare six candidate rules: the mean of the published station AQIs rounded half up, the same mean rounded half to even, the AQI of the mean concentration, and the median, maximum and minimum station AQI. They are scored on **complete** hours: those where the portal states its station count and we hold that many stations, and those where it states none and we hold all 11. As a control we score the leading rule on incomplete hours too.

**4.5 Revisions.** From the git history we recover, for each key, every value read and the commit that read it. For each Lahore city-hour we record the first published value and the final one. For each hour we also compute the rounded mean of the first-read station values and compare it with the first, the final, and the **same-read** city value: the one in the commit that brought the last station row.

**4.6 The cap in the city figure.** Where a station published 500, we estimate its uncapped sub-index by continuing the top band’s slope. This is the US EPA’s method. The PM10 top band is validated to the cap (242 of 242 PM10-set hours at AQI 401 to 499 reproduce exactly), but its continuation above 500 cannot be tested. We refuse an estimate beyond twice the top band’s upper edge (PM2.5 900, PM10 1,300 µg/m³). The understatement of an hour is the rounded mean with estimates minus the published city value. We report it from 3 Nov 2026 only: before then the portal published 500 for any table value above 400, so a station at 500 may have been below 500 and no estimate is possible.

**4.7 Comparison with the US 2024 table.** For PM2.5-set hours we apply the US EPA’s 2024 PM2.5 breakpoints to the same hourly concentration. The US index uses a 24-hour (NowCast) average, so this compares tables, not reported values.

**4.8 Statistics.** Intervals for a share are Wilson 95% intervals, except the station reconstruction, where a day-block bootstrap (2,000 resamples, seed 7) respects the dependence between hours of one day. No hypothesis was chosen after looking at the hold-out.

## 5. Results

### 5.1 The station function reproduces the portal

The dated function reproduces the published station AQI exactly in 99.77% of 6,111 Lahore station-hours over 65 days. One hour is off by more than a point: an NO2 reading above the last fitted band, which the function refuses as designed.

| Target (below the cap) | Station-hours | Exact | 95% CI | Within 1 point | Mean abs. error |
| --- | --- | --- | --- | --- | --- |
| Dated function, Lahore, 17 Oct to 24 Dec 2026 | 6,111 | 99.77% | 99.62 to 99.89 (day-block bootstrap) | 99.98% | 0.007 |
| Table-only (maximum of all six pollutants), same hours | 6,111 | 99.23% | 98.89 to 99.53 (bootstrap) | 99.46% | 0.132 |
| Dated function, Lahore hold-out (after 7 Dec 18:00 PKT) | 1,230 | 99.76% | 99.29 to 99.92 (Wilson) | 100% | 0.002 |
| Dated function, 40 other cities (11 to 24 Dec), never fitted there | 5,734 | 99.70% | 99.53 to 99.81 (Wilson) | 100% | 0.003 |

Another 616 Lahore station-hours (9.2%) were published at exactly 500 and are excluded. The exactness depends on one implementation detail: concentrations are rounded to one decimal in binary floating point. With exact decimal rounding the same code scores 99.56% (independent re-implementation, 24 Dec), so the portal probably rounds the same way.

The portal’s live product is an hourly index. On 2,206 station-hours from 14 to 24 October (measured 24 Oct), hourly concentrations reproduce the published AQI with mean absolute error 1.7 points, against 45.1 for 8-hour and 54.7 for 24-hour means. Order 355 specifies 8-hour averages.

### 5.2 Four changes, none announced

**(a) The AQI 200 edge for PM2.5 moved from 140 to 150 µg/m³ between the agency’s 2024 reports and the start of our archive.** Annexure IV (2022) puts it at 140, and EPA Punjab’s daily reports fit 140.0 to 140.4 in each of 2022, 2023 and 2024 (independent check, 24 Dec; the reports hold no PM2.5 rows from 2025). The portal’s published values put it at 149.98 before 3 November and 149.87 after (R² at least 0.9995 in that band; Figure 1a).

**(b) Around 3 November 2026 the AQI 150 edge moved from 70 to 75 µg/m³, and the top band opened.** Of the PM2.5-set hours where the two tables give different values, 1,019 of 1,020 before the change match the old table, and 973 of 975 after it match the new one. The fitted edge is 70.00 before and 74.96 after. A given PM2.5 concentration in this range now reads up to 7 points lower than before. The last hour that matches only the old table is 1 Nov 08:00 UTC and the first that matches only the new one is 3 Nov 07:00 UTC. Separately, all 125 station-hours whose table value was 401 to 499 were published as 500 until 3 Nov 05:00 UTC, and 424 of 424 were published at their table value from 3 Nov 14:00 UTC (Figure 1b). Both observations fit a single change between 05:00 and 07:00 UTC on 3 November, but they do not prove it was one change.

![Figure 1](figures/fig1_table_and_cap.png)

*Figure 1.* (a) Published station AQI against hourly PM2.5 for Lahore station-hours whose portal label is PM2.5 (30 to 160 µg/m³), before 3 Nov 2026 (n = 1,244) and from it (n = 1,123); dashed line: Annexure IV (2022). (b) Station-hours whose particulate sub-index on the current table is 401 to 499: published value against table value. Before 3 Nov all 125 were published as 500; after it, all 424 at their table value.

**(c) From about 12 November, gases no longer set the index when particulates are reported.** Over the 165 decisive station-hours, the published value and the portal’s own label switch together (Figure 2):

| Decisive hours | n | Portal labels a gas | Published = gas sub-index | Published = particulate sub-index |
| --- | --- | --- | --- | --- |
| Before 12 Nov 2026 | 132 | 132 | 132 | 0 |
| From 12 Nov 2026 | 33 | 0 | 0 | 33 |

Before the change the portal named the same gas as our table in 132 of 132 hours (86 O3, 28 NO2, 18 CO). After it, the published value sits a median 18 points below the agency’s own table, up to 69 points. Affected hours fall between 14:00 and 22:00 local time, mostly CO in the evening (19 of 33). The change lies between 11 Nov 18:00 and 13 Nov 19:00 PKT. We saw no hour after the change without particulate data, so what the portal does then is untested. Six decisive hours fall in the hold-out, recorded after the rule was written down, and the dated rule is exact on all six; the table-only rule misses all six, by 1 to 64 points. Outside Lahore, all 45 decisive station-hours (16 stations, 11 to 24 Dec, mostly ozone) were published at the particulate sub-index, and the portal never labelled a gas; there the published value sat a median 13 points below the agency’s table, up to 162. The portal’s support page still says that the AQI is the highest of six sub-indices.

![Figure 2](figures/fig2_gas_rule.png)

*Figure 2.* Decisive Lahore station-hours, where a gas sub-index exceeds the particulate one on the published table: published AQI minus the gas sub-index (0 = the gas set the index). Filled circles: the portal’s own label names a gas (132). Open triangles: it names PM2.5 or PM10 (33). Dotted line: 12 Nov 2026.

**(d) The band names changed while the boundaries stayed.** EPA Punjab’s report of 24 Dec 2021 labels the same seven numeric bands “Very Good” to “severe”. By the 2022 annual report each label had moved one band stricter: an AQI of 120 was “satisfactory” in 2021 and is “Moderate” now.

### 5.3 The city figure is the rounded mean of station values

On the 514 complete Lahore hours, the rounded-half-up mean of the published station AQIs reproduces the published city AQI in every hour (Wilson 95% interval 99.26% to 100%). No parameter is fitted, so this is a point hypothesis, not a model tuned to the data. The one tie in 514 hours rounds up, which is the whole difference from rounding half to even (Figure 3b).

| Candidate city rule (514 complete hours) | Exact | Mean abs. error | Largest error |
| --- | --- | --- | --- |
| Mean of station AQIs, rounded half up | 514 (100%) | 0.00 | 0 |
| Mean of station AQIs, rounded half to even | 513 (99.8%) | 0.002 | 1 |
| AQI of the mean concentration | 21 (4.1%) | 15.8 | 92 |
| Median station AQI | 14 (2.7%) | 16.0 | 78 |
| Highest station AQI | 0 | 113.0 | 320 |
| Lowest station AQI | 0 | 92.5 | 270 |

A filtering artefact would not explain this, because accuracy falls in order as our station set becomes less complete: 100% on 329 hours where the portal’s stated count matches ours and on 185 where it states none and we hold all 11; 41% (7 of 17) one station short; 11% (1 of 9) two or more short; and 6% (6 of 106) where we hold fewer than the count the portal states (Figure 3a). The same rule holds outside Lahore, using first-read station values: 1,463 of 1,486 multi-station city-hours in 35 cities are exact (98.45%, Wilson 97.69 to 98.97). The 1,423 single-station hours are a weak test, since the mean of one value is that value, and 1,419 of them are exact. These figures include one correction made after seeing the data, which we report: Chakwal’s 40 misses vanished (40 of 40 exact) once a station that the portal added on 19 December, absent from our registry, was assigned to Chakwal. It lies 0.6 km from Chakwal city (the next city is 41 km away), and its portal number falls in the series of district head-office stations; but the assignment is confirmed only on the 40 hours that prompted it. Without it, 1,423 of the 1,486 multi-station hours are exact (95.76%). Of the remaining 27 misses, 13 fall in one six-hour window on 17 December, in three cities. The portal’s daily calendar figure is the same rule one level up: the rounded mean of the day’s 24 hourly city values, 62 of 63 Lahore days, read once on 11 December. The calendar endpoint has since refused requests from outside the portal’s own pages, so this is not re-scored.

![Figure 3](figures/fig3_city_index.png)

*Figure 3.* (a) Share of Lahore city-hours that the rounded mean of station AQIs reproduces, by how complete our station set is. (b) Six candidate rules on the 514 complete hours. Whiskers: Wilson 95% intervals.

### 5.4 The cap reaches the headline

Because the city figure averages values already truncated at 500, a station’s excess above 500 is lost from the headline. From 3 November, when the top band opened, the rule is exact on all 305 complete Lahore hours, and in 129 of them (42.3%) at least one station was published at 500. With the capped stations’ estimated values put back, the city figure would be higher by a median of 17 points (upper quartile 37, 90th percentile 62, maximum 113). It would be at least 10 points higher in 84 hours, at least 50 higher in 22, and in a higher band in 23. These are lower bounds: in 6 of the 129 hours a capped station is past the plausibility bound, its estimate is refused, and it counts at 500. Before 3 November the old saturation worked the other way as well, publishing 500 for stations at 401 to 499 and so raising some city values.

### 5.5 Published city values are revised later

Of 1,644 Lahore city-hours, 243 changed between reads. In 99 the value later returned to its first reading; in 144 (8.8%) the final value differs from the first published one: 89 up and 55 down, median change 6 points, 45 by 10 or more, at most 69, and 11 that change band (Figure 4a). Lahore station values were never revised. The station mean explains the revisions. Where we hold all 11 stations, it reproduces the city value of the same read in 488 of 488 hours. Where we hold 10, it reproduces the first-published value in 73 of 107 hours but the final value in only 38 (Figure 4b). This is consistent with a portal that publishes the mean of the stations reported so far and revises it when late stations arrive, without marking the first value as provisional; 34 of the 107 ten-station hours are not explained this way. Since the archive does not read every hour, 8.8% is a lower bound.

![Figure 4](figures/fig4_revisions.png)

*Figure 4.* (a) Final minus first-published Lahore city AQI for the 144 hours revised after publication. (b) Share of hours where the rounded mean of first-read station AQIs equals the first-published, same-read and final city value, with 11 and with 10 stations held. Whiskers: Wilson 95% intervals.

### 5.6 The same air, a milder label

For the same hourly PM2.5, the US EPA’s 2024 table gives a higher index in 99.2% of 4,189 PM2.5-set Lahore station-hours, by a median of 23 points (10th to 90th percentile 12 to 72). Of the 668 hours the portal labelled “Moderate” or better, 326 (48.8%) would be “Unhealthy” or worse on the US 2024 table. At 60 µg/m³ the portal’s current table gives 132 (“Moderate”) where the US table gives 154 (“Unhealthy”). Different scales are a legitimate national choice; the point is that the public is not told which scale, or which version, it is reading.

## 6. Discussion

**The index is consistent; its documentation is not.** A function recovered to the last point over two months and 40 further cities is applied consistently, which is the precondition for trust. What fails is everything around it. The one published table is two breakpoints out of date. The governing order names an averaging period the portal does not use. The support page describes a combination rule the portal stopped applying in November. None of the four changes we date was announced, and only a continuous archive made them visible: a visitor to the portal sees only that a number moved.

**The changes to the arithmetic lower the index for some concentrations.** The two moved PM2.5 edges each lower the index for a range of concentrations, by up to 7 points for the second. The gas rule lowers it in evening hours when traffic gases out-read dust, by up to 69 points against the agency’s own table. Averaging capped station values hides how far above 500 a city’s worst stations are. Opening the top band on 3 November also lowered the published values of those hours, from 500 to 401 to 499, but it added information: stations above 400 are no longer all shown as 500. Not every change went one way: the 2022 relabelling made the band names stricter, and the old saturation at 400 raised some values. We do not infer intent. Each change may have a technical reason, such as an instrument issue or a new policy. The point is that the reason, the date and the effect were not published, and the band drives the advice.

**Revisions without a flag.** Publishing a provisional mean and correcting it is reasonable practice. Doing so without marking the first value as provisional means that a screenshot, a news report or an archived value can disagree with the portal later, with no way to tell which is right. Two lines on the page would fix it: “provisional, n of N stations reported” and “revised at hh:mm”.

**What we recommend.** These follow from the findings and from documented practice elsewhere ([US EPA 2026](https://document.airnow.gov/technical-assistance-document-for-the-reporting-of-daily-air-quailty.pdf); [WHO Regional Office for Europe 2026](https://www.who.int/publications/i/item/9789289062701)):

1. Publish the operating breakpoint table, averaging period, rounding rule and combination rule, with a version number and effective date, and a change log.
2. State on the page how the city figure is formed, how many stations it averages, and whether the value is provisional or revised.
3. Report values above 500, or at least the station concentrations behind a 500, as the agency’s own 2022 table (“401–500+”) and its 2024 reports did.
4. Either restore gases to the index or amend the support page and the order to match the practice.
5. Keep a public archive of published values, so that independent checks like this one do not depend on outside collectors.

**Generality.** The method needs no access beyond the public page: an hourly archive with every read kept in version control; a reconstruction scored on hours that can tell rival rules apart; a cross-check against the source’s own metadata; and a hold-out recorded after the rule is written down. It applies to any index whose inputs and outputs are both published, which covers most national AQI portals.

## 7. Limitations

- **Coverage.** The archive holds 39.3% of calendar hours for Lahore stations, and nights are under-sampled. Rates are over the hours held; any hour-of-day statistic is biased toward evenings.
- **Short series outside Lahore.** The network results rest on 13 days (11 to 24 Dec). One registry correction was made after seeing the data (Section 5.3), and we report the rate with and without it.
- **The cap.** Hours published at 500 cannot be scored, and they are 9.2% of Lahore station-hours. Above 500 the estimates continue a band that is validated only up to 500, so the size of the cap effect is an extrapolation and a lower bound.
- **Timing of changes.** A change is seen only at the next read. The gas-rule change is bracketed within 49 hours. The 3 November changes fit a two-hour window only if the edge move and the opening of the top band happened together; separately they are bracketed within 47 and 9 hours.
- **Causes.** We observe what the published output does, not why. An instrument or software change could produce the gas rule; only the agency can say.
- **Few decisive hours since the change.** Winter particulates usually out-read gases, so 33 decisive hours since 12 November test the gas rule, six of them in the hold-out. The portal’s own label agrees on all 33, which is the stronger evidence.
- **Rounding.** The exact rate depends on rounding concentrations in binary floating point (Section 5.1).
- **One agency.** We have applied the method to one portal. Its generality is argued, not yet shown.
- **In-sample choices.** Several bands, both dated rules and the rounding were chosen on the Lahore archive, so the 99.77% is partly in-sample. The dates of the changes were also found from the data, so before-and-after counts describe a change rather than test it. The hold-out (1,230 hours, 6 decisive) and the 40 other cities (5,734 hours, 45 decisive) are the tests.
- **Weak tests in single-station cities.** Half of the network city-hours come from cities with one station, where the city value equals the station value. We lead with the multi-station hours for that reason.

## 8. Statements

**Code availability.** All numbers come from scripts in the project repository: `airlume/aqi.py` (the function), `scripts/w1_rescore_2026_12_10.py`, `scripts/portal_reconstruction_2026_12_11.py`, `scripts/portal_revisions_2026_12_17.py` and `scripts/paper1_numbers_2026_12_24.py`, with their outputs in `data/eval/` dated 24 Dec 2026. Four figures come from earlier recorded runs, not these scripts: the averaging-window comparison (24 Oct), the daily calendar (11 Dec), and the fits to the agency’s daily reports and the decimal-rounding rate (both re-checked independently on 24 Dec). All are in the project history (docs/HISTORY.md). \[Repository URL or DOI after release.\]

**Data availability.** The archive is of EPA Punjab’s public output. Whether we may redistribute it is a question for EPA Punjab \[date asked, and the answer\]; we will release it if they agree. Until then the collector code lets anyone rebuild it from the portal.

**Right of reply.** \[Before submission: the findings sent to EPA Punjab, with a date and any reply recorded here.\]

**Use of AI.** An AI assistant (Claude, Anthropic) helped write the analysis code and draft this text from the project’s verified records. The authors checked every number against the scripts’ outputs and are responsible for the content. \[Confirm wording against UMT’s and the venue’s policy.\]

**Author contributions.** \[To be agreed by all authors.\]

**Competing interests.** None. **Funding.** None.

## References

**Peer-reviewed.** Papers marked (not read in full) are cited from their records; read each before submission.

- Andrews SQ (2008). Inconsistencies in air quality metrics: ‘Blue Sky’ days and PM10 concentrations in Beijing. *Environmental Research Letters* 3, 034009. [doi:10.1088/1748-9326/3/3/034009](https://doi.org/10.1088/1748-9326/3/3/034009) (not read in full)
- Chen Y, Jin GZ, Kumar N, Shi G (2012). Gaming in air pollution data? Lessons from China. *B.E. Journal of Economic Analysis & Policy*. [doi:10.1515/1935-1682.3227](https://doi.org/10.1515/1935-1682.3227) (not read in full)
- Ghanem D, Zhang J (2014). ‘Effortless perfection:’ Do Chinese cities manipulate air pollution data? *Journal of Environmental Economics and Management*. [doi:10.1016/j.jeem.2014.05.003](https://doi.org/10.1016/j.jeem.2014.05.003) (not read in full)
- Greenstone M, He G, Jia R, Liu T (2022). Can technology solve the principal-agent problem? Evidence from China’s war on air pollution. *American Economic Review: Insights* 4(1), 54–70. [doi:10.1257/aeri.20200373](https://doi.org/10.1257/aeri.20200373) (not read in full)
- Munawar S, Hamid M, Khan MS, Ahmed A, Hameed N (2017). Health monitoring considering air quality index prediction using neuro fuzzy inference model: a case study of Lahore, Pakistan. *Journal of Basic and Applied Sciences* 13. [doi:10.6000/1927-5129.2017.13.21](https://doi.org/10.6000/1927-5129.2017.13.21) (not read in full)
- Plaia A, Ruggieri M (2011). Air quality indices: a review. *Reviews in Environmental Science and Bio/Technology*. [doi:10.1007/s11157-010-9227-2](https://doi.org/10.1007/s11157-010-9227-2) (not read in full)
- Sharma G, Parmar PD, Nema AK, Gargava P, Kota SH (2026). Systematic exposure bias in city-level air quality reporting revealed by 38 years of Indian observations. *Scientific Reports*. [doi:10.1038/s41598-026-40057-w](https://doi.org/10.1038/s41598-026-40057-w) (not read in full)
- Zou EY (2021). Unwatched pollution: the effect of intermittent monitoring on air quality. *American Economic Review*. [doi:10.1257/aer.20181346](https://doi.org/10.1257/aer.20181346) (not read in full)

**Official documents.**

- EPA Punjab (2023). *Punjab State of Environment Report 2022*, Annexure IV, “Breakpoints for calculation of AQI by EPA Punjab”, p. 133. epd.punjab.gov.pk/system/files/Report 2022.pdf
- EPA Punjab (2025). Order No. 355/PA to DG/EPA/2025, “AQI Calculation & Dissemination mechanism”, 1 Oct 2025. [PDF](https://epd.punjab.gov.pk/system/files/AQI%20Calculation%20%26%20Dissemination%20mechanism_1.pdf)
- EPA Punjab (2026). Order No. 475/PA/DG/EPA/2026, AQI Crisis Management Plan, 26 Apr 2026. [PDF](https://epd.punjab.gov.pk/system/files/475PADGEPA2026.pdf)
- EPA Punjab. AQI portal support page, “How is AQI calculated?” [aqi.punjab.gov.pk/support](https://aqi.punjab.gov.pk/support) \[archive a dated copy\]
- US EPA (2024). Final updates to the AQI for particulate matter: fact sheet. [PDF](https://www.epa.gov/system/files/documents/2024-02/pm-naaqs-air-quality-index-fact-sheet.pdf)
- US EPA (2026). *Technical Assistance Document for the Reporting of Daily Air Quality – the Air Quality Index (AQI)*, EPA-403/B-26-003. [PDF](https://document.airnow.gov/technical-assistance-document-for-the-reporting-of-daily-air-quailty.pdf)
- WHO Regional Office for Europe (2026). *Air quality indexes: key considerations and roadmaps for best practices*. ISBN 9789289062701. [Page](https://www.who.int/publications/i/item/9789289062701)
- CPCB (2025). National AQI Bulletin, 18 Nov 2025. [PDF](https://cpcb.nic.in/upload/Downloads/AQI_Bulletin_20251118.pdf)

**Press and grey literature.**

- Raza A (2021). EPA to adopt new formula to bring down AQI. *The News International*, 16 Dec 2021. [Link](https://www.thenews.com.pk/print/917082-epa-to-adopt-new-formula-to-bring-down-aqi)
- Randhawa S (2025). Punjab’s air quality dashboard shows inconsistent readings, incomplete data. *Minute Mirror*, 7 Nov 2025. [Link](https://minutemirror.com.pk/punjabs-air-quality-dashboard-shows-inconsistent-readings-incomplete-data-667768/)
- Pakistan Today (2026). Punjab’s air quality dashboard stops at 500 even as pollution rises further, 14 Nov 2026. [Link](https://www.pakistantoday.com.pk/2026/11/14/punjabs-air-quality-dashboard-stops-at-500-even-as-pollution-rises-further)
- Ramadas A (2026). Same air, different rulers. Working paper. [GitHub](https://github.com/abhiramiramadas/same-air)

## Before submission

Apart from the four earlier figures named in Section 8, every number above was produced on 24 Dec 2026 from the archive to 24 Dec 11:00 PKT and re-derived the same day by an independent check with its own code. That check found no wrong count. It found six overstated or unsupported statements, all corrected in this version: the cap effect, the 3 November timing, the gas rule when particulates are missing, the city count, the network rate and the code statement. What still stands between this draft and a submission:

- [ ] Send EPA Punjab the findings, with Dr Rimsha in copy, asking for a right of reply and permission to redistribute the archive. Record the date and any answer in Section 8.
- [ ] Read in full the eight papers marked (not read in full), through the UMT library. Compare Munawar et al. (2017) Table 3 with Annexure IV.
- [ ] Search Scopus, Web of Science and Google Scholar for prior reconstructions of an official AQI, and list the queries in the supplement.
- [ ] Archive dated copies of the portal’s support page, Annexure IV (p. 133) and Order 355.
- [ ] Open the 2023 and 2024 State of Environment reports’ annexes page by page, to confirm the table was not republished.
- [ ] Add station NET-036 to the network registry in code, then re-run all five scripts on one final data cut and refresh every number.
- [ ] Choose the venue with Dr Rimsha. *Environmental Data Science* (Cambridge, open-access costs covered for Pakistan-based corresponding authors) fits best; *Data & Policy* is the governance-framed alternative. Fit length, abstract limit and format to it.
- [ ] Agree author order, contributions and the AI-use statement under UMT’s policy.
- [ ] Write the supplement: search queries, the fitted band edges by era, the Annexure IV transcription, and the list of decisive hours.
- [ ] After EPA’s answer, post a preprint (EarthArXiv) to date the work.
