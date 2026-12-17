# Email 2 — Punjab EPA follow-up (drafted 11 Dec 2026; NOT SENT)

Send from the UMT address, with Dr Rimsha Anam in Cc. Fill the two bracketed items
first. Keep it to this length: it asks four things, and the agency should be able to
answer the first two in one line each.

Why this email exists now:

- **Scope changed on 11 Dec 2026.** The October request (Email 1) asked to read the Lahore
  station table and the district ranking. The collector now also reads every other station
  on the portal's home page, once an hour. The agency should hear that from us.
- **Three open items depend on the agency:** republishing the hourly archive (the
  repository is public), access to the daily calendar data (the endpoint refuses requests
  from outside the portal's pages, and we will not work around that), and the method.
- **Right of reply.** The report and a planned paper say the portal's AQI no longer follows
  the method its own support page states. That should be put to the agency, with the dates,
  before it is published anywhere.

---

**To:** support@aqi.punjab.gov.pk
**Cc:** ddisepa@punjab.gov.pk; [Dr Rimsha Anam's UMT email]
**Subject:** Follow-up: Airlume student project (UMT) — data use, and three questions about the published AQI

Dear Sir/Madam,

I wrote in October about Airlume, a free, non-commercial student project at the University
of Management and Technology, Lahore (supervisor: Dr Rimsha Anam, in copy), which shows the
readings published on aqi.punjab.gov.pk on a map of Lahore. [Thank you for your reply of
4 November.] I am writing with one update and four requests.

**Update.** Since 11 December the project reads the station readings shown on the
portal's home page for all stations in Punjab, not only Lahore, once an hour, with an
identified user agent. If you would prefer we did not, please say so and we will stop at
once.

**1. Keeping and sharing the hourly archive.** Our hourly copy of the published values
is stored in a public code repository so that the results can be checked. May we keep it
public, with the attribution "Source: Environmental Protection Agency, Punjab
(aqi.punjab.gov.pk)"? If not, we will make the repository private.

**2. Daily AQI history.** The portal's AQI calendar shows a daily value for each district.
We would like to use that daily history, from October 2025, for all districts. Is there a
file or feed we may use, or could it be shared with us? We have not collected it
automatically, because the calendar's data service does not accept requests from outside
the portal's own pages.

**3. How the AQI is calculated.** The portal's support page says the AQI is the highest of
the sub-indices for PM2.5, PM10, O3, NO2, SO2 and CO. In the published values we see three
changes we would like to describe correctly:

- from about 3 November 2026, PM2.5 of 75 µg/m³ (previously 70) corresponds to AQI 150;
- from about 12 November 2026, when PM2.5 or PM10 is reported, the station AQI appears to
  be based on particulate matter alone, and gases are counted only when PM is missing;
- the city AQI appears to be the average of the station AQIs, and the daily AQI the
  average of the hourly city values.

Could you confirm whether these describe the current method, and the dates the changes
took effect? If any of them is wrong, we would be glad to correct it.

**4. Values above 500.** When the AQI reaches 500, is a higher value calculated internally,
or is 500 the stored value?

We will describe the portal accurately and will share our write-up with you before any
publication if you would like to see it.

Thank you for your time and for publishing these readings.

Aftab Ahmad
BS Data Science, UMT Lahore
[UMT email] · [phone]

---

## Notes for Aftab (not part of the email)

- **Do not attach findings, figures or the word "contradiction".** The email states what we
  observe as questions. The agency owes us nothing; a courteous factual question is the
  most likely to get an answer, and an answer on dates is worth more to Paper 1 than any
  amount of inference.
- **Whatever comes back, record it verbatim** with date and sender in `docs/HISTORY.md`.
  A confirmation strengthens the paper; a correction must change it; silence after a
  reasonable interval is itself reportable ("the agency was asked on [date] and did not
  reply").
- **If they ask us to stop**, stop the network step first (`collect_push.bat` step 1b),
  then raise it with Dr Rimsha. Do not wait for a second message.
- Item 2 is the honest route to the calendar data. Do not use a workaround if they decline.
