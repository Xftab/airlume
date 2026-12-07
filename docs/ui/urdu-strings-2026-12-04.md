# Urdu interface strings

**Written 4 December 2026. Source of truth: `airlume/app/labels.py` (`CATALOGUE`).**

> **These translations have not been reviewed by a native speaker.** They were drafted by
> someone who is not a native Urdu speaker. Nothing here should be shown on a public page,
> demonstrated to the panel as finished, or put in the report as a completed deliverable
> until a native Urdu reader has gone through it. The strings most likely to be wrong are
> listed in "Strings that need a native check" below, and the per-key tables carry a
> confidence column.
>
> Who should check it, before the defence: a native Urdu speaker on the team (Kiran Saif,
> Tehreem Fatima) for every string; Dr Rimsha Anam for the health-advisory and
> government-action wording, because those paraphrase policy documents; and ideally one
> person who reads Urdu air-quality coverage in the Lahore press, to settle the band names
> and the word for "skill".

## What this covers

341 keys. Every piece of fixed interface text a visitor sees on the Streamlit
page: section headings, metric labels, button and toggle labels and their help text, tab
names, placeholders, the example questions, the explanatory captions, and the standard
refusal and empty-state messages.

Out of scope, deliberately:

* **The answer sentences.** They are composed by code from numbers in `airlume/nl/answer.py`
  (design rule 2). Translating the fixed labels does not translate the answer; an Urdu answer
  sentence needs its own code-side composer, which is a separate piece of work and should be
  quoted as such. Until then the interface can be Urdu while the answer sentence is English.
* **Data values** - station names, city names, source names - which stay as published.
* **The question router**, which reads English and Roman Urdu. The interface being Urdu does
  not mean an Urdu-script question will be understood. See `example_4` below.

## Confidence

| confidence | keys | meaning |
| --- | --- | --- |
| high | 267 | short, ordinary label; I expect this to be right or near enough to fix in a word |
| medium | 33 | long prose, or a term I had to choose between options; the meaning should be right, the register may be off |
| low | 28 | I am not confident; see the note |
| n/a | 13 | deliberately left in Latin script, so there is nothing to review but the decision |

Counted by a rule, not by feel: everything in the two risk lists below is low or medium, and
any English string over 150 characters is medium at best, because a long technical sentence is
where a non-native draft goes wrong quietly.

## Terms left in English or Latin script

Kept as they are, because this is how Pakistani readers of Urdu air-quality coverage already
read them, and inventing an Urdu coinage nobody uses would be worse than a loan word:

| term | why it stays |
| --- | --- |
| AQI | Read as "AQI" in Urdu speech and written in Latin on the Punjab portal, on news tickers and in WhatsApp forwards. An Urdu coinage (ہوا کے معیار کا اشاریہ) is a definition, not a name. The old draft's اے کیو آئی spells out the letters; see the note on `now`. |
| PM2.5, PM10 | Chemical shorthand with a subscript-style number. No Urdu form is in use. |
| CO, SO2, NO2, O3 | Same, and they are table column headers where space is tight. |
| ug/m3 inside `caption_dq_thresholds` | A symbol in a dense threshold sentence. The unit is spelled out in Urdu where there is room (`unit_ug_m3`, `unit_mg_m3`). |
| PKT | Time-zone abbreviation; it appears next to a clock time. |
| EPA, EPD, CAMS, Open-Meteo, WorldPop, OpenStreetMap, CARTO, WASA, LDA, UMT, DS494 / CC425 | Organisation, dataset and course names. A reader looking any of these up needs the Latin name. "Environmental Protection Agency, Punjab" is translated once, as محکمہ تحفظ ماحول پنجاب, where it is a source line rather than a label. |
| Airlume | Product name. |
| 3D | Written 3D in Urdu technology writing. |
| #, % | Symbols. |

The keys whose entire value is one of these are listed in `INTENTIONALLY_UNTRANSLATED` in
`labels.py`, so `same_as_english("ur")` does not report them as untranslated, and the test
suite checks that list is honest (each such key really is identical in both languages).

## Numerals: ASCII digits (0-9)

Every number in the Urdu strings uses Western/ASCII digits, not Urdu-Indic digits (۰۱۲۳۴۵۶۷۸۹).

Why:

1. **The app's own numbers are ASCII.** AQI values, counts, percentages and timestamps are
   formatted by Python and pandas and are printed as `172`, `84%`, `14:00`. A label with
   Urdu-Indic digits would sit in the same sentence as an ASCII number - "۵ کلومیٹر" next to
   "5.2 km" - which looks like a bug.
2. **Pakistani digital Urdu already uses ASCII digits.** Urdu news sites, the Punjab portal,
   mobile interfaces and number plates all use them; Urdu-Indic digits survive mainly in print
   mastheads and some books.
3. **The thresholds are published numbers.** The band table (0-50, 151-200, 401-500) is quoted
   from the EPA, and the quoted form is the one a reader can check.

If the panel wants Urdu-Indic digits, that is not a change to this file alone: the
code-written numbers in `nl/answer.py`, the chart axes and the dataframes would all have to be
converted, and the sorting and the CSV export would need care. Say so rather than converting
the labels and leaving the numbers mixed.

A test pins this: no Urdu value may contain a Urdu-Indic digit, and the numbers in the English
and the Urdu of each key must match, so a translation cannot quietly drop a threshold.

## Direction, and mixed Latin inside Urdu

`direction(lang)` returns `"rtl"` for Urdu and `"ltr"` for everything else, from the same
`RTL` set `t()` uses. It only reports the direction - it does not style anything, because the
stylesheet and the page belong to another module.

Two things the app owner has to do when wiring this up, which the label table cannot do:

* set `dir="rtl"` (and a font with Urdu coverage - Noto Nastaliq Urdu or Jameel Noori
  Nastaliq) on the containers that hold Urdu text;
* isolate the Latin runs. Strings like `AQI 250`, `ug/m3` and `15 اکتوبر` mix a left-to-right
  run into a right-to-left sentence. Without `unicode-bidi: isolate` on the span, or Unicode
  isolates (U+2068 / U+2069) around the Latin, the browser can place the number on the wrong
  side at a line break. This is the single most likely visual bug in a bilingual build.

Also: do not upper-case or letter-space Urdu. The English kickers are upper-cased ("ANSWER ·
ESTIMATED, NO STATION IN SHAHDARA"); Urdu has no case, and letter-spacing breaks the joining
of Urdu letters. `kicker_answer` and `kicker_estimated_no_station` are stored in normal form.

## One deviation from "the English exactly as it appears today"

Markdown markers were stripped. The app writes several of these strings inside `**bold**` -
the pseudo-headings (`head_cities_ranked`, `head_stations_worst_best`, `head_scorecard`,
`head_lowest_window`, `head_next_five`, `head_people_not_ground`, `head_station_uptime`,
`head_flags`, `head_suggested_next_station`, `head_same_five_by_area`, `split_this_window`,
`split_compared_with`, `adv_health_advisory` and the other `adv_*` run-in headings), the
emphasised figures (`estimate_range`, `estimate_worked_out`, `caption_sites_together`,
`sentence_vs_yesterday`) and the emphasised limits (`caption_wind`,
`caption_priority_method`, `caption_graded_sources`, `caption_scenario_intro`,
`caption_scenario_method`, `caption_greedy_population`, `caption_area_five`). The catalogue
holds the words; the app keeps the `**` around `t(...)`.

Why: emphasis would not fall on the same words in Urdu, and a `**` sitting on the boundary
between an Urdu run and a Latin run is a rendering bug waiting to happen. A test pins it - no
value in either language may contain `**`. The words themselves are unchanged, so the English
page reads the same once the app supplies the formatting.

Eight of the original C4 keys (`now`, `trends`, `stations`, `near_me`, `updated`,
`not_reporting`, `no_monitor`, `vulnerable`) are not on the page yet; they were in the table
before and are kept, not renamed. `advice_what_to_do` and `advice_what_to_do_near` come from
`airlume/app/ui.py`, not from the page source.

## Helpers, so a gap is visible rather than silent

| helper | what it answers |
| --- | --- |
| `t(key, lang)` | The label. Falls back language -> English -> the key, and never raises. |
| `direction(lang)` | `"rtl"` for Urdu, `"ltr"` otherwise. |
| `missing(lang)` | Keys with no text at all in that language (absent, empty or whitespace). An unknown language returns every key. |
| `same_as_english(lang)` | Keys whose text is still the English string and is not on the deliberate list - the failure mode where a copied string looks finished on the page. |
| `report(lang)` | All of the above plus totals and `reviewed_by_native_speaker: False`. |

`report("ur")` today: 341 keys, 341 with Urdu text, 0 missing, 0 left
as English, `reviewed_by_native_speaker: False`. "Translated" here means "has Urdu text", not
"has correct Urdu text" - the flag is what carries the second question.

## Band names

The seven Punjab EPA band names are keyed by the band label itself, so
`t(band_for(aqi).label, lang)` works straight from `airlume.aqi.PUNJAB_BANDS`. A test walks
`PUNJAB_BANDS` and checks each label has a key, round-trips in English, differs in Urdu, and
that the seven Urdu names are distinct - two bands sharing an Urdu word would be worse than no
translation.

| band | Urdu | note |
| --- | --- | --- |
| Good | اچھا | straightforward |
| Satisfactory | تسلی بخش | قابلِ اطمینان is the alternative; pick one |
| Moderate | معتدل | sounds pleasant; درمیانہ may be truer to 101-150 |
| Unhealthy for sensitive groups | حساس افراد کے لیے غیر صحت بخش | long for a chart legend; a shorter form may be needed |
| Unhealthy | غیر صحت بخش | straightforward |
| Very unhealthy | بہت غیر صحت بخش | straightforward |
| Hazardous | خطرناک | straightforward |

The severity labels of the priority table (Critical, High, Elevated, Moderate, Low, Unknown)
are separate keys (`severity_*`), because "Moderate" there means a score of 15-29, not AQI
101-150. A test holds those two apart.

## Strings that need a native check

Ordered roughly by how likely they are to be wrong or to cause a problem.

| key | what might be wrong |
| --- | --- |
| `stations` | The old draft said شہر وار (city-wise) for a table of towns inside one city; changed to علاقہ وار (area-wise). Confirm which word Lahore readers expect for the portal's "Town-wise" page. |
| `now` | The old draft spelled AQI out as اے کیو آئی. Changed to Latin AQI for consistency with every other string and with the number printed next to it. A native reader may prefer the spelled-out form because it can be read aloud. |
| `Moderate` | معتدل means mild or temperate, which sounds pleasant; AQI 101-150 is not. Urdu press in Lahore often writes درمیانہ. Settle this against whatever the EPA publishes in Urdu, if anything. |
| `Satisfactory` | تسلی بخش is understandable; قابلِ اطمینان is also used. Needs one choice, used everywhere. |
| `severity_critical` | نازک carries a medical sense (a patient in critical condition). انتہائی سنگین may read better for a station. |
| `severity_elevated` | English distinguishes High from Elevated. بلند against زیادہ may not read as an ordered pair; a native speaker should pick two words whose order is obvious. |
| `severity_high` | See severity_elevated: the pair must read as an order, not as synonyms. |
| `col_bias` | Statistical bias. جھکاؤ means lean or tilt; تعصب means prejudice and is wrong here. Leaving "bias" in Latin is a defensible third option. |
| `col_skill_vs_yesterday` | Forecast skill has no settled Urdu term. اسکل is a transliteration; مہارت reads as human skill. Same problem in col_skill_vs_last_value, caption_scorecard_intro and caption_baselines. |
| `col_skill_vs_last_value` | See col_skill_vs_yesterday. |
| `caption_scorecard_intro` | Contains اسکل (skill) and the division sign; the whole sentence is statistical register and is the most likely place for a clumsy phrase. |
| `caption_baselines` | Carries the two baseline names in quotation marks; the Urdu quotes (”…“) and the English single quotes in the original do not match. |
| `word_give_or_take` | کم و بیش is idiomatic for "more or less". For an error bar a native speaker may prefer تقریباً or an explicit ± فرق. col_give_or_take (کمی بیشی) has the same doubt. |
| `col_give_or_take` | See word_give_or_take. This one is a narrow table column, so it must also be short. |
| `word_estimated` | تخمینی is the adjective; the app also uses "estimated" as a noun (تخمینہ). One key cannot serve both; the app may need two. |
| `metric_people_in_box` | "The Lahore box" is the bounding box of the analysis. لاہور کے مربع خطے is my coinage and will probably read as nonsense; something like لاہور کے تجزیاتی حدود میں is likelier. |
| `tab_city_blind` | "Where the city is blind" is a metaphor. شہر کہاں اندھا ہے is a literal rendering and may read oddly, or as careless about blindness. شہر میں پیمائش کہاں نہیں is plainer. |
| `form_heading` | ویو-انٹینٹ فارم transliterates an internal term no visitor knows. ماڈل کا بھرا ہوا فارم says what it is. |
| `example_4` | FUNCTIONAL RISK, not only wording: the router reads English and Roman Urdu. An Urdu-script example question may not route at all. Either keep the Roman Urdu string in the Urdu interface, or teach the router Urdu script first. |
| `ask_placeholder` | In the Urdu interface this tells an Urdu reader to type in English or Roman Urdu, which is honest but awkward. Reword once it is decided whether Urdu script is accepted. |
| `sentence_vs_yesterday` | The comparative words (word_worse_than, word_better_than, word_the_same_as) are slotted into this template. Urdu word order and the position of ہے mean the assembled sentence must be read aloud for all three words before it is trusted. |
| `word_worse_than` | Bare adjective; the ہے sits in sentence_vs_yesterday. Check the three together. |
| `word_better_than` | See word_worse_than. |
| `word_the_same_as` | برابر with ہے reads as "is equal"; for "the same as yesterday" a native speaker may want اُتنا ہی. |
| `label_overlap` | اوورلیپ is a transliteration. ایک دوسرے پر چڑھاؤ is Urdu but long for a slider label. |
| `caption_scenario_method` | Reads a formula aloud (pi x r squared x usable share). The Urdu keeps the Latin "pi" and the English word order of the formula; a native speaker should rewrite the arithmetic clause. |
| `caption_graded_sources` | Mixed decision: Punjab Smog Policy was translated, National Environmental Quality Standards was transliterated. Document titles are probably better left in English so a reader can find them. Settle it one way. |
| `tagline` | Long and clunky - two relative clauses. A native speaker will shorten it, and it is the first line a visitor reads. |

And these, less likely but worth a look:

| key | what might be wrong |
| --- | --- |
| `caption_wind` | تعلق ہے، سبب نہیں for "correlation, never cause". Probably باہمی تعلق; the distinction has to survive, it is a design claim. |
| `ok_no_flags` | اچھال for a spike; اچانک اضافہ is plainer. |
| `caption_dq_thresholds` | Also uses اچھال, and keeps ug/m3 in Latin while unit_ug_m3 spells the unit out in Urdu. Inconsistent on purpose (the threshold text is dense) - confirm it reads. |
| `metric_flags_raised` | نشانات reads as marks or signs; انتباہات (warnings) may be clearer for a quality flag. |
| `col_level` | درجہ is also used for col_band and col_band_cap. One word for both columns is probably fine, but check it is not read as a rank number; زمرہ is the alternative. |
| `col_band` | See col_level. |
| `col_band_cap` | See col_level. |
| `expander_areas` | تخمینہ is left as a trailing noun, mirroring the English "estimated" at the end. کا تخمینہ or an estimated-air phrasing may read better. |
| `kicker_estimated_no_station` | The app upper-cases this kicker in English. Urdu has no case, so the app must not apply letter-spacing or upper-casing tricks to the Urdu string - they break Urdu letter joining. |
| `caption_priority_method` | Longest string in the catalogue, with five numbers and the six severity labels inside it. Check that the severity words match the severity_* keys exactly. |
| `caption_area_five` | Six placeholders and a long chain of clauses; the Urdu sentence order moves some of them. Verify each number still lands where its sentence needs it. |
| `caption_greedy_population` | Licence names (CC BY 4.0, ODbL) and dataset names kept in Latin on purpose. |
| `col_hours_reported` | The English is the raw dataframe column name (with an underscore). Translating it changes the visible table header, which is the point, but the English side should probably be tidied first. |
| `col_hours_expected` | See col_hours_reported. |

## One more honest note on method

The long explanatory captions - the priority score formula, the coverage heuristic, the
forecast scorecard - are the project's careful hedged English, and hedging is exactly what a
non-native translator loses. I kept every hedge ("not a verdict on any neighbourhood",
"recommended for consideration, never an official siting plan", "no effectiveness is modelled
or implied") and translated it as literally as I could rather than writing something smoother
that claims more. Where that produced stiff Urdu, stiff was the deliberate choice. A native
reviewer should improve the register **without** softening any of those limits.

## The catalogue

English is exactly what the app shows today, so a key can be swapped in without changing the
English page. Placeholders are ``{like_this}``-named and must appear in both languages; a test enforces
that.

### original C4 keys

| key | English | Urdu | conf. |
| --- | --- | --- | --- |
| `now` | Current AQI | موجودہ AQI | low |
| `forecast` | Forecast | پیش گوئی | high |
| `trends` | Trends | رجحانات | high |
| `stations` | Town-wise | علاقہ وار | low |
| `map` | Map | نقشہ | high |
| `advisory` | Health advisory | صحت کی ہدایات | high |
| `near_me` | Near me | میرے قریب | high |
| `share` | Share | شیئر کریں | high |
| `reporting` | stations reporting | اسٹیشن رپورٹ کر رہے ہیں | high |
| `updated` | Last updated | آخری تازہ کاری | high |
| `not_reporting` | Not reporting | رپورٹ نہیں کر رہا | high |
| `no_monitor` | No monitoring station nearby | قریب کوئی مانیٹرنگ اسٹیشن نہیں | high |
| `Good` | Good | اچھا | high |
| `Satisfactory` | Satisfactory | تسلی بخش | low |
| `Moderate` | Moderate | معتدل | low |
| `Unhealthy for sensitive groups` | Unhealthy for sensitive groups | حساس افراد کے لیے غیر صحت بخش | high |
| `Unhealthy` | Unhealthy | غیر صحت بخش | high |
| `Very unhealthy` | Very unhealthy | بہت غیر صحت بخش | high |
| `Hazardous` | Hazardous | خطرناک | high |
| `general_public` | General public | عام لوگ | high |
| `vulnerable` | Vulnerable groups | کمزور افراد | high |

### domain vocabulary

| key | English | Urdu | conf. |
| --- | --- | --- | --- |
| `word_aqi` | AQI | AQI | n/a |
| `word_pm25` | PM2.5 | PM2.5 | n/a |
| `word_pm10` | PM10 | PM10 | n/a |
| `word_station` | station | اسٹیشن | high |
| `word_reading` | reading | ریڈنگ | high |
| `word_estimated` | estimated | تخمینی | low |
| `word_forecast` | forecast | پیش گوئی | high |
| `word_not_reporting` | not reporting | رپورٹ نہیں کر رہا | high |
| `word_give_or_take` | give or take | کم و بیش | low |
| `word_measured` | measured | ناپا گیا | high |
| `word_of` | of | میں سے | high |
| `unit_ug_m3` | micrograms per cubic metre | مائیکروگرام فی مکعب میٹر | high |
| `unit_mg_m3` | milligrams per cubic metre | ملی گرام فی مکعب میٹر | high |
| `unit_sq_km` | sq km | مربع کلومیٹر | high |
| `unit_km` | km | کلومیٹر | high |

### header and modes

| key | English | Urdu | conf. |
| --- | --- | --- | --- |
| `app_name` | Airlume | Airlume | n/a |
| `tagline` | Air quality in Pakistan's monitored cities, as a 3D map you can talk to | پاکستان کے جن شہروں میں مانیٹرنگ ہوتی ہے وہاں کی ہوا کا معیار، ایک 3D نقشے کی صورت جس سے آپ بات کر سکتے ہیں | low |
| `badge_live` | Live data | لائیو ڈیٹا | high |
| `badge_archive` | History only | صرف ماضی کا ریکارڈ | high |
| `badge_fake` | Demo data, not real readings | ڈیمو ڈیٹا، اصل ریڈنگ نہیں | high |
| `error_config_problems` | Configuration problems:  | کنفیگریشن میں مسائل:  | high |

### sidebar

| key | English | Urdu | conf. |
| --- | --- | --- | --- |
| `sidebar_settings` | Settings | ترتیبات | high |
| `sidebar_status` | Status | صورتِ حال | high |
| `label_language_model` | Language model | زبان کا ماڈل | high |
| `help_language_model` | Falls back to the rule-based stand-in if the model call fails. | اگر ماڈل سے رابطہ ناکام ہو جائے تو قواعد پر چلنے والا متبادل جواب دیتا ہے۔ | high |
| `toggle_show_form` | Show the form the model filled | وہ فارم دکھائیں جو ماڈل نے بھرا | high |
| `toggle_show_wind` | Show wind | ہوا دکھائیں | high |
| `help_show_wind` | Wind measured at each station, from the EPA's own data. Context only: wind moves pollution around, but an arrow never explains a reading. | ہر اسٹیشن پر ناپی گئی ہوا، EPA کے اپنے ڈیٹا سے۔ یہ صرف پس منظر ہے: ہوا آلودگی کو ایک جگہ سے دوسری جگہ لے جاتی ہے، مگر ایک تیر کسی ریڈنگ کی وضاحت نہیں کرتا۔ | high |
| `toggle_city_surface` | Estimate the whole city | پورے شہر کا تخمینہ لگائیں | high |
| `help_city_surface` | Paints every square kilometre with an AQI worked out from the reporting stations. It is an estimate between monitors, not a measurement, and it stops where no station is near enough. | ہر مربع کلومیٹر کو رپورٹ کرنے والے اسٹیشنوں سے نکالے گئے AQI کے رنگ میں دکھاتا ہے۔ یہ مانیٹروں کے درمیان کا تخمینہ ہے، پیمائش نہیں، اور جہاں کوئی اسٹیشن کافی قریب نہ ہو وہاں رک جاتا ہے۔ | medium |
| `toggle_alert` | Alert me above a level | کسی حد سے اوپر مجھے خبردار کریں | high |
| `help_alert` | Shows a banner while this page is open when a station goes above your level. It cannot reach you when the page is closed: nothing is sent anywhere. | جب کوئی اسٹیشن آپ کی مقرر کردہ حد سے اوپر جائے تو یہ صفحہ کھلا ہونے کی صورت میں ایک پٹی دکھائی جاتی ہے۔ صفحہ بند ہو تو یہ آپ تک نہیں پہنچ سکتی: کچھ بھی کہیں نہیں بھیجا جاتا۔ | high |
| `label_alert_level` | Alert level (AQI) | خبردار کرنے کی حد (AQI) | high |
| `help_alert_level` | Re-arms once the reading falls {points} points back below the level, so a reading hovering on the line does not alert over and over. | جب ریڈنگ اس حد سے {points} پوائنٹ نیچے آ جائے تو یہ دوبارہ فعال ہو جاتی ہے، تاکہ حد کے بالکل قریب جھولتی ریڈنگ بار بار خبردار نہ کرے۔ | high |
| `toggle_3d` | 3D columns | 3D ستون | high |
| `help_3d` | The default map is flat, with the AQI written on every station so it can be read at a glance. Turn this on for the 3D column view. | عام نقشہ ہموار ہے، ہر اسٹیشن پر AQI لکھا ہوتا ہے تاکہ ایک نظر میں پڑھا جا سکے۔ 3D ستونوں والے منظر کے لیے یہ آن کریں۔ | high |
| `btn_start_over` | Start over | نئے سرے سے شروع کریں | high |
| `help_start_over` | Forget the previous questions; the next one is read on its own. | پچھلے سوالات بھلا دیں؛ اگلا سوال اپنے طور پر پڑھا جائے گا۔ | high |
| `btn_recentre` | Recentre map | نقشہ دوبارہ مرکز میں لائیں | high |
| `help_recentre` | Snap the map back to Lahore. Your panning and zooming are kept until you press this, so a question never throws away the view you set up by hand. | نقشے کو واپس لاہور پر لے آتا ہے۔ آپ کا کھسکایا اور زوم کیا ہوا منظر اس وقت تک قائم رہتا ہے جب تک آپ یہ نہ دبائیں، تاکہ کوئی سوال آپ کے ہاتھ سے بنائے ہوئے منظر کو ضائع نہ کرے۔ | high |
| `mode_live` | Live data | لائیو ڈیٹا | high |
| `mode_archive` | History only (no live readings yet) | صرف ماضی کا ریکارڈ (ابھی کوئی لائیو ریڈنگ نہیں) | high |
| `mode_fake` | FAKE DATA (demo) | فرضی ڈیٹا (ڈیمو) | high |
| `stat_hourly_readings` | hourly readings | گھنٹہ وار ریڈنگ | high |
| `stat_city_hours` | city-hours | شہر-گھنٹے | high |
| `stat_daily_history_rows` | daily history rows | روزانہ ریکارڈ کی سطریں | high |
| `stat_map_tiles` | Map tiles | نقشے کی ٹائلیں | high |
| `tiles_default` | default | طے شدہ | high |
| `tiles_carto` | CARTO | CARTO | n/a |
| `caption_question_cap` | Question limit for this session reached (30 per hour); answering with the rule-based router. | اس سیشن کے سوالات کی حد پوری ہو گئی (فی گھنٹہ 30)؛ جواب قواعد پر چلنے والے راؤٹر سے دیا جا رہا ہے۔ | high |

### ask bar

| key | English | Urdu | conf. |
| --- | --- | --- | --- |
| `ask_label` | Ask about the air | ہوا کے بارے میں پوچھیں | high |
| `ask_placeholder` | Ask about the air in Lahore or any monitored city, in English or Roman Urdu | لاہور یا کسی بھی زیرِ نگرانی شہر کی ہوا کے بارے میں پوچھیں، انگریزی یا رومن اردو میں | low |
| `example_1` | Which Lahore station is worst right now? | اس وقت لاہور کا کون سا اسٹیشن سب سے خراب ہے؟ | high |
| `example_2` | How is the air in Lahore today? | آج لاہور کی ہوا کیسی ہے؟ | high |
| `example_3` | Compare Lahore and Multan this week | اس ہفتے لاہور اور ملتان کا موازنہ کریں | high |
| `example_4` | kal Lahore ki hawa kaisi hogi? | کل لاہور کی ہوا کیسی ہوگی؟ | low |

### routing, refusal

| key | English | Urdu | conf. |
| --- | --- | --- | --- |
| `form_heading` | View-intent form | ویو-انٹینٹ فارم | low |
| `form_model` | model | ماڈل | high |
| `form_cached` | cached | کیش سے | high |
| `refuse_out_of_scope` | I can only answer about air quality in Pakistan's monitored cities. Try, for example: "Which Lahore station is worst right now?" or "What is the AQI forecast for Lahore?" | میں صرف پاکستان کے زیرِ نگرانی شہروں کی ہوا کے معیار کے بارے میں جواب دے سکتا ہوں۔ مثال کے طور پر پوچھیں: ”اس وقت لاہور کا کون سا اسٹیشن سب سے خراب ہے؟“ یا ”لاہور کے لیے AQI کی پیش گوئی کیا ہے؟“ | medium |

### answer card

| key | English | Urdu | conf. |
| --- | --- | --- | --- |
| `kicker_answer` | Answer | جواب | high |
| `kicker_nearest_station` | Nearest measured station | قریب ترین ناپا گیا اسٹیشن | high |
| `kicker_estimated_no_station` | Estimated, no station in {place} | تخمینہ، {place} میں کوئی اسٹیشن نہیں | medium |
| `estimate_range` | Likely between {low} and {high} (give or take about {mae} AQI points). | غالباً {low} اور {high} کے درمیان (کم و بیش {mae} AQI پوائنٹ کا فرق)۔ | high |
| `estimate_worked_out` | Worked out from {n} reporting stations, the nearest {km} km away ({name}). | {n} رپورٹ کرنے والے اسٹیشنوں سے نکالا گیا، جن میں قریب ترین {km} کلومیٹر دور ہے ({name})۔ | high |
| `estimate_no_station_here` | No station measures {place} itself. | کوئی اسٹیشن خود {place} کی پیمائش نہیں کرتا۔ | high |
| `expander_estimate_method` | How this estimate is worked out, and where it is weak | یہ تخمینہ کیسے لگایا جاتا ہے، اور یہ کہاں کمزور ہے | high |
| `advice_what_to_do` | What to do | کیا کریں | high |
| `advice_what_to_do_near` | What to do near {place} | {place} کے قریب کیا کریں | high |
| `expander_earlier` | Earlier in this conversation ({n}) | اس گفتگو میں پہلے ({n}) | high |
| `thread_you` | You: | آپ: | high |

### compare / timeline

| key | English | Urdu | conf. |
| --- | --- | --- | --- |
| `split_this_window` | This window | یہ دورانیہ | high |
| `split_compared_with` | Compared with | جس سے موازنہ کیا گیا | high |
| `axis_change_in` | change in {metric} (positive = worse now) | {metric} میں تبدیلی (مثبت = اب زیادہ خراب) | high |
| `empty_compare_windows` | Not enough hourly data in one of the two windows yet; the archive grows every hour. | دونوں دورانیوں میں سے کسی ایک کا گھنٹہ وار ڈیٹا ابھی کافی نہیں؛ آرکائیو ہر گھنٹے بڑھتا ہے۔ | high |
| `empty_timeline_window` | No hourly readings in that window yet. | اس دورانیے کی ابھی کوئی گھنٹہ وار ریڈنگ نہیں۔ | high |
| `caption_cleanest_hour` | Cleanest hour of day in this window: {best} (mean {best_mean}); worst: {worst} (mean {worst_mean}). | اس دورانیے میں دن کا سب سے صاف گھنٹہ: {best} (اوسط {best_mean})؛ سب سے خراب: {worst} (اوسط {worst_mean})۔ | high |
| `tooltip_now` | now | ابھی | high |
| `tooltip_then` | then | اُس وقت | high |

### headline cards

| key | English | Urdu | conf. |
| --- | --- | --- | --- |
| `card_worst_now` | Worst right now | اس وقت سب سے خراب | high |
| `card_cleanest_now` | Cleanest right now | اس وقت سب سے صاف | high |
| `note_estimated_past_500` | estimated, past 500 | تخمینہ، 500 سے اوپر | high |
| `card_stations_reporting` | Stations reporting | رپورٹ کرنے والے اسٹیشن | high |
| `stamp_updated` | Updated {time} PKT | تازہ کاری {time} PKT | high |
| `stamp_no_readings` | No readings yet | ابھی کوئی ریڈنگ نہیں | high |
| `phrase_latest_reading` | the latest reading | تازہ ترین ریڈنگ | high |

### map and its notes

| key | English | Urdu | conf. |
| --- | --- | --- | --- |
| `warn_all_stale` | No columns are drawn because every station's newest stored reading is {hours} hours old (last round {when} PKT), past the 3-hour freshness cut-off. A stale value is never drawn as though it were live. The columns and the ranked bars return on the next successful collection round; the app rebuilds its database hourly, so a round collected in the last few minutes may need a restart to appear. | کوئی ستون نہیں بنایا گیا کیونکہ ہر اسٹیشن کی تازہ ترین محفوظ ریڈنگ {hours} گھنٹے پرانی ہے (آخری راؤنڈ {when} PKT)، یعنی 3 گھنٹے کی حد سے باہر۔ پرانی قدر کو کبھی لائیو بنا کر نہیں دکھایا جاتا۔ ستون اور درجہ بند بار اگلے کامیاب کلیکشن راؤنڈ پر واپس آ جائیں گے؛ ایپ اپنا ڈیٹابیس ہر گھنٹے دوبارہ بناتی ہے، اس لیے چند منٹ پہلے جمع ہوئے راؤنڈ کو ظاہر ہونے کے لیے ری اسٹارٹ درکار ہو سکتا ہے۔ | medium |
| `warn_no_readings_stored` | No columns are drawn because no station readings are stored yet. | کوئی ستون نہیں بنایا گیا کیونکہ ابھی کسی اسٹیشن کی ریڈنگ محفوظ نہیں ہے۔ | high |
| `warn_no_coordinates` | No station has coordinates to draw yet. | ابھی کسی اسٹیشن کے نقشے پر دکھانے کے لیے کوآرڈینیٹس موجود نہیں۔ | high |
| `caption_data_as_of` | Data as of {when} PKT · Source: Environmental Protection Agency, Punjab · station coordinates as published by the EPA | ڈیٹا {when} PKT تک · ماخذ: محکمہ تحفظ ماحول پنجاب · اسٹیشنوں کے کوآرڈینیٹس وہی جو EPA نے شائع کیے | high |
| `caption_city_surface` | The shaded squares are an estimate for each square kilometre, worked out from the {n} reporting stations - an interpolation between monitors, not a measurement. Squares stop where no station is within 15 km rather than fading into country nobody measures. The bright circles are the measured stations. | رنگین مربع ہر مربع کلومیٹر کا تخمینہ ہیں، جو {n} رپورٹ کرنے والے اسٹیشنوں سے نکالا گیا ہے - یہ مانیٹروں کے درمیان کا اندازہ ہے، پیمائش نہیں۔ جہاں 15 کلومیٹر کے اندر کوئی اسٹیشن نہ ہو وہاں مربع رک جاتے ہیں، تاکہ ایسے علاقے کا رنگ نہ دکھایا جائے جسے کوئی نہیں ناپتا۔ روشن دائرے ناپے گئے اسٹیشن ہیں۔ | medium |
| `caption_wind` | Arrows show the direction the wind is blowing, measured at {n} station(s); length is proportional to speed. Wind is shown as context and is correlation, never cause — it moves pollution around, but nothing here attributes a reading to it. | تیر ہوا کے چلنے کا رخ دکھاتے ہیں، جو {n} اسٹیشن(وں) پر ناپا گیا؛ لمبائی رفتار کے تناسب سے ہے۔ ہوا صرف پس منظر کے طور پر دکھائی جاتی ہے اور یہ تعلق ہے، سبب نہیں — یہ آلودگی کو ایک جگہ سے دوسری جگہ لے جاتی ہے، مگر یہاں کوئی ریڈنگ اس کے کھاتے میں نہیں ڈالی جاتی۔ | medium |
| `caption_wind_none` | No wind readings stored yet. The EPA's per-station wind arrives with each hourly round from 15 October. | ہوا کی ابھی کوئی ریڈنگ محفوظ نہیں۔ EPA کی فی اسٹیشن ہوا 15 اکتوبر سے ہر گھنٹہ وار راؤنڈ کے ساتھ آتی ہے۔ | high |

### ranked panels

| key | English | Urdu | conf. |
| --- | --- | --- | --- |
| `head_cities_ranked` | Cities, ranked | شہر، درجہ بندی کے ساتھ | high |
| `empty_city_data` | No city-level data yet. Run a collection round. | ابھی شہر کی سطح کا کوئی ڈیٹا نہیں۔ ایک کلیکشن راؤنڈ چلائیں۔ | high |
| `head_stations_worst_best` | Stations, worst to best | اسٹیشن، سب سے خراب سے سب سے بہتر تک | high |
| `caption_past_ceiling` | {n} station(s) are past the 500 ceiling the portal stops at. Those bars are estimated by continuing the top published band from the measured concentration; they are not published readings. | {n} اسٹیشن 500 کی اُس حد سے آگے ہیں جہاں پورٹل رک جاتا ہے۔ ان کے بار ناپی گئی کثافت سے سب سے اوپر والے شائع شدہ درجے کو آگے بڑھا کر تخمینہ لگائے گئے ہیں؛ یہ شائع شدہ ریڈنگ نہیں ہیں۔ | medium |
| `caption_no_recent_data` | No recent data:  | حال کا کوئی ڈیٹا نہیں:  | high |
| `head_cities_worst_best` | Cities, worst to best | شہر، سب سے خراب سے سب سے بہتر تک | high |
| `caption_city_ranking` | The ten worst of {n} cities reporting now. The portal ranks cities the same way; a city here is the mean of its own reporting stations, and a city with nothing reporting is left out rather than carried forward. | اس وقت رپورٹ کرنے والے {n} شہروں میں سے بدترین دس۔ پورٹل بھی شہروں کی درجہ بندی اسی طرح کرتا ہے؛ یہاں شہر کی قدر اس کے اپنے رپورٹ کرنے والے اسٹیشنوں کی اوسط ہے، اور جس شہر سے کچھ رپورٹ نہ ہو اسے پرانی قدر کے ساتھ آگے نہیں بڑھایا جاتا بلکہ چھوڑ دیا جاتا ہے۔ | medium |

### town-wise table

| key | English | Urdu | conf. |
| --- | --- | --- | --- |
| `expander_town_table` | Every station in {city}, worst first | {city} کا ہر اسٹیشن، سب سے خراب پہلے | high |
| `empty_no_stations_registered` | No stations are registered for this city yet. | اس شہر کے لیے ابھی کوئی اسٹیشن درج نہیں۔ | high |
| `col_rank` | # | # | n/a |
| `col_station` | Station | اسٹیشن | high |
| `col_aqi` | AQI | AQI | n/a |
| `col_level` | Level | درجہ | medium |
| `col_pm25` | PM2.5 | PM2.5 | n/a |
| `col_pm10` | PM10 | PM10 | n/a |
| `col_co` | CO | CO | n/a |
| `col_so2` | SO2 | SO2 | n/a |
| `col_no2` | NO2 | NO2 | n/a |
| `col_o3` | O3 | O3 | n/a |
| `col_updated` | Updated | تازہ کاری | high |
| `col_status` | Status | حالت | high |
| `caption_town_reporting` | {n} of {total} stations reporting. A station that is not reporting keeps its row with no values, instead of disappearing from the table. | {total} میں سے {n} اسٹیشن رپورٹ کر رہے ہیں۔ جو اسٹیشن رپورٹ نہیں کر رہا اس کی سطر بغیر قدروں کے باقی رہتی ہے، وہ جدول سے غائب نہیں ہوتا۔ | high |
| `caption_town_ceiling` | {n} stations are at the published 500 ceiling, so the order among those is not known from the published number alone. | {n} اسٹیشن شائع شدہ 500 کی حد پر ہیں، اس لیے صرف شائع شدہ نمبر سے ان کے درمیان ترتیب معلوم نہیں ہوتی۔ | high |

### any place, estimated

| key | English | Urdu | conf. |
| --- | --- | --- | --- |
| `expander_areas` | Air at any place in {city}, estimated | {city} کی کسی بھی جگہ کی ہوا، تخمینہ | medium |
| `empty_areas` | No station is reporting, so nothing can be estimated right now. | کوئی اسٹیشن رپورٹ نہیں کر رہا، اس لیے اس وقت کوئی تخمینہ نہیں لگایا جا سکتا۔ | high |
| `label_find_place` | Find a place | کوئی جگہ تلاش کریں | high |
| `placeholder_find_place` | Johar Town, Model Town, Bahria Town... | جوہر ٹاؤن، ماڈل ٹاؤن، بحریہ ٹاؤن... | high |
| `caption_places_count` | {shown} of {total} places. Worst first. | {total} میں سے {shown} جگہیں۔ سب سے خراب پہلے۔ | high |
| `col_place` | Place | جگہ | high |
| `col_give_or_take` | Give or take | کمی بیشی | low |
| `help_give_or_take` | The measured error of this estimate at this level | اس سطح پر اس تخمینے کی ناپی گئی خطا | high |
| `col_nearest_station` | Nearest station | قریب ترین اسٹیشن | high |
| `col_measured_here` | Measured here | یہاں ناپا گیا | high |
| `help_km_nearest` | Distance to the nearest reporting station | قریب ترین رپورٹ کرنے والے اسٹیشن سے فاصلہ | high |
| `caption_areas_method` | Every figure here is an estimate between the reporting stations, not a measurement, except the rows marked measured, where a station sits on the place. The error column is what the method got wrong on held-out stations at that level. | یہاں ہر عدد رپورٹ کرنے والے اسٹیشنوں کے درمیان کا تخمینہ ہے، پیمائش نہیں؛ سوائے اُن سطروں کے جن پر ”ناپا گیا“ لکھا ہے، جہاں اسٹیشن خود اُسی جگہ پر ہے۔ خطا کا خانہ بتاتا ہے کہ اس سطح پر یہ طریقہ الگ رکھے گئے اسٹیشنوں پر کتنا غلط رہا۔ | medium |

### FAQ

| key | English | Urdu | conf. |
| --- | --- | --- | --- |
| `expander_faq` | Common questions, answered from the stored readings | عام سوالات، محفوظ شدہ ریڈنگ سے دیے گئے جواب | high |
| `phrase_no_reading_yet` | no reading yet | ابھی کوئی ریڈنگ نہیں | high |
| `caption_faq_code_written` | Every answer here is written by code from the numbers in the archive, never by the language model (design rule 2), so it cannot invent a figure. | یہاں ہر جواب آرکائیو کے اعداد سے کوڈ لکھتا ہے، زبان کا ماڈل نہیں (ڈیزائن اصول 2)، اس لیے کوئی عدد گھڑا نہیں جا سکتا۔ | high |

### priority and response

| key | English | Urdu | conf. |
| --- | --- | --- | --- |
| `head_priority_response` | Priority and response | ترجیح اور ردِعمل | high |
| `caption_priority_intro` | Which stations deserve attention first, what the current band means for the people living around it, and the arithmetic behind one commonly proposed intervention. Every number and every sentence below is computed by code from the stored readings; none of it is written by the language model (design rule 2). | کون سے اسٹیشن پہلے توجہ کے مستحق ہیں، موجودہ درجے کا اس کے ارد گرد رہنے والے لوگوں کے لیے کیا مطلب ہے، اور ایک عام تجویز کردہ اقدام کا حساب کتاب۔ نیچے کا ہر عدد اور ہر جملہ محفوظ شدہ ریڈنگ سے کوڈ نے نکالا ہے؛ ان میں سے کچھ بھی زبان کے ماڈل نے نہیں لکھا (ڈیزائن اصول 2)۔ | medium |
| `tab_station_priority` | Station priority | اسٹیشنوں کی ترجیح | high |
| `tab_health_response` | Health response | صحت کا ردِعمل | high |
| `tab_official_advisory` | Official advisory (Punjab EPA) | سرکاری ہدایت نامہ (پنجاب EPA) | high |
| `tab_scenario` | Scenario calculator | منظرنامہ کیلکولیٹر | high |
| `severity_critical` | Critical | نازک | low |
| `severity_high` | High | زیادہ | low |
| `severity_elevated` | Elevated | بلند | low |
| `severity_moderate` | Moderate | درمیانہ | high |
| `severity_low` | Low | کم | high |
| `severity_unknown` | Unknown | نامعلوم | high |
| `label_window` | Window | دورانیہ | high |
| `window_24h` | Last 24 hours | گزشتہ 24 گھنٹے | high |
| `window_7d` | Last 7 days | گزشتہ 7 دن | high |
| `window_30d` | Last 30 days | گزشتہ 30 دن | high |
| `empty_priority_scores` | No hourly readings stored for the {window}, so no station can be scored. The archive grows by one round an hour. | {window} کی کوئی گھنٹہ وار ریڈنگ محفوظ نہیں، اس لیے کسی اسٹیشن کا اسکور نہیں بن سکتا۔ آرکائیو میں ہر گھنٹے ایک راؤنڈ کا اضافہ ہوتا ہے۔ | high |
| `axis_priority_score` | priority score | ترجیحی اسکور | high |
| `col_score` | score | اسکور | high |
| `col_severity` | severity | شدت | high |
| `col_worst_streak` | worst streak (h) | سب سے طویل خراب سلسلہ (گھنٹے) | high |
| `col_trend_per_day` | trend (AQI/day) | رجحان (AQI فی دن) | high |
| `col_hours_present` | hours present | موجود گھنٹے | high |
| `col_data_confidence` | data confidence | ڈیٹا پر اعتماد | high |
| `warn_provisional` | Scored on fewer than half the expected hours, so these are provisional:  | متوقع گھنٹوں کے نصف سے بھی کم پر اسکور کیے گئے، اس لیے یہ عارضی ہیں:  | high |
| `caption_silent_stations` | No readings at all in this window:  | اس دورانیے میں کوئی ریڈنگ نہیں:  | high |
| `caption_priority_method` | Score 0-100 = 50% band severity (share of hours, weighted by how bad each band is) + 30% persistence (longest unbroken run at AQI 151 or above; 48 h scores full marks) + 20% trend (slope of AQI across the window; +20 a day scores full marks). Labels: Critical 70+, High 50-69, Elevated 30-49, Moderate 15-29, Low below 15. A ranking of the hours actually measured, not a verdict on any neighbourhood - a station that reported little scores low because it has less evidence against it, which is why the data-confidence column sits beside the score. | اسکور 0-100 = 50% درجے کی شدت (گھنٹوں کا حصہ، اس وزن کے ساتھ کہ ہر درجہ کتنا برا ہے) + 30% تسلسل (AQI 151 یا اس سے اوپر کا سب سے طویل بلا تعطل سلسلہ؛ 48 گھنٹے پر پورے نمبر) + 20% رجحان (دورانیے میں AQI کا جھکاؤ؛ روزانہ +20 پر پورے نمبر)۔ عنوانات: نازک 70+، زیادہ 50-69، بلند 30-49، درمیانہ 15-29، کم 15 سے نیچے۔ یہ اُن گھنٹوں کی درجہ بندی ہے جو واقعی ناپے گئے، کسی محلے پر فیصلہ نہیں - جس اسٹیشن نے کم رپورٹ کیا اس کا اسکور کم رہتا ہے کیونکہ اس کے خلاف ثبوت ہی کم ہے، اسی لیے اسکور کے ساتھ ڈیٹا پر اعتماد کا خانہ بھی دیا گیا ہے۔ | medium |
| `empty_no_current_advisory` | No station is reporting a current AQI, so no advisory can be shown. | کوئی اسٹیشن موجودہ AQI رپورٹ نہیں کر رہا، اس لیے کوئی ہدایت نامہ نہیں دکھایا جا سکتا۔ | high |
| `note_pick_worst` | Showing the worst-reporting station in Lahore right now. | اس وقت لاہور کا سب سے خراب رپورٹ کرنے والا اسٹیشن دکھایا جا رہا ہے۔ | high |
| `note_pick_resolved` | Showing the station your question resolved to. | وہ اسٹیشن دکھایا جا رہا ہے جس پر آپ کا سوال ٹھہرا۔ | high |
| `adv_health_advisory` | Health advisory. | صحت کی ہدایت۔ | high |
| `adv_sensitive_groups` | Sensitive groups. | حساس افراد۔ | high |
| `adv_outdoor_activity` | Outdoor activity. | باہر کی سرگرمی۔ | high |
| `adv_schools` | Schools. | اسکول۔ | high |
| `adv_government_action` | Government action. | سرکاری اقدامات۔ | high |
| `expander_graded_table` | The whole graded-response table (all seven bands) | درجہ بہ درجہ ردِعمل کا پورا جدول (ساتوں درجے) | high |
| `col_band` | band | درجہ | medium |
| `col_band_cap` | Band | درجہ | medium |
| `col_health_advisory` | health advisory | صحت کی ہدایت | high |
| `col_sensitive_groups` | sensitive groups | حساس افراد | high |
| `col_outdoor_activity` | outdoor activity | باہر کی سرگرمی | high |
| `col_schools` | schools | اسکول | high |
| `col_government_action` | government action | سرکاری اقدامات | high |
| `caption_graded_sources` | Compiled from the Punjab Smog Policy 2023, the National Environmental Quality Standards, the WHO Air Quality Guidelines 2021 and the Lahore Smog Commission recommendations 2023-2024. General public-health guidance tied to a band, not medical advice, and not an instruction from any authority. The government-action column records what those documents recommend at each level; it is not a claim about what is being done. | پنجاب سموگ پالیسی 2023، نیشنل انوائرنمنٹل کوالٹی اسٹینڈرڈز، عالمی ادارۂ صحت کی فضائی معیار کی ہدایات 2021 اور لاہور سموگ کمیشن کی سفارشات 2023-2024 سے مرتب کیا گیا۔ یہ کسی درجے سے جُڑی عام طبی رہنمائی ہے، طبی مشورہ نہیں، اور کسی ادارے کا حکم بھی نہیں۔ سرکاری اقدامات کا خانہ یہ بتاتا ہے کہ وہ دستاویزات ہر سطح پر کیا سفارش کرتی ہیں؛ یہ دعویٰ نہیں کہ عملاً کیا ہو رہا ہے۔ | low |
| `caption_portal_advisory_intro` | The Punjab government publishes a health advisory for each AQI band. This is that advisory, adapted, next to what the air is doing right now. It is not medical advice. | حکومتِ پنجاب ہر AQI درجے کے لیے صحت کا ہدایت نامہ شائع کرتی ہے۔ یہ وہی ہدایت نامہ ہے، کچھ ترمیم کے ساتھ، اس کے ساتھ کہ اس وقت ہوا کا حال کیا ہے۔ یہ طبی مشورہ نہیں ہے۔ | medium |
| `adv_everyone` | Everyone | سب کے لیے | high |
| `adv_more_at_risk` | People more at risk | زیادہ خطرے میں لوگ | high |
| `adv_masks` | Masks | ماسک | high |
| `empty_advisory_band` | No station is reporting, so no band is shown. The advisory table is below. | کوئی اسٹیشن رپورٹ نہیں کر رہا، اس لیے کوئی درجہ نہیں دکھایا گیا۔ ہدایت نامے کا جدول نیچے ہے۔ | high |

### scenario calculator

| key | English | Urdu | conf. |
| --- | --- | --- | --- |
| `caption_scenario_intro` | How many anti-smog guns it would take to cover an area, under assumptions you set. This is arithmetic about coverage, not a prediction that the air would improve. Published work on anti-smog guns in Delhi generally finds limited local effect (Gupta et al. 2022). Airlume does not model the effect and does not claim one. | آپ کے مقرر کردہ مفروضوں پر، کسی علاقے کو ڈھانپنے کے لیے کتنی اینٹی سموگ گنیں درکار ہوں گی۔ یہ صرف احاطے کا حساب ہے، یہ پیش گوئی نہیں کہ ہوا بہتر ہو جائے گی۔ دہلی میں اینٹی سموگ گنوں پر شائع شدہ کام عموماً مقامی اثر محدود پاتا ہے (Gupta et al. 2022)۔ Airlume اس اثر کا ماڈل نہیں بناتا اور نہ ہی اس کا دعویٰ کرتا ہے۔ | medium |
| `label_area` | Area | علاقہ | high |
| `opt_custom_area` | Custom area | اپنی مرضی کا علاقہ | high |
| `phrase_selected_area` | the selected area | منتخب علاقہ | high |
| `label_area_sqkm` | Area (sq km) | رقبہ (مربع کلومیٹر) | high |
| `expander_assumptions` | Assumptions - change these; the defaults are placeholders | مفروضات - انہیں بدلیں؛ طے شدہ قدریں عارضی ہیں | high |
| `label_spray_radius` | Spray radius (m) | چھڑکاؤ کا دائرہ (میٹر) | high |
| `label_overlap` | Usable area after overlap | اوورلیپ کے بعد قابلِ استعمال رقبہ | low |
| `label_cost_per_unit` | Cost per unit (PKR) | فی یونٹ لاگت (روپے) | high |
| `label_water` | Water (litres per hour per unit) | پانی (فی یونٹ فی گھنٹہ لیٹر) | high |
| `label_op_hours` | Operating hours per day | روزانہ کام کے گھنٹے | high |
| `metric_units_needed` | Units needed | درکار یونٹ | high |
| `metric_estimated_cost` | Estimated cost | تخمینی لاگت | high |
| `metric_water_per_day` | Water per day | روزانہ پانی | high |
| `caption_scenario_method` | Each unit is taken to cover pi x {radius} m squared x {overlap} usable = {area} sq m, and the area is divided by that. Cost is a placeholder from Lahore WASA procurement 2023; radius and water use are manufacturer figures; zone areas are approximate, from Lahore Development Authority zoning. Change any assumption above and the arithmetic follows it. No effectiveness is modelled or implied. | ہر یونٹ کا احاطہ pi x {radius} میٹر مربع x {overlap} قابلِ استعمال = {area} مربع میٹر مانا گیا ہے، اور رقبے کو اسی پر تقسیم کیا جاتا ہے۔ لاگت لاہور واسا کی 2023 کی خریداری سے لی گئی عارضی قدر ہے؛ دائرہ اور پانی کا خرچ بنانے والوں کے بتائے ہوئے ہیں؛ زونوں کے رقبے لاہور ڈویلپمنٹ اتھارٹی کی زوننگ سے تقریبی ہیں۔ اوپر کوئی بھی مفروضہ بدلیں، حساب اس کے ساتھ بدل جائے گا۔ کسی اثر کا ماڈل نہیں بنایا گیا اور نہ اشارہ کیا گیا ہے۔ | low |

### history tabs

| key | English | Urdu | conf. |
| --- | --- | --- | --- |
| `head_history` | History | ماضی کا ریکارڈ | high |
| `tab_next_24h` | Next 24 hours | اگلے 24 گھنٹے | high |
| `tab_last_7_days_hourly` | Last 7 days by hour | گزشتہ 7 دن، گھنٹہ وار | high |
| `tab_daily_bulletins` | Daily bulletins (EPD, 2022-2025) | روزانہ بلیٹن (EPD، 2022-2025) | high |
| `tab_replay_day` | Replay a day | کسی دن کو دہرائیں | high |
| `tab_hourly_readings` | Hourly readings (our collection) | گھنٹہ وار ریڈنگ (ہماری اپنی جمع کردہ) | high |
| `tab_city_blind` | Where the city is blind | شہر کہاں اندھا ہے | low |
| `tab_data_quality` | Data quality | ڈیٹا کا معیار | high |
| `empty_no_forecast` | No forecast captured yet. Each collection round stores EPA Punjab's 24-hour forecast and the CAMS model forecast. | ابھی کوئی پیش گوئی محفوظ نہیں ہوئی۔ ہر کلیکشن راؤنڈ EPA پنجاب کی 24 گھنٹے کی پیش گوئی اور CAMS ماڈل کی پیش گوئی محفوظ کرتا ہے۔ | high |
| `src_epa_forecast` | EPA Punjab forecast | EPA پنجاب کی پیش گوئی | high |
| `src_cams` | CAMS model (Open-Meteo) | CAMS ماڈل (Open-Meteo) | high |
| `src_punjab_portal` | Punjab portal | پنجاب پورٹل | high |
| `src_cams_short` | CAMS model | CAMS ماڈل | high |
| `caption_forecast_issued` | Issued {when} PKT. These are relayed forecasts, not ours; whose they are is always shown. | {when} PKT پر جاری کی گئی۔ یہ آگے پہنچائی گئی پیش گوئیاں ہیں، ہماری اپنی نہیں؛ یہ کس کی ہیں، ہمیشہ بتایا جاتا ہے۔ | high |
| `empty_no_observed_history` | No observed history yet, so no forecast of ours is drawn. | ابھی ناپا گیا کوئی ریکارڈ نہیں، اس لیے ہماری اپنی کوئی پیش گوئی نہیں دکھائی گئی۔ | high |
| `caption_grey_lines` | The thin grey lines are other people's forecasts, relayed unchanged. | باریک سرمئی لکیریں دوسروں کی پیش گوئیاں ہیں، بغیر تبدیلی کے آگے دی گئی ہیں۔ | high |
| `empty_own_forecast` | Our own forecast is not drawn: the archive does not yet hold the 21 days of history the model was scored with. | ہماری اپنی پیش گوئی نہیں دکھائی گئی: آرکائیو میں ابھی وہ 21 دن کا ریکارڈ موجود نہیں جس پر ماڈل کا اسکور نکالا گیا تھا۔ | high |
| `head_lowest_window` | Lowest predicted window | سب سے کم پیش گوئی والا دورانیہ | high |
| `caption_lowest_window` | The two consecutive forecast hours with the lowest mean predicted AQI, from each source's most recent issue, counting only hours still ahead. City-level: neither source forecasts individual stations, so no neighbourhood is named. | ہر ماخذ کی تازہ ترین پیش گوئی میں سے وہ دو مسلسل گھنٹے جن کا اوسط متوقع AQI سب سے کم ہے، اور صرف وہ گھنٹے گنے گئے ہیں جو ابھی آنے والے ہیں۔ یہ شہر کی سطح پر ہے: کوئی ماخذ انفرادی اسٹیشنوں کی پیش گوئی نہیں کرتا، اس لیے کسی محلے کا نام نہیں لیا گیا۔ | medium |
| `head_scorecard` | Forecast scorecard | پیش گوئی کا اسکور کارڈ | high |
| `caption_scorecard_intro` | error in AQI points against what the stations later recorded, next to the two no-skill baselines on the same hours. Skill = 1 - forecast error / baseline error: above 0 the forecast adds information; at or below 0 you could have guessed as well from yesterday. | AQI پوائنٹس میں خطا، اس کے مقابلے میں جو اسٹیشنوں نے بعد میں ریکارڈ کیا، اور ساتھ ہی انہی گھنٹوں پر دو بے مہارت بنیادی طریقے۔ اسکل = 1 - پیش گوئی کی خطا ÷ بنیادی طریقے کی خطا: 0 سے اوپر پیش گوئی کچھ نئی معلومات دیتی ہے؛ 0 یا اس سے نیچے آپ کل کے اعداد سے بھی اتنا ہی اندازہ لگا سکتے تھے۔ | low |
| `col_hours_scored` | hours scored | اسکور کیے گئے گھنٹے | high |
| `col_mean_abs_error` | mean abs error | اوسط مطلق خطا | high |
| `col_bias` | bias | جھکاؤ | low |
| `col_same_hour_yesterday_error` | same-hour-yesterday error | کل اسی گھنٹے والی خطا | high |
| `col_skill_vs_yesterday` | skill vs yesterday | کل کے مقابلے میں اسکل | low |
| `col_last_value_error` | last-value error | آخری قدر والی خطا | high |
| `col_skill_vs_last_value` | skill vs last value | آخری قدر کے مقابلے میں اسکل | low |
| `phrase_not_yet` | not yet | ابھی نہیں | high |
| `expander_h2h` | Which of the two relayed forecasts is actually better? | آگے دی گئی دونوں پیش گوئیوں میں سے واقعی کون بہتر ہے؟ | high |
| `empty_h2h` | Not enough hours forecast by both sources yet to compare them fairly. | ابھی ایسے گھنٹے کافی نہیں جن کی پیش گوئی دونوں ماخذوں نے کی ہو، اس لیے منصفانہ موازنہ نہیں ہو سکتا۔ | high |
| `caption_h2h` | Paired on the hours both sources forecast, so neither is helped by an easier set of hours. The interval is a bootstrap over whole days; where it crosses zero the two are not distinguishable on this much data, whatever the point estimate says. | موازنہ انہی گھنٹوں پر کیا گیا جن کی پیش گوئی دونوں ماخذوں نے کی، تاکہ کسی کو آسان گھنٹوں کا فائدہ نہ ملے۔ وقفہ پورے دنوں پر بوٹ اسٹریپ سے نکالا گیا ہے؛ جہاں یہ صفر کو پار کرتا ہے، اتنے ڈیٹا پر دونوں میں فرق نہیں کیا جا سکتا، نقطہ تخمینہ جو بھی کہے۔ | medium |
| `axis_hours_ahead` | hours ahead | آگے کے گھنٹے | high |
| `axis_mae_aqi` | mean abs error (AQI) | اوسط مطلق خطا (AQI) | high |
| `series_forecast` | forecast | پیش گوئی | high |
| `series_same_hour_yesterday` | same hour yesterday | کل کا یہی گھنٹہ | high |
| `caption_baselines` | Baselines: 'same hour yesterday' repeats the city's AQI 24 h before the target hour; 'last value' repeats the AQI at the time the forecast was issued. A forecast that cannot beat these has no skill (plan 4.1). | بنیادی طریقے: ”کل کا یہی گھنٹہ“ ہدف گھنٹے سے 24 گھنٹے پہلے کا شہر کا AQI دہراتا ہے؛ ”آخری قدر“ وہ AQI دہراتی ہے جو پیش گوئی جاری ہوتے وقت تھا۔ جو پیش گوئی ان سے بہتر نہ ہو، اس میں کوئی اسکل نہیں (پلان 4.1)۔ | low |

### week grid

| key | English | Urdu | conf. |
| --- | --- | --- | --- |
| `empty_week_grid` | No hourly readings for the last seven days yet. | گزشتہ سات دن کی ابھی کوئی گھنٹہ وار ریڈنگ نہیں۔ | high |
| `metric_now` | Now | ابھی | high |
| `metric_latest_stored` | Latest stored | تازہ ترین محفوظ | high |
| `metric_worst_hour_week` | Worst hour this week | اس ہفتے کا سب سے خراب گھنٹہ | high |
| `metric_cleanest_hour_week` | Cleanest hour this week | اس ہفتے کا سب سے صاف گھنٹہ | high |
| `metric_hours_captured` | Hours captured | حاصل کیے گئے گھنٹے | high |
| `phrase_pct_of_week` | {pct}% of the week | ہفتے کا {pct}% | high |
| `phrase_this_hour_is` | This hour is | یہ گھنٹہ | high |
| `phrase_latest_hour_is` | The latest stored hour is | تازہ ترین محفوظ گھنٹہ | high |
| `word_worse_than` | worse than | زیادہ خراب | low |
| `word_better_than` | better than | بہتر | low |
| `word_the_same_as` | the same as | برابر | low |
| `sentence_vs_yesterday` | {lead} {points} AQI points {word} the same hour the day before ({value_now} against {value_then}). | {lead} ایک دن پہلے کے اسی گھنٹے سے {points} AQI پوائنٹ {word} ہے ({value_now} کے مقابلے میں {value_then})۔ | low |
| `caption_heat_grid` | One cell per hour of Pakistan time. A dashed empty cell is an hour with no reading: the archive does not have it, and no value is guessed to fill it. The portal's own grid leaves such hours blank without saying so, which reads as clean air. Captured {pct}% of the {hours} hours in this window. | پاکستانی وقت کے ہر گھنٹے کے لیے ایک خانہ۔ ٹوٹی لکیروں والا خالی خانہ وہ گھنٹہ ہے جس کی کوئی ریڈنگ نہیں: آرکائیو میں وہ موجود نہیں، اور اسے بھرنے کے لیے کوئی قدر اندازے سے نہیں ڈالی جاتی۔ پورٹل کا اپنا گرڈ ایسے گھنٹے خالی چھوڑ دیتا ہے اور بتاتا نہیں، جس سے صاف ہوا کا تاثر ملتا ہے۔ اس دورانیے کے {hours} گھنٹوں میں سے {pct}% حاصل ہوئے۔ | medium |

### daily bulletins

| key | English | Urdu | conf. |
| --- | --- | --- | --- |
| `empty_daily_history` | No daily history loaded. | روزانہ کا کوئی ریکارڈ لوڈ نہیں ہوا۔ | high |
| `label_series` | Series | سلسلہ | high |
| `opt_lahore_average` | Lahore average (where printed) | لاہور کی اوسط (جہاں شائع ہوئی) | high |
| `empty_series` | Nothing printed for that series. | اس سلسلے کے لیے کچھ شائع نہیں ہوا۔ | high |
| `axis_24h_aqi_pm25` | 24-h AQI (PM2.5) | 24 گھنٹے کا AQI (PM2.5) | high |
| `caption_daily_history` | {n} days · 2020-21 bulletins excluded (different index scale) · gap after 2 Dec 2025 until our own collection began | {n} دن · 2020-21 کے بلیٹن شامل نہیں (انڈیکس کا پیمانہ مختلف تھا) · 2 دسمبر 2025 کے بعد سے ہماری اپنی کلیکشن شروع ہونے تک خلا | high |

### replay

| key | English | Urdu | conf. |
| --- | --- | --- | --- |
| `empty_replay_history` | No station-level history for the current network. | موجودہ نیٹ ورک کے لیے اسٹیشن کی سطح کا کوئی ریکارڈ نہیں۔ | high |
| `label_replay_day` | Day (slide; defaults to the worst day on record) | دن (سرکائیں؛ طے شدہ طور پر ریکارڈ کا بدترین دن) | high |
| `metric_stations_in_bulletin` | Stations in that day's bulletin | اس دن کے بلیٹن میں شامل اسٹیشن | high |
| `caption_replay` | 24-hour PM2.5 AQI from the EPD bulletin of that day. Only the stations that exist in today's network are shown; the bulletins also covered Town Hall, PKLI, LWMC, FMDRC, PU 2 and EPA HQ. | اس دن کے EPD بلیٹن سے 24 گھنٹے کا PM2.5 والا AQI۔ صرف وہ اسٹیشن دکھائے گئے ہیں جو آج کے نیٹ ورک میں موجود ہیں؛ بلیٹن میں Town Hall، PKLI، LWMC، FMDRC، PU 2 اور EPA HQ بھی شامل تھے۔ | medium |

### hourly animation

| key | English | Urdu | conf. |
| --- | --- | --- | --- |
| `range_24h` | 24 hours | 24 گھنٹے | high |
| `range_7d` | 7 days | 7 دن | high |
| `range_30d` | 30 days | 30 دن | high |
| `empty_hourly_window` | No hourly readings in the last {span}. The cloud collector adds one row per station every hour. | گزشتہ {span} میں کوئی گھنٹہ وار ریڈنگ نہیں۔ کلاؤڈ کلیکٹر ہر گھنٹے ہر اسٹیشن کی ایک سطر شامل کرتا ہے۔ | high |
| `toggle_play` | Play | چلائیں | high |
| `help_play` | Steps through the window one collected hour at a time. | دورانیے میں ایک وقت میں ایک جمع کیا گیا گھنٹہ آگے بڑھاتا ہے۔ | high |
| `label_scrub` | Scrub through the collected hours | جمع کیے گئے گھنٹوں میں آگے پیچھے سرکیں | high |
| `caption_hour_of` | Hour {i} of {n} collected in this window · {when} PKT | اس دورانیے میں جمع کیے گئے {n} گھنٹوں میں سے {i}واں گھنٹہ · {when} PKT | high |
| `caption_short_animation` | Only a few hours are stored so far, so the animation is short. It lengthens by one frame an hour as the collector runs. | ابھی صرف چند گھنٹے محفوظ ہیں، اس لیے اینیمیشن مختصر ہے۔ کلیکٹر چلتا رہے گا تو ہر گھنٹے ایک فریم بڑھتا جائے گا۔ | high |

### data quality

| key | English | Urdu | conf. |
| --- | --- | --- | --- |
| `head_data_quality` | What we know about our own data (plan 1.6) | ہمارے اپنے ڈیٹا کے بارے میں ہم کیا جانتے ہیں (پلان 1.6) | high |
| `caption_data_quality_intro` | Nothing here is corrected automatically: the archive is the data of record, so every suspect value is flagged and left in place for a human to judge. Uptime is measured over the hours the collector actually ran, never a wall-clock range, so the irregular collection before 15 October is not counted against the stations. | یہاں کچھ بھی خود بخود درست نہیں کیا جاتا: آرکائیو ہی ریکارڈ کا ڈیٹا ہے، اس لیے ہر مشتبہ قدر پر نشان لگا کر اسے اپنی جگہ چھوڑ دیا جاتا ہے تاکہ انسان فیصلہ کرے۔ اپ ٹائم اُنہی گھنٹوں پر ناپا جاتا ہے جن میں کلیکٹر واقعی چلا، گھڑی کے پورے دورانیے پر نہیں، اس لیے 15 اکتوبر سے پہلے کی بے ترتیب کلیکشن اسٹیشنوں کے کھاتے میں نہیں ڈالی جاتی۔ | medium |
| `empty_no_readings_collected` | No readings collected yet. | ابھی کوئی ریڈنگ جمع نہیں ہوئی۔ | high |
| `metric_collected_hours` | Collected hours | جمع کیے گئے گھنٹے | high |
| `metric_stations_seen` | Stations seen | نظر آئے اسٹیشن | high |
| `metric_flags_raised` | Flags raised | اٹھائے گئے نشانات | medium |
| `head_station_uptime` | Station uptime | اسٹیشن کا اپ ٹائم | high |
| `col_hours_reported` | hours_reported | رپورٹ کیے گئے گھنٹے | medium |
| `col_hours_expected` | hours_expected | متوقع گھنٹے | medium |
| `col_uptime_pct` | uptime % | اپ ٹائم % | high |
| `col_last_seen` | last seen (PKT) | آخری بار نظر آیا (PKT) | high |
| `head_flags` | Flags | نشانات | high |
| `col_kind` | kind | قسم | high |
| `col_when_pkt` | when (PKT) | کب (PKT) | high |
| `col_detail` | detail | تفصیل | high |
| `ok_no_flags` | No gaps, stuck sensors, impossible values or spikes in the stored readings. | محفوظ شدہ ریڈنگ میں کوئی خلا، اٹکا ہوا سینسر، ناممکن قدر یا اچانک اچھال نہیں ملا۔ | medium |
| `caption_dq_thresholds` | Thresholds: a gap is {gap}+ consecutive collected hours with no row; a sensor is stuck at {stuck} identical readings in consecutive hours; a spike is a one-hour move over {abs} ug/m3 and over {sigma}x that station's own usual hourly step. Changes measured across a collection gap are never called spikes. | حدیں: خلا وہ ہے جہاں {gap} یا زیادہ مسلسل جمع شدہ گھنٹوں میں کوئی سطر نہ ہو؛ سینسر اٹکا ہوا مانا جاتا ہے جب مسلسل گھنٹوں میں {stuck} یکساں ریڈنگ آئیں؛ اچھال وہ ہے جہاں ایک گھنٹے میں تبدیلی {abs} ug/m3 سے زیادہ ہو اور ساتھ ہی اس اسٹیشن کے اپنے عام گھنٹہ وار فرق سے {sigma} گنا زیادہ ہو۔ کلیکشن کے خلا کے آر پار ناپی گئی تبدیلی کو کبھی اچھال نہیں کہا جاتا۔ | medium |

### coverage tab

| key | English | Urdu | conf. |
| --- | --- | --- | --- |
| `metric_mean_distance` | Mean distance to nearest monitor | قریب ترین مانیٹر سے اوسط فاصلہ | high |
| `help_mean_distance` | Across the built-up area, about 18 km around the centre | آبادی والے علاقے میں، مرکز کے گرد تقریباً 18 کلومیٹر تک | high |
| `metric_share_beyond_5km` | Share of the city more than 5 km from a monitor | شہر کا وہ حصہ جو کسی مانیٹر سے 5 کلومیٹر سے زیادہ دور ہے | high |
| `metric_share_within_3km` | Share within 3 km | 3 کلومیٹر کے اندر کا حصہ | high |
| `head_suggested_next_station` | Suggested next station: | تجویز کردہ اگلا اسٹیشن: | high |
| `caption_suggested_next_station` | {lat} N, {lon} E - currently {km} km from {nearest}; would cut the city mean by {gain} km. | {lat} N، {lon} E - اس وقت {nearest} سے {km} کلومیٹر دور؛ اس سے شہر کی اوسط {gain} کلومیٹر کم ہو جائے گی۔ | high |
| `head_people_not_ground` | How many people, not how much ground | کتنے لوگ، نہ کہ کتنی زمین | high |
| `metric_people_in_box` | People in the Lahore box | لاہور کے مربع خطے میں لوگ | low |
| `metric_people_beyond_5km` | More than 5 km from a monitor | کسی مانیٹر سے 5 کلومیٹر سے زیادہ دور | high |
| `metric_within_3km` | Within 3 km | 3 کلومیٹر کے اندر | high |
| `phrase_pct_of_city` | {pct} of the city | شہر کا {pct} | high |
| `caption_population` | WorldPop 2025, 1 km cells. Population-weighted mean distance to a monitor is {pop_km} km, against {area_km} km measured by area - people are a little better covered than the average square kilometre, because the monitors sit in the built-up city. The two are reported separately because they answer different questions. | WorldPop 2025، 1 کلومیٹر کے خانے۔ آبادی کے وزن کے ساتھ مانیٹر سے اوسط فاصلہ {pop_km} کلومیٹر ہے، جبکہ رقبے کے حساب سے {area_km} کلومیٹر - لوگوں کی کوریج اوسط مربع کلومیٹر سے کچھ بہتر ہے، کیونکہ مانیٹر آباد شہر میں لگے ہیں۔ دونوں الگ الگ بتائے جاتے ہیں کیونکہ یہ مختلف سوالوں کا جواب دیتے ہیں۔ | medium |
| `head_next_five` | Where the next five should go | اگلے پانچ کہاں لگنے چاہییں | high |
| `tab_by_population` | By population | آبادی کے لحاظ سے | high |
| `tab_population_sources` | Population + likely sources | آبادی + ممکنہ ذرائع | high |
| `empty_not_computed` | Not computed. | حساب نہیں کیا گیا۔ | high |
| `note_by_population` | Ranked purely by the people each site brings within 5 km. | درجہ بندی صرف اس بنیاد پر کہ ہر جگہ کتنے لوگوں کو 5 کلومیٹر کے اندر لاتی ہے۔ | high |
| `note_population_sources` | Population blended with closeness to major roads and industrial land (weight 0.3), so a monitor sits where pollution is produced as well as where people are. | آبادی کے ساتھ بڑی سڑکوں اور صنعتی زمین کی قربت بھی ملائی گئی (وزن 0.3)، تاکہ مانیٹر وہاں بھی ہو جہاں آلودگی پیدا ہوتی ہے، نہ صرف وہاں جہاں لوگ ہیں۔ | medium |
| `col_latitude` | latitude | عرض بلد | high |
| `col_longitude` | longitude | طول بلد | high |
| `col_people_within_5km` | people brought within 5 km | 5 کلومیٹر کے اندر آنے والے لوگ | high |
| `col_still_beyond_5km` | still beyond 5 km | اب بھی 5 کلومیٹر سے باہر | high |
| `col_share_beyond_after` | share beyond 5 km after | بعد میں 5 کلومیٹر سے باہر رہ جانے والا حصہ | high |
| `col_mean_km_before` | mean km before | پہلے اوسط کلومیٹر | high |
| `col_mean_km_after` | mean km after | بعد میں اوسط کلومیٹر | high |
| `col_km_major_road` | km to major road | بڑی سڑک سے کلومیٹر | high |
| `col_km_industry` | km to industry | صنعت سے کلومیٹر | high |
| `col_km_gained` | km gained | حاصل ہوئے کلومیٹر | high |
| `col_share_gt5_after` | share >5 km after | بعد میں >5 کلومیٹر والا حصہ | high |
| `caption_sites_together` | Together: {people} people brought within 5 km, cutting the underserved share from {before} to {after}. | مجموعی طور پر: {people} لوگ 5 کلومیٹر کے اندر آ جائیں گے، اور محروم حصہ {before} سے {after} رہ جائے گا۔ | high |
| `caption_greedy_population` | Greedy: pick the best site, update coverage, repeat. Cells on the airport, on military land or in water are excluded, so no site is proposed where a monitor could not stand. Recommended for consideration, never an official siting plan - this is a coverage heuristic and ignores pollution gradients, the EPA's own siting rules and land access. Population: WorldPop (CC BY 4.0). Land use: OpenStreetMap contributors (ODbL). | طریقہ: سب سے بہتر جگہ چنیں، کوریج کو تازہ کریں، پھر یہی دہرائیں۔ ہوائی اڈے، فوجی زمین اور پانی والے خانے شامل نہیں، تاکہ ایسی جگہ تجویز نہ ہو جہاں مانیٹر لگ ہی نہ سکے۔ یہ غور کے لیے تجویز ہے، کوئی سرکاری منصوبہ نہیں - یہ صرف کوریج کا تخمینی طریقہ ہے اور آلودگی کے فرق، EPA کے اپنے اصولوں اور زمین تک رسائی کو نظر انداز کرتا ہے۔ آبادی: WorldPop (CC BY 4.0)۔ زمین کا استعمال: OpenStreetMap کے معاونین (ODbL)۔ | medium |
| `head_same_five_by_area` | The same five chosen by area instead (for comparison) | وہی پانچ، اس بار رقبے کے لحاظ سے چنے گئے (موازنے کے لیے) | high |
| `caption_area_five` | Greedy: pick the best site, update coverage, repeat. Together the five would cut the mean distance from {before} km to {after} km, and the share of the built-up area more than 5 km from a monitor from {share_before} to {share_after}. The gain per station falls from {gain_first} km to {gain_last} km, which is the result worth reporting rather than the coordinates themselves. Recommended for consideration, not a siting plan. These maximise area coverage: population is not counted yet, and river, airport and restricted-land exclusions are not applied, so a point may fall somewhere unusable. | طریقہ: سب سے بہتر جگہ چنیں، کوریج کو تازہ کریں، پھر یہی دہرائیں۔ یہ پانچوں مل کر اوسط فاصلہ {before} کلومیٹر سے {after} کلومیٹر تک لے آئیں گے، اور آباد علاقے کا وہ حصہ جو کسی مانیٹر سے 5 کلومیٹر سے زیادہ دور ہے {share_before} سے {share_after} رہ جائے گا۔ فی اسٹیشن فائدہ {gain_first} کلومیٹر سے گر کر {gain_last} کلومیٹر ہو جاتا ہے، اور بتانے کے قابل نتیجہ یہی ہے، نہ کہ کوآرڈینیٹس خود۔ یہ غور کے لیے تجویز ہے، کوئی منصوبہ نہیں۔ یہ رقبے کی کوریج کو زیادہ سے زیادہ کرتے ہیں: آبادی ابھی شامل نہیں، اور دریا، ہوائی اڈے اور ممنوعہ زمین کی پابندیاں لاگو نہیں، اس لیے کوئی نقطہ ایسی جگہ بھی آ سکتا ہے جہاں مانیٹر لگانا ممکن نہ ہو۔ | medium |
| `caption_coverage_colour` | Colour = distance from each 1 km cell to the nearest EPA station (teal close, orange far). No air-quality value is shown for places without a monitor; this map shows where measurement is missing, not what the air is like there. Station coordinates as published by the EPA. | رنگ = ہر 1 کلومیٹر خانے سے قریب ترین EPA اسٹیشن کا فاصلہ (سبزی مائل نیلا قریب، نارنجی دور)۔ جہاں مانیٹر نہیں، وہاں ہوا کے معیار کی کوئی قدر نہیں دکھائی جاتی؛ یہ نقشہ بتاتا ہے کہ پیمائش کہاں موجود نہیں، یہ نہیں کہ وہاں ہوا کیسی ہے۔ اسٹیشنوں کے کوآرڈینیٹس وہی جو EPA نے شائع کیے۔ | medium |

### footer and spinners

| key | English | Urdu | conf. |
| --- | --- | --- | --- |
| `caption_footer` | Student project (UMT, DS494 / CC425). Not an official source. Punjab EPA bands: Good 0-50 · Satisfactory 51-100 · Moderate 101-150 · Unhealthy for sensitive groups 151-200 · Unhealthy 201-300 · Very unhealthy 301-400 · Hazardous 401-500. | طالب علموں کا پروجیکٹ (UMT، DS494 / CC425)۔ یہ سرکاری ماخذ نہیں۔ پنجاب EPA کے درجے: اچھا 0-50 · تسلی بخش 51-100 · معتدل 101-150 · حساس افراد کے لیے غیر صحت بخش 151-200 · غیر صحت بخش 201-300 · بہت غیر صحت بخش 301-400 · خطرناک 401-500۔ | medium |
| `spinner_fitting_forecast` | Fitting our forecast | ہماری پیش گوئی تیار ہو رہی ہے | high |
| `spinner_city_surface` | Estimating the rest of the city | باقی شہر کا تخمینہ لگایا جا رہا ہے | high |
| `spinner_areas` | Estimating every neighbourhood | ہر محلے کا تخمینہ لگایا جا رہا ہے | high |

## Review checklist

1. Read the "Strings that need a native check" tables first; those are the decisions, not just
   the wording.
2. Then read the Urdu column of each section aloud. A string that cannot be read aloud
   comfortably is wrong, whatever it looks like.
3. Check the seven band names and the six severity labels as two ordered sets: within each set
   the order must be obvious from the words.
4. Check every number in the Urdu against the English (the test checks they are the same
   digits, not that they are in a sensible place in the sentence).
5. Decide `example_4`: an Urdu-script example question that the router cannot parse would be a
   worse first impression than a Roman Urdu one.
6. When a string is approved, say so here. Until the whole table is approved, the warning at
   the top of this file stays, and `report("ur")["reviewed_by_native_speaker"]` stays `False`.
