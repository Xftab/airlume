> Exported 24 Dec 2026 from the claude.ai doc "Paper 1 draft" (https://claude.ai/artifact/MYX7WYpHhnvC4h4sVpc2LB), then revised on 24 Dec evening after a second review round, and on 25 Dec with every number re-run on one data cut (commit bc998b50, hourly data to 25 Dec 03:00 PKT). This file is now newer than that doc.

# Paper 1 draft: Reconstructing and auditing Punjab’s official air quality index

Dec 24, 2026 · @Xftab

**Working title:** Auditing an official air quality index from its own output: undocumented method changes, a capped city average and post-publication revisions in Punjab, Pakistan

**Authors:** Muhammad Aftab Ahmad, Kiran Saif, Tehreem Fatima, Rimsha Anam. Department of \[department\], University of Management and Technology, Lahore, Pakistan. Corresponding author: \[name, email\]. Author order and roles to be agreed by all four.

**Status:** full draft for supervisor review, 25 Dec 2026. Not for submission until the checklist at the end is done.

## Abstract

Official air quality indices (AQIs) decide what the public is told about the air, yet the method behind a published number may be unstated and may change without notice. We show that such an index can be audited from its own output. From 17 October to 25 December 2026 we read the Punjab (Pakistan) government’s AQI portal about once an hour while our collector was running, and kept each read in version control. A piecewise-linear function recovered from the portal reproduces its hourly station AQI exactly in 99.78% of 6,227 Lahore station-hours below the 500 cap (partly in-sample), and in 99.69% of 6,524 station-hours in 40 other cities where it was never fitted. The city AQI is the rounded mean of station AQIs, exact in 526 of 526 Lahore hours with a complete station set. We find three changes to the arithmetic with no announcement found: two PM2.5 breakpoints moved, and from about 12 November the published value follows particulates even where a gas sub-index is higher, although the portal’s support page describes otherwise. Its output cannot show why. Since 3 November, 44.5% (day-clustered 95% interval 35 to 53) of complete hours average in a station capped at 500; extrapolating the top band suggests the city figure is a median 17 points lower in those hours. Also, 8.7% (6 to 12) of Lahore city-hours ended with a value different from the one first read, without a flag. The method needs only public output and a continuous archive.

**Keywords:** air quality index; data transparency; reproducibility; algorithm audit; environmental information; Pakistan

**Impact statement.** People and officials in Punjab act on a published air quality number whose method has changed, with no notice that we could find. We show that anyone with an hourly archive of the public page can recover the method, date changes to it, and see what the headline leaves out. The findings concern documentation and display, not the accuracy of the monitors. Publishing the breakpoint table, the combination rule, effective dates and a revision flag would let the public check the number.

## 1. Introduction

An AQI turns pollutant concentrations into one number and a band name, and the band decides the advice: whether schools stay open, whether people with asthma stay indoors. In Punjab, Pakistan, the number also triggers administrative action. EPA Punjab’s 2026 crisis plan starts departmental measures when the index reaches set thresholds (Order 475/PA/DG/EPA/2026). So the function that maps concentrations to the index is a policy instrument, not a technical detail.

Punjab’s portal (aqi.punjab.gov.pk) publishes an hourly AQI for every monitoring station and every monitored city, with the concentrations behind it. Its support page says the index is the highest of six pollutant sub-indices. The order that governs the index (Order 355/PA to DG/EPA/2025, effective 3 October 2025) names the six pollutants and an 8-hour averaging basis, but gives no breakpoints, no formula and no rule for combining stations into a city figure. A breakpoint table was published once, as an image in an annex of the 2022 State of Environment Report. The index has also been at the centre of public dispute. In November 2026 the provincial government defended the portal’s 500 cap by saying that the United States also stops at 500 ([Pakistan Today 2026](https://www.pakistantoday.com.pk/2026/11/14/punjabs-air-quality-dashboard-stops-at-500-even-as-pollution-rises-further)); the US EPA’s own guidance computes values above 500.

When a method is not documented, a user cannot tell whether a change in the number reflects the air or the formula. We ask whether the method can be recovered from the published output alone, and what a continuous record of that output reveals.

**Contributions.**

1. **An exact reconstruction of an operating official index from its own output.** The recovered station function reproduces the portal exactly in 99.78% of 6,227 Lahore station-hours, and in 99.69% of 6,524 station-hours in 40 other cities to which it was never fitted.
2. **The city aggregation rule, identified as a point hypothesis with no fitted parameter.** It is the rounded-half-up mean of the published station AQIs: 526 of 526 Lahore hours exact, and 98.59% of 1,698 multi-station hours in 19 other cities. Its accuracy falls in order as our station set becomes less complete, which rules out a filtering artefact.
3. **Three dated changes to the arithmetic, with no announcement found**, each confirmed on the agency’s own output and, for the gas rule, on its own dominant-pollutant label and on 51 decisive hours recorded after the rule was written down. A PM2.5 breakpoint moved at an undetermined time between the agency’s 2024 reports and the start of our archive; a second moved, and the top band opened, around 3 November 2026; and from about 12 November gases are ignored whenever particulates are reported. A fourth change, to the band names, is documented from the agency’s own reports.
4. **Two consequences that the public cannot see.** The cap propagates into the city headline (since 3 November, 44.5% of complete hours average in a capped station), and 8.7% of Lahore city-hours end with a value different from the one first read, with no flag.
5. **A general audit method**: an hourly archive with every read kept in version control, a reconstruction scored on hours that could tell rival rules apart, a cross-check against the source’s own metadata, and a hold-out of hours archived after the rule was written down.

The portal is reproducible, which is to its credit: a deterministic function, applied consistently, recovered to the last point. The findings are about documentation, versioning and display, not about the measurements.

## 2. Background and related work

**How an AQI is built.** Many national indices follow the US EPA design: each pollutant’s concentration is mapped to a sub-index by linear interpolation within bands, and the highest sub-index is the AQI ([Kanchan et al. 2015](https://doi.org/10.5572/ajae.2015.9.2.101); [US EPA 2026](https://document.airnow.gov/technical-assistance-document-for-the-reporting-of-daily-air-quailty.pdf)). The US EPA documents its tables, averaging periods, rounding and reporting rules in a technical assistance document. Its May 2026 edition computes values above 500 on the top band’s slope and reports an area’s highest monitor rather than an average ([US EPA 2026](https://document.airnow.gov/technical-assistance-document-for-the-reporting-of-daily-air-quailty.pdf)). When the US changed its PM2.5 breakpoints in 2024 it published the old and new tables, the reason and an effective date ([US EPA 2024](https://www.epa.gov/system/files/documents/2024-02/pm-naaqs-air-quality-index-fact-sheet.pdf)). WHO Europe’s 2026 roadmap on AQIs asks agencies to publish concentrations beside the index and to move toward health-based multipollutant indices ([WHO Regional Office for Europe 2026](https://www.who.int/publications/i/item/9789289062701)).

**Auditing official air data.** A line of work tests whether reported air quality has been manipulated. In Beijing, part of the reported rise in “Blue Sky” days came from changes in which monitoring stations were counted and from a shift of reported daily PM10 from just above to just below the standard ([Andrews 2008](https://doi.org/10.1088/1748-9326/3/3/034009)). Officially reported index values in 37 Chinese cities show a discontinuity at the same cutoff, although the index still tracks independent measures ([Chen et al. 2012](https://doi.org/10.1515/1935-1682.3227)), and a discontinuity test flags suspicious PM10 reporting in about half of Chinese cities ([Ghanem and Zhang 2014](https://doi.org/10.1016/j.jeem.2014.05.003)). Automating monitoring in China raised reported PM10 by about 35% ([Greenstone et al. 2022](https://doi.org/10.1257/aeri.20200373)), and in the US, satellite aerosol readings are about 1.6% higher on the days a once-in-six-days monitor does not sample ([Zou 2021](https://doi.org/10.1257/aer.20181346)). That work asks whether the monitoring record reflects the air people breathe. Andrews also checked the city figure against its parts: the mean of the station index values equalled Beijing’s official value on 86.3% of the days compared and was within one unit on 99.5%. Comparing an official city index with its station values is therefore not new. We ask a further question for a portal that does not document it: what function turns the readings into the published numbers, and when did it change?

**Auditing algorithms and data vintages.** Studying a system through its inputs and outputs, without its code, is an established method in algorithm accountability ([Diakopoulos 2014](https://core.ac.uk/download/161457012.pdf)), and collecting those outputs by direct scraping is one of the recognised audit designs ([Bandy 2021](https://doi.org/10.1145/3449148)). Keeping dated copies of published data to see how they are later revised is also established: macroeconomists archive data “vintages” because revisions can change conclusions ([Croushore and Stark 2000](https://facultystaff.richmond.edu/~dcrousho/docs/brso00dc.pdf)), and two downloads of one commercial ESG rating database showed widespread retroactive changes ([Berg et al. 2020](https://www.ecgi.global/publications/working-papers/is-history-repeating-itself-the-unpredictable-past-of-esg-ratings)). We apply both ideas to an official air quality index.

**Pakistan.** [Munawar et al. (2017)](https://doi.org/10.6000/1927-5129.2017.13.21) built a four-category table from national air quality standards as input to a fuzzy model for Lahore; it covers five pollutants, omits PM10 and is not the agency’s operating table. EPA Punjab printed its own table once, as Annexure IV of the Punjab State of Environment Report 2022 (p. 133), an image that text search does not find. A 2021 press report described a new formula expected to lower published values by about a quarter, without breakpoints (The News, 16 Dec 2021). A four-week watch of the 2025 dashboard found inconsistent readings and the 500 cap (Minute Mirror, 7 Nov 2025). That watch was observational. It did not recover the function, give an exactness rate or date any change.

**City aggregation.** India’s national bulletin averages a city’s stations and notes that averaging is not a sound approach (CPCB bulletin, 18 Nov 2025). A study of Indian cities compared the share of poor-or-worse days under the city average and under residential stations only, in 12 cities: for 2009 to 2024 the median gap was 2.6 percentage points, with much larger gaps in some industrial cities ([Sharma et al. 2026](https://doi.org/10.1038/s41598-026-40057-w)). It takes the averaging rule as given. The closest technique to ours inverts India’s published sub-index to recover PM2.5 (Ramadas 2026, working paper on GitHub). That formula is known; ours was not.

We searched for prior recovery of an undisclosed official AQI function or detection of unannounced method changes (web search and Crossref, 27 Nov to 25 Dec 2026; exact queries in the supplement) and found none. We did not search Scopus or Web of Science, so we state this as what we searched, not as an absolute.

## 3. Data: an hourly archive with every read kept

A collector reads the portal’s public station map and city table about once an hour and commits what it reads to a public git repository. Each commit is therefore one dated read of the portal. The archive file keeps the last value read for each station-hour or city-hour, but the git history keeps every value ever read, which is what lets us measure revisions (Section 4.5).

| Series | Span | Size | Used for |
| --- | --- | --- | --- |
| Lahore stations: AQI, six concentrations, the portal’s dominant-pollutant label | 17 Oct to 25 Dec 2026 | 6,867 station-hours, 11 stations | Station function, the three changes |
| Lahore city AQI, with the portal’s station count when it states one | 17 Oct to 25 Dec 2026 | 1,660 city-hours | City rule, cap effect, revisions |
| Stations and cities outside Lahore | 11 to 25 Dec 2026 | 6,663 station-hours, 6,524 below the cap (69 stations); 3,312 city-hours with station rows (35 cities) | Out-of-sample tests |
| EPA Punjab daily station reports (PDF), concentration and AQI printed together | Oct 2020 to Dec 2025 | 3,089 readings, 2,488 with both concentration and AQI | The published table and its history |

**Coverage.** The collector runs on a laptop and misses hours when it sleeps. Of 1,660 calendar hours from 17 October, 659 (39.7%) hold at least one Lahore station reading. Capture is lowest at night: 13% to 17% of hours between 02:00 and 05:00 local time, against 62% to 72% between 19:00 and 21:00. The Lahore city series holds all 1,660 hours. Every rate below is over hours the archive holds, and no result depends on night-time hours being present. The series starts on 17 October because the first three days predate the recovered table.

**The portal’s own metadata.** Each station row carries the portal’s statement of which pollutant set the index. This field is independent of our arithmetic, so it gives a second test of any rule we infer. The city table sometimes states how many stations were averaged and sometimes leaves the field blank (211 of 659 matched hours).

## 4. Methods

**4.1 The station function.** For pollutant p with concentration C in the band \[C\_lo, C\_hi\] that maps to \[I\_lo, I\_hi\], the sub-index is the usual linear interpolation, rounded half up:

```latex
I_p = \operatorname{round}\!\left(\frac{I_{hi}-I_{lo}}{C_{hi}-C_{lo}}\,(C - C_{lo}) + I_{lo}\right), \qquad \mathrm{AQI} = \max_{p} I_p
```

Concentrations are taken as the portal shows them (µg/m³, CO in mg/m³), rounded to one decimal. The bands were first fitted from 304 archived rows on 16 October by regressing concentration on published AQI within each band. The SO2 and CO bands were later set to Annexure IV after it was found. For O3 and NO2 the archive gives bands up to AQI 200 only; above that the sub-index is refused rather than taken from Annexure IV, because too few archived hours lie there to confirm that the portal uses the printed bands, so a guess can never set a value. Several choices were made on this archive: the O3 and NO2 bands to AQI 200, the PM2.5 401 to 500 band, the two dated rules and the rounding. The Lahore rate is therefore partly in-sample; the hold-out and the 40 other cities are the out-of-sample tests.

We score two versions against the published station AQI. The **table-only** version takes the maximum over all six pollutants, as Annexure IV and the portal’s support page prescribe. The **dated** version adds the two rules found in the data (Section 5.2): the PM2.5 table in force at that hour, and from 12 Nov 2026 the maximum over PM2.5 and PM10 alone whenever either is reported. Hours the portal published at exactly 500 are excluded, because a capped value cannot be scored.

**4.2 Decisive hours and the portal’s label.** A rule about gases can only be tested on hours where it matters. We call a station-hour **decisive** when its highest gas sub-index exceeds its highest particulate sub-index on the published table. On those hours we compare the published value with both, and we tabulate the portal’s own dominant-pollutant label. The hold-out is every hour archived after 7 Dec 2026 18:00 PKT, the last hour available when the gas rule was written down (it was committed to the repository on 7 Dec 2026 at 20:14 PKT, commit 3bfb5596). The split dates themselves were found from the data, so the before and after counts describe the change; the hold-out and the decisive hours outside Lahore test it.

A change in the gas arithmetic could look the same, so on every decisive hour from 12 Nov, Lahore and network, we also score rivals to the PM-only rule: the maximum of all sub-indices with concentrations averaged over the trailing 8 or 24 hours (gases only, or all six pollutants), and suppression of gas readings (the leading gas only). A window mean uses the hours our archive holds, so it only approximates an average the portal would form; we report it with any hours held and with at least 75% of them. A rival and the PM-only rule can be told apart only on hours where their predictions differ.

**4.3 Band edges.** For PM2.5-set hours (by the portal’s label) below 500, we regress concentration on published AQI within each band, separately before and after 3 Nov 2026 06:00 UTC, and read off the concentration at each band’s top edge.

**4.4 The city rule.** We compare six candidate rules: the mean of the published station AQIs rounded half up, the same mean rounded half to even, the AQI of the mean concentration, and the median, maximum and minimum station AQI. They are scored on **complete** hours: those where the portal states its station count and we hold that many stations, and those where it states none and we hold all 11. As a control we score the leading rule on incomplete hours too.

**4.5 Revisions.** From the git history we recover, for each key, every value read and the commit that read it. For each Lahore city-hour we record the first published value and the final one. For each hour we also compute the rounded mean of the first-read station values and compare it with the first, the final, and the **same-read** city value: the one in the commit that brought the last station row.

**4.6 The cap in the city figure.** Where a station published 500, we estimate its uncapped sub-index by continuing the top band’s slope. This is the US EPA’s method. The PM10 top band is validated to the cap (310 of 310 PM10-set hours at AQI 401 to 499 reproduce exactly), but its continuation above 500 cannot be tested. We refuse an estimate beyond twice the top band’s upper edge (PM2.5 900, PM10 1,300 µg/m³). The understatement of an hour is the rounded mean with estimates minus the published city value. We report it from 3 Nov 2026 only: before then the portal published 500 for any table value above 400, so a station at 500 may have been below 500 and no estimate is possible.

**4.7 Comparison with the US 2024 table.** For PM2.5-set hours we apply the US EPA’s 2024 PM2.5 breakpoints to the same hourly concentration. The US index uses a 24-hour (NowCast) average, so this compares tables, not reported values.

**4.8 Statistics.** Hours of one day are dependent, so headline shares carry a day-clustered bootstrap interval (whole Pakistan calendar days resampled, 2,000 resamples, seed 7). Other intervals are Wilson 95% intervals, which assume independent hours and are likely too narrow. No hypothesis was chosen after looking at the hold-out.

## 5. Results

### 5.1 The station function reproduces the portal

The dated function reproduces the published station AQI exactly in 99.78% of 6,227 Lahore station-hours over 66 days. One hour is off by more than a point: an NO2 reading above the last fitted band, which the function refuses as designed.

| Target (below the cap) | Station-hours | Exact | 95% CI | Within 1 point | Mean abs. error |
| --- | --- | --- | --- | --- | --- |
| Dated function, Lahore, 17 Oct to 25 Dec 2026 | 6,227 | 99.78% | 99.64 to 99.90 (day-block bootstrap) | 99.98% | 0.007 |
| Table-only (maximum of all six pollutants), same hours | 6,227 | 99.25% | 98.90 to 99.54 (bootstrap) | 99.47% | 0.130 |
| Dated function, Lahore hold-out (after 7 Dec 18:00 PKT) | 1,346 | 99.78% | 99.48 to 100 (day bootstrap, 18 days) | 100% | 0.002 |
| Dated function, 40 other cities (11 to 25 Dec), never fitted there | 6,524 | 99.69% | 99.58 to 99.79 (day bootstrap, 14 days) | 100% | 0.003 |

Another 640 Lahore station-hours (9.3%) were published at exactly 500. They are excluded from the rates above and scored separately, as 500 or below:

| Station-hours | Function gives 500 | Function gives below 500 |
| --- | --- | --- |
| Lahore, published 500 | 638 | 2 |
| Lahore, published below 500 | 0 | 6,227 |
| Other cities, published 500 | 139 | 0 |
| Other cities, published below 500 | 0 | 6,524 |

The two misses are one station (LHR-BR, 8 Nov, 13:00 and 14:00 PKT) with SO2 at 3,279 and 3,514 µg/m³, above the last SO2 band (1,600). The function refuses a gas there and gives 223 and 224 from PM2.5; the portal published 500. The exactness depends on one implementation detail: concentrations are rounded to one decimal in binary floating point. With exact decimal rounding the same function scores 99.57% to 99.58% (half up or half to even), against 99.78%, so the portal probably rounds the same way.

The portal’s live product is an hourly index. On 2,380 station-hours from 14 to 24 October, hourly concentrations reproduce the published AQI with mean absolute error below 0.01 points (2,374 exact), against 44.0 for 8-hour and 53.8 for 24-hour means. This uses the current recovered bands on the table then in force, and part of these hours was used to fit them; when first measured on 24 October, with the bands as then known, the three errors were 1.7, 45.1 and 54.7. Order 355 specifies 8-hour averages.

### 5.2 Four changes, with no announcement found

**(a) The AQI 200 edge for PM2.5 moved from 140 to 150 µg/m³ between the agency’s 2024 reports and the start of our archive.** Annexure IV (2022) puts it at 140, and EPA Punjab’s daily reports fit 140.0 to 140.4 in each of 2022, 2023 and 2024 (refitted 25 Dec; the 2025 PM2.5 rows print no concentration). The portal’s published values put it at 149.98 before 3 November and 149.87 after (R² at least 0.9995 in that band; Figure 1a).

**(b) Around 3 November 2026 the AQI 150 edge moved from 70 to 75 µg/m³, and the top band opened.** Of the PM2.5-set hours where the two tables give different values, 1,019 of 1,020 before the change match the old table, and 1,001 of 1,003 after it match the new one. The fitted edge is 70.00 before and 74.96 after. A given PM2.5 concentration in this range now reads up to 7 points lower than before. Apart from one stray hour on each side (24 October and 6 December), the last hour that matches only the old table is 1 Nov 08:00 UTC and the first that matches only the new one is 3 Nov 07:00 UTC. Separately, all 125 station-hours whose table value was 401 to 499 were published as 500 until 3 Nov 05:00 UTC, and 455 of 455 were published at their table value from 3 Nov 14:00 UTC (Figure 1b). Both observations fit a single change between 05:00 and 07:00 UTC on 3 November, but they do not prove it was one change.

![Figure 1](figures/fig1_table_and_cap.png)

*Figure 1.* (a) Published station AQI against hourly PM2.5 for Lahore station-hours whose portal label is PM2.5 (30 to 160 µg/m³), before 3 Nov 2026 (n = 1,244) and from it (n = 1,147); dashed line: Annexure IV (2022). (b) Station-hours whose particulate sub-index on the current table is 401 to 499: published value against table value. Before 3 Nov all 125 were published as 500; after it, all 455 at their table value.

**(c) From about 12 November, gases no longer set the index when particulates are reported.** Over the 165 decisive station-hours, the published value and the portal’s own label switch together (Figure 2):

| Decisive hours | n | Portal labels a gas | Published = gas sub-index | Published = particulate sub-index |
| --- | --- | --- | --- | --- |
| Before 12 Nov 2026 | 132 | 132 | 132 | 0 |
| From 12 Nov 2026 | 33 | 0 | 0 | 33 |

Before the change the portal named the same gas as our table in 132 of 132 hours (86 O3, 28 NO2, 18 CO). After it, the published value sits a median 18 points below the agency’s own table, up to 69 points. Affected hours fall between 14:00 and 22:00 local time, mostly CO in the evening (19 of 33). The change lies between 11 Nov 18:00 and 13 Nov 19:00 PKT. One station-hour without particulate data (LHR-EG, 12 Nov 23:00 PKT) was published as its CO sub-index, 61. It falls inside the interval in which the change happened, so what the portal does without particulates after the change is untested. Six decisive hours fall in the hold-out, recorded after the rule was written down, and the dated rule is exact on all six; the table-only rule misses all six, by 1 to 64 points. Outside Lahore, all 45 decisive station-hours (16 stations, 11 to 25 Dec, mostly ozone) were published at the particulate sub-index, and the portal never labelled a gas; there the published value sat a median 13 points below the agency’s table, up to 162. The portal’s support page still says that the AQI is the highest of six sub-indices.

*Rival explanations.* We scored the rivals of Section 4.2 on the 33 Lahore decisive hours since the change (16 days) and the 45 elsewhere (10 days), using any hours held in each window.

| Rule | Exact, Lahore (of 33) | Exact, other cities (of 45) | Hours that separate it from PM only (Lahore, other) | Rival exact on those |
| --- | --- | --- | --- | --- |
| PM only | 33 | 45 | | |
| Gases averaged over 8 h, PM hourly | 25 | 22 | 8, 23 | 0 |
| Gases averaged over 24 h, PM hourly | 25 | 30 | 8, 15 | 0 |
| All pollutants averaged over 8 h | 1 | 0 | 32, 45 | 0 |
| All pollutants averaged over 24 h | 0 | 0 | 33, 45 | 0 |
| Leading gas reading suppressed | 33 | 44 | 0, 1 | 0 |
| All gas readings suppressed | 33 | 45 | none | cannot be separated |

The PM-only rule is exact on every hour that separates it from a rival. This does not exclude averaging or suppression. Where a rival is also exact, its averaged gas fell below the particulate sub-index and the two give the same number. The averages are built from an incomplete archive: requiring 75% of each window leaves only 2 decisive hours for 8 h and none for 24 h. Over all hours since the change with such windows, the gas-only 8 h rival differs on 3 (wrong on all), and the gas-only 24 h rival on none. Ignoring gases and suppressing every gas reading before the index is formed give the same output whenever particulates are reported, although the gas concentrations are still published. We therefore describe what the published value follows, not why.

![Figure 2](figures/fig2_gas_rule.png)

*Figure 2.* Decisive Lahore station-hours, where a gas sub-index exceeds the particulate one on the published table: published AQI minus the gas sub-index (0 = the gas set the index). Filled circles: the portal’s own label names a gas (132). Open triangles: it names PM2.5 or PM10 (33). Dotted line: 12 Nov 2026.

**(d) The band names changed while the boundaries stayed.** EPA Punjab’s report of 24 Dec 2021 labels the same seven numeric bands “Very Good” to “severe”. By the 2022 annual report each label had moved one band stricter: an AQI of 120 was “satisfactory” in 2021 and is “Moderate” now.

### 5.3 The city figure is the rounded mean of station values

On the 526 complete Lahore hours, the rounded-half-up mean of the published station AQIs reproduces the published city AQI in every hour (Wilson 95% interval 99.27% to 100%). No parameter is fitted, so this is a point hypothesis, not a model tuned to the data. Every one of the 66 days is exact, so a day bootstrap returns 100% and adds no information. Only one of these hours, a tie that rounds up, separates half-up from half-even rounding (Figure 3b). The other cities give the stronger test: 658 of their 1,698 multi-station hours have a mean ending in .5, on 338 of which the two roundings differ. The portal published the half-up value in 333, the half-even value in none, and neither in 5.

| Candidate city rule (526 complete hours) | Exact | Mean abs. error | Largest error |
| --- | --- | --- | --- |
| Mean of station AQIs, rounded half up | 526 (100%) | 0.00 | 0 |
| Mean of station AQIs, rounded half to even | 525 (99.8%) | 0.002 | 1 |
| AQI of the mean concentration | 21 (4.0%) | 16.0 | 92 |
| Median station AQI | 14 (2.7%) | 16.4 | 78 |
| Highest station AQI | 0 | 114.0 | 320 |
| Lowest station AQI | 0 | 94.4 | 270 |

A filtering artefact would not explain this, because accuracy falls in order as our station set becomes less complete: 100% on 341 hours where the portal’s stated count matches ours and on 185 where it states none and we hold all 11; 41% (7 of 17) one station short; 11% (1 of 9) two or more short; and 6% (6 of 107) where we hold fewer than the count the portal states (Figure 3a). The same rule holds outside Lahore, using first-read station values: 1,674 of 1,698 multi-station city-hours in 19 cities are exact (98.59%; day-clustered 97.1 to 99.7 over 14 days, city-clustered 96.9 to 99.7). The 1,614 single-station hours are a weak test, since the mean of one value is that value, and 1,610 of them are exact. These figures include one correction made after seeing the data, which we report: Chakwal’s 48 misses vanish (105 of 105 Chakwal hours exact) once a station that the portal added on 19 December, then absent from our registry, was assigned to Chakwal. Our collector’s log of the portal names it “DC Office Chakwal”, city Chakwal, 0.6 km from the city point (the next city is 41 km away). It is now in the registry, but the city rule’s agreement for it rests partly on the hours that prompted the correction (40 of 40 when it was made on 24 December). Without it, 1,626 of the 1,698 multi-station hours are exact (95.76%). Of the remaining 28 misses (single- and multi-station), 13 fall in one six-hour window on 17 December, in three cities. The portal’s daily calendar figure is the same rule one level up: the rounded mean of the day’s 24 hourly city values, 62 of 63 Lahore days, read once on 11 December. The calendar endpoint has since refused requests from outside the portal’s own pages, and the archive holds no calendar rows, so this figure is not regenerated.

![Figure 3](figures/fig3_city_index.png)

*Figure 3.* (a) Share of Lahore city-hours that the rounded mean of station AQIs reproduces, by how complete our station set is. (b) Six candidate rules on the 526 complete hours. Whiskers: Wilson 95% intervals.

### 5.4 The cap reaches the headline

Because the city figure averages values already truncated at 500, a station’s excess above 500 is lost from the headline. From 3 November, when the top band opened, the rule is exact on all 317 complete Lahore hours, and in 141 of them (44.5%; day-clustered 35.4 to 52.8, 51 days) at least one station was published at 500. With the capped stations’ estimated values put back, the city figure would be higher by a median of 17 points (upper quartile 38, 90th percentile 64, maximum 113). It would be at least 10 points higher in 93 hours, at least 50 higher in 25, and in a higher band in 27. In 6 of the 141 hours a capped station is past the plausibility bound, its estimate is refused, and it counts at 500. All these figures rest on continuing the top band above 500, which cannot be tested on the portal. Before 3 November the old saturation worked the other way as well, publishing 500 for stations at 401 to 499 and so raising some city values.

### 5.5 Published city values change after the first read

Of 1,660 Lahore city-hours, 244 changed between reads. In 99 the value later returned to its first reading; in 145 (8.7%; day-clustered 6.3 to 12.0, 70 days) the final value differs from the first published one: 89 up and 56 down, median change 6 points, 45 by 10 or more, at most 69, and 11 that change band (Figure 4a). Lahore station values were never revised. The station mean explains the revisions. Where we hold all 11 stations, it reproduces the city value of the same read in 500 of 500 hours. Where we hold 10, it reproduces the first-published value in 73 of 107 hours but the final value in only 38 (Figure 4b). This is consistent with a portal that publishes the mean of the stations reported so far and revises it when late stations arrive, without marking the first value as provisional; 34 of the 107 ten-station hours are not explained this way. “First published” in this section means the first value our collector read; the portal may have shown another value before that. Since the archive does not read every hour, changes can also be missed.

![Figure 4](figures/fig4_revisions.png)

*Figure 4.* (a) Final minus first-published Lahore city AQI for the 145 hours revised after publication. (b) Share of hours where the rounded mean of first-read station AQIs equals the first-published, same-read and final city value, with 11 and with 10 stations held. Whiskers: Wilson 95% intervals.

### 5.6 The same concentration on two tables

For the same hourly PM2.5, the US EPA’s 2024 table gives a higher index in 99.3% of 4,269 PM2.5-set Lahore station-hours, by a median of 24 points (10th to 90th percentile 12 to 74). Of the 673 hours the portal labelled “Moderate” or better, 327 (48.6%) would be “Unhealthy” or worse on the US 2024 table. At 60 µg/m³ the portal’s current table gives 132 (“Moderate”) where the US table gives 154 (“Unhealthy”). Different scales are a legitimate national choice; the point is that the public is not told which scale, or which version, it is reading.

## 6. Discussion

**The index is consistent; its documentation is not.** A function recovered to the last point over two months and 40 further cities is applied consistently, which is the precondition for trust. What fails is everything around it. The one published table is two breakpoints out of date. The governing order names an averaging period the portal does not use. The support page describes a combination rule the portal stopped applying in November. We found no announcement of the three changes to the arithmetic, and only a continuous archive made them visible: a visitor to the portal sees only that a number moved.

**The changes to the arithmetic lower the index for some concentrations.** The two moved PM2.5 edges each lower the index for a range of concentrations, by up to 7 points for the second. The gas rule lowers it in evening hours when traffic gases out-read dust, by up to 69 points against the agency’s own table. Averaging capped station values hides how far above 500 a city’s worst stations are. Opening the top band on 3 November also lowered the published values of those hours, from 500 to 401 to 499, but it added information: stations above 400 are no longer all shown as 500. Not every change went one way: the 2022 relabelling made the band names stricter, and the old saturation at 400 raised some values. We do not infer intent. Each change may have a technical reason, such as an instrument issue or a new policy. The point is that the reason, the date and the effect were not published, and the band drives the advice.

**Revisions without a flag.** Publishing a provisional mean and correcting it is reasonable practice. Doing so without marking the first value as provisional means that a screenshot, a news report or an archived value can disagree with the portal later, with no way to tell which is right. Two lines on the page would fix it: “provisional, n of N stations reported” and “revised at hh:mm”.

**What we recommend.** These follow from the findings and from documented practice elsewhere ([US EPA 2026](https://document.airnow.gov/technical-assistance-document-for-the-reporting-of-daily-air-quailty.pdf); [WHO Regional Office for Europe 2026](https://www.who.int/publications/i/item/9789289062701)):

1. Publish the operating breakpoint table, averaging period, rounding rule and combination rule, with a version number and effective date, and a change log.
2. State on the page how the city figure is formed, how many stations it averages, and whether the value is provisional or revised.
3. Report values above 500, or at least the station concentrations behind a 500, as the agency’s own 2022 table (“401–500+”) and its 2024 reports did.
4. Either restore gases to the index or amend the support page and the order to match the practice.
5. Keep a public archive of published values, so that independent checks like this one do not depend on outside collectors.

**Generality.** The method needs no access beyond the public page: an hourly archive with every read kept in version control; a reconstruction scored on hours that can tell rival rules apart; a cross-check against the source’s own metadata; and a hold-out recorded after the rule is written down. It applies to any index whose inputs and outputs are both published, though we have shown it on one portal only.

## 7. Limitations

- **Coverage.** The archive holds 39.7% of calendar hours for Lahore stations, and nights are under-sampled. Rates are over the hours held; any hour-of-day statistic is biased toward evenings.
- **Short series outside Lahore.** The network results rest on 14 days (11 to 25 Dec). One registry correction was made after seeing the data (Section 5.3), and we report the rate with and without it.
- **The cap.** Hours published at 500 (9.3% of Lahore station-hours) can be checked only as 500 or below, not for the value behind the cap. Above 500 the estimates continue a band that is validated only up to 500, so the size of the cap effect is an extrapolation.
- **Timing of changes.** A change is seen only at the next read. The gas-rule change is bracketed within 49 hours. The 3 November changes fit a two-hour window only if the edge move and the opening of the top band happened together; separately they are bracketed within 47 and 9 hours.
- **Causes.** We observe what the published output does, not why. Averaging of gases is rejected only as approximated from an incomplete archive, and suppression of all gas readings cannot be told apart from a rule that ignores them (Section 5.2c). An instrument or software change could produce either; only the agency can say.
- **Few decisive hours since the change.** Winter particulates usually out-read gases, so 33 decisive hours since 12 November test the gas rule, six of them in the hold-out. The portal’s own label agrees on all 33, which is the stronger evidence.
- **Rounding.** The exact rate depends on rounding concentrations in binary floating point (Section 5.1).
- **One agency.** We have applied the method to one portal. Its generality is argued, not yet shown.
- **In-sample choices.** Several bands, both dated rules and the rounding were chosen on the Lahore archive, so the 99.78% is partly in-sample. The dates of the changes were also found from the data, so before-and-after counts describe a change rather than test it. The hold-out (1,346 hours, 6 decisive) and the 40 other cities (6,524 hours, 45 decisive) are the tests.
- **Weak tests in single-station cities.** Half of the network city-hours come from cities with one station, where the city value equals the station value. We lead with the multi-station hours for that reason.

## 8. Statements

**Code availability.** All numbers come from scripts in the project repository: `airlume/aqi.py` (the function), `scripts/w1_rescore_2026_12_10.py`, `scripts/portal_reconstruction_2026_12_11.py`, `scripts/portal_revisions_2026_12_17.py`, `scripts/paper1_numbers_2026_12_24.py` and `scripts/paper1_robustness_2026_12_24.py`. `scripts/paper1_rerun_2026_12_25.py` runs them all on one data cut (commit bc998b50, hourly data to 25 Dec 03:00 PKT), adds the figures for coverage, the agency’s daily reports, decimal rounding, the averaging windows and the timing of the changes, and writes `data/eval/paper1_*_2026-12-25.json`. `scripts/paper1_figures_2026_12_25.py` draws Figures 1 to 4. One result is not regenerated by any script: the daily calendar comparison (read on 11 Dec; see docs/HISTORY.md). \[Repository URL or DOI after release.\]

**Data availability.** The archive of EPA Punjab’s public output is held in a public version-controlled repository \[repository URL; team to confirm it stays public\]. On 24 December 2026 we asked EPA Punjab for permission to keep it public and undertook to make it private if it refuses; no reply has been received yet. The collector code lets anyone start a new archive, but past reads cannot be recovered from the portal.

**Right of reply.** On 24 December 2026 at 17:38 PKT we sent EPA Punjab (support@aqi.punjab.gov.pk), with our supervisor in copy, a summary of the findings, with the counts as they stood then (archive to 24 December 11:00 PKT), and asked it to confirm or correct them, to give the dates of the changes, and to say whether it wishes to see the paper before publication. \[Record the reply, or the date by which none was received.\]

**Ethics and terms of use.** No personal data were collected. The data are public agency output, read about once an hour. \[State the portal’s terms of use, if any, and UMT’s advice on redistribution.\]

**Use of AI.** An AI assistant (Claude, Anthropic) helped write the analysis code and draft this text from the project’s verified records. The authors checked every number against the scripts’ outputs and are responsible for the content. \[Confirm wording against UMT’s and the venue’s policy.\]

**Author contributions.** \[To be agreed by all authors.\]

**Competing interests.** None. **Funding.** None.

## References

**Research literature.** Entries marked † were checked only through text extracted by an AI tool, an abstract or an earlier version; an author should read each before submission. What was read is logged in docs/research/reading-2026-12-25.md.

- Andrews SQ (2008). Inconsistencies in air quality metrics: ‘Blue Sky’ days and PM10 concentrations in Beijing. *Environmental Research Letters* 3, 034009. [doi:10.1088/1748-9326/3/3/034009](https://doi.org/10.1088/1748-9326/3/3/034009) †
- Bandy J (2021). Problematic machine behavior: a systematic literature review of algorithm audits. *Proceedings of the ACM on Human-Computer Interaction* (CSCW). [doi:10.1145/3449148](https://doi.org/10.1145/3449148) (arXiv:2102.04256, read in part)
- Berg F, Fabisik K, Sautner Z (2020). Is history repeating itself? The (un)predictable past of ESG ratings. ECGI Finance Working Paper 708/2020. [Page](https://www.ecgi.global/publications/working-papers/is-history-repeating-itself-the-unpredictable-past-of-esg-ratings) † (abstract and authors’ summary only)
- Chen Y, Jin GZ, Kumar N, Shi G (2012). Gaming in air pollution data? Lessons from China. *B.E. Journal of Economic Analysis & Policy* 13(3). [doi:10.1515/1935-1682.3227](https://doi.org/10.1515/1935-1682.3227) †
- Croushore D, Stark T (2000). A funny thing happened on the way to the data bank: a real-time data set for macroeconomists. *Federal Reserve Bank of Philadelphia Business Review*, September/October, 15–27. [PDF](https://facultystaff.richmond.edu/~dcrousho/docs/brso00dc.pdf) †
- Diakopoulos N (2014). *Algorithmic accountability reporting: on the investigation of black boxes*. Tow Center for Digital Journalism, Columbia University. [PDF](https://core.ac.uk/download/161457012.pdf) †
- Ghanem D, Zhang J (2014). ‘Effortless perfection:’ Do Chinese cities manipulate air pollution data? *Journal of Environmental Economics and Management* 68(2), 203–225. [doi:10.1016/j.jeem.2014.05.003](https://doi.org/10.1016/j.jeem.2014.05.003) † (conference version and journal abstract)
- Greenstone M, He G, Jia R, Liu T (2022). Can technology solve the principal-agent problem? Evidence from China’s war on air pollution. *American Economic Review: Insights* 4(1), 54–70. [doi:10.1257/aeri.20200373](https://doi.org/10.1257/aeri.20200373) † (working paper version)
- Kanchan, Gorai AK, Goyal P (2015). A review on air quality indexing system. *Asian Journal of Atmospheric Environment* 9(2), 101–113. [doi:10.5572/ajae.2015.9.2.101](https://doi.org/10.5572/ajae.2015.9.2.101) †
- Munawar S, Hamid M, Khan MS, Ahmed A, Hameed N (2017). Health monitoring considering air quality index prediction using neuro fuzzy inference model: a case study of Lahore, Pakistan. *Journal of Basic and Applied Sciences* 13, 123–132. [doi:10.6000/1927-5129.2017.13.21](https://doi.org/10.6000/1927-5129.2017.13.21) †
- Sharma G, Parmar PD, Nema AK, Gargava P, Kota SH (2026). Systematic exposure bias in city-level air quality reporting revealed by 38 years of Indian observations. *Scientific Reports*. [doi:10.1038/s41598-026-40057-w](https://doi.org/10.1038/s41598-026-40057-w)
- Zou EY (2021). Unwatched pollution: the effect of intermittent monitoring on air quality. *American Economic Review* 111(7), 2101–2126. [doi:10.1257/aer.20181346](https://doi.org/10.1257/aer.20181346) † (January 2021 version)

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

## Appendix A. The recovered tables

Concentrations in µg/m³ (CO in mg/m³). SO2 and CO bands are taken from Annexure IV; the others were fitted from the portal’s output. PM2.5 and PM10 above the last band give 500; a gas above its last band gives no sub-index.

| AQI | PM2.5 (from 3 Nov 2026) | PM2.5 (before 3 Nov 2026) | PM10 | O3 | NO2 | SO2 | CO (mg/m³) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0–50 | 0–15 | 0–15 | 0–75 | 0–65 | 0–40 | 0–60 | 0–2.5 |
| 51–100 | 15.1–35 | 15.1–35 | 75.1–150 | 65.1–130 | 40.1–80 | 60.1–120 | 2.6–5 |
| 101–150 | 35.1–75 | 35.1–70 | 150.1–250 | 130.1–195 | 80.1–130 | 120.1–220 | 5.1–7.5 |
| 151–200 | 75.1–150 | 70.1–150 | 250.1–350 | 195.1–260 | 130.1–180 | 220.1–320 | 7.6–10 |
| 201–300 | 150.1–250 | 150.1–250 | 350.1–450 | not recovered | not recovered | 320.1–800 | 10.1–25 |
| 301–400 | 250.1–350 | 250.1–350 | 450.1–550 | not recovered | not recovered | 800.1–1600 | 25.1–40 |
| 401–500 | 350.1–450 | 350.1–450 | 550.1–650 | not recovered | not recovered | not recovered | not recovered |

Rules, in order: round each concentration to one decimal; find its band (a value in the 0.1 gap between bands takes the lower index of the band above); interpolate linearly and round to a whole number; before 3 Nov 2026 06:00 UTC publish 500 for any value above 400; before 11 Nov 2026 19:00 UTC take the highest of all sub-indices, and from then the higher of PM2.5 and PM10 whenever either is reported. The city value is the mean of station values, rounded half up.

## Before submission

The first version of these counts (archive to 24 Dec 11:00 PKT) was re-derived on 24 Dec by an independent check with its own code, which found one wrong city count and several overstated statements, since corrected; a second round added two strict reviews. On 25 Dec every script was re-run on the later cut (commit bc998b50) and the numbers above are from that run; the independent check has not been repeated on it. What still stands between this draft and a submission:

- [x] Email sent to EPA Punjab, 24 Dec 2026, Dr Rimsha in copy. The email sets out the findings.
- [ ] Record any answer in Section 8; send a reminder about 14 January 2027.
- [x] Rival explanations of the gas rule scored on every decisive hour after 12 November (Section 5.2c). Averaging is rejected only on partial windows; suppression of all gas readings cannot be separated, so ask EPA Punjab.
- [x] Day-clustered intervals for the headline shares, the hours published at 500 scored, and the .5 ties counted.
- [x] Figure script in the repository (`scripts/paper1_figures_2026_12_25.py`); commit it with the figures.
- [ ] Read the entries marked † (UMT library for the journal versions of Ghanem and Zhang, Greenstone et al. and Zou). Check the cells of Munawar et al. Table 3 by eye. Get Plaia and Ruggieri (2011) from the library and cite it if it supports Section 2. Download and read the WHO report PDF.
- [x] Short paragraph on algorithm audits and data vintages added to Section 2 (25 Dec).
- [ ] Search Scopus, Web of Science and Google Scholar for prior reconstructions of an official AQI, and list the queries in the supplement.
- [ ] Archive dated copies of the portal’s support page, Annexure IV (p. 133) and Order 355.
- [ ] Open the 2023 and 2024 State of Environment reports’ annexes page by page, to confirm the table was not republished.
- [x] Station NET-036 added to the network registry.
- [x] All the paper’s scripts re-run on one data cut (bc998b50) and every number refreshed, 25 Dec. If the cut moves again, change `CUT` in `scripts/paper1_rerun_2026_12_25.py` and re-check the text.
- [ ] Choose the venue with Dr Rimsha. *Environmental Data Science* (Cambridge, offers a publication-fee waiver to authors without funding; no page we read names Pakistan) fits best; *Data & Policy* is the governance-framed alternative. Fit length, abstract limit and format to it.
- [ ] Agree author order, contributions and the AI-use statement under UMT’s policy.
- [ ] Write the supplement: search queries, the fitted band edges by era, the Annexure IV transcription, and the list of decisive hours.
- [ ] After EPA’s answer, post a preprint (EarthArXiv) to date the work.
