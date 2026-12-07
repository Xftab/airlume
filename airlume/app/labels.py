"""Static interface labels in English and Urdu (C4, extended 4 Dec 2026).

Only fixed interface text lives here: headings, metric and button labels, tab names,
placeholders, the example questions, the explanatory captions and the standard refusal and
empty-state messages. Answer sentences are written by code from numbers in
`airlume/nl/answer.py` and are **not** translated by this table - a bilingual answer
sentence would have to be composed in Urdu by code, which is a separate job.

Rules this module keeps:

* `CATALOGUE` is the single source of truth: one stable key -> (English, Urdu). `LABELS`
  is built from it, so the two languages can never drift apart key-wise.
* The English string is exactly what the app shows today, so a key can be swapped in
  without changing the English page.
* A missing language or a missing key falls back to English, never to a machine
  translation and never to the bare key while English has one.
* Terms Pakistani readers normally read in Latin script (AQI, PM2.5, PM10, CO, SO2, NO2,
  O3, CARTO, CAMS, EPA, PKT) are kept in Latin script inside the Urdu strings instead of
  being given invented Urdu coinages. The keys whose whole value is such a term are
  listed in `INTENTIONALLY_UNTRANSLATED` so the gap-report helpers do not flag them.
* Numerals are Western/ASCII digits (0-9) in both languages. The numbers the app itself
  prints come from pandas and Python formatting as ASCII digits, so Urdu-Indic digits
  (۰-۹) in the labels would sit next to ASCII digits in the same sentence. See
  docs/ui/urdu-strings-2026-12-04.md.
* Markdown markers are **not** part of a label. The app writes several of these strings
  inside `**bold**` (pseudo-headings such as "Cities, ranked", and emphasised clauses such
  as "correlation, never cause"); the catalogue stores the words only and the app keeps the
  formatting around `t(...)`. Emphasis would not fall on the same words in Urdu anyway, and
  a `**` sitting on the boundary between an Urdu run and a Latin run is a rendering bug
  waiting to happen. A test pins this: no value may contain `**`.
* Placeholders in a string are named `{like_this}` and must survive translation. The
  Urdu word order is often different from the English, so a placeholder may appear
  earlier or later in the Urdu string than in the English one.

**The Urdu strings are a first draft written by a non-native speaker and have NOT been
reviewed by a native speaker.** Every uncertain string is listed, with what might be
wrong with it, in docs/ui/urdu-strings-2026-12-04.md. Do not put this on a public page,
or in front of the defence panel as finished work, before that review.
"""

from __future__ import annotations

# key -> (English exactly as the app shows it, Urdu draft)
CATALOGUE: dict[str, tuple[str, str]] = {
    # ------------------------------------------------------------------ original C4 keys
    "now": ("Current AQI", "موجودہ AQI"),
    "forecast": ("Forecast", "پیش گوئی"),
    "trends": ("Trends", "رجحانات"),
    "stations": ("Town-wise", "علاقہ وار"),
    "map": ("Map", "نقشہ"),
    "advisory": ("Health advisory", "صحت کی ہدایات"),
    "near_me": ("Near me", "میرے قریب"),
    "share": ("Share", "شیئر کریں"),
    "reporting": ("stations reporting", "اسٹیشن رپورٹ کر رہے ہیں"),
    "updated": ("Last updated", "آخری تازہ کاری"),
    "not_reporting": ("Not reporting", "رپورٹ نہیں کر رہا"),
    "no_monitor": ("No monitoring station nearby", "قریب کوئی مانیٹرنگ اسٹیشن نہیں"),
    # The seven Punjab EPA band names. The key is the band label itself, so
    # t(band_for(aqi).label, lang) works straight from airlume.aqi.PUNJAB_BANDS.
    "Good": ("Good", "اچھا"),
    "Satisfactory": ("Satisfactory", "تسلی بخش"),
    "Moderate": ("Moderate", "معتدل"),
    "Unhealthy for sensitive groups": ("Unhealthy for sensitive groups",
                                       "حساس افراد کے لیے غیر صحت بخش"),
    "Unhealthy": ("Unhealthy", "غیر صحت بخش"),
    "Very unhealthy": ("Very unhealthy", "بہت غیر صحت بخش"),
    "Hazardous": ("Hazardous", "خطرناک"),
    "general_public": ("General public", "عام لوگ"),
    "vulnerable": ("Vulnerable groups", "کمزور افراد"),

    # ------------------------------------------------------------------ domain vocabulary
    # Single words the rest of the interface and any future Urdu sentence builder reuse.
    "word_aqi": ("AQI", "AQI"),
    "word_pm25": ("PM2.5", "PM2.5"),
    "word_pm10": ("PM10", "PM10"),
    "word_station": ("station", "اسٹیشن"),
    "word_reading": ("reading", "ریڈنگ"),
    "word_estimated": ("estimated", "تخمینی"),
    "word_forecast": ("forecast", "پیش گوئی"),
    "word_not_reporting": ("not reporting", "رپورٹ نہیں کر رہا"),
    "word_give_or_take": ("give or take", "کم و بیش"),
    "word_measured": ("measured", "ناپا گیا"),
    "word_of": ("of", "میں سے"),
    "unit_ug_m3": ("micrograms per cubic metre", "مائیکروگرام فی مکعب میٹر"),
    "unit_mg_m3": ("milligrams per cubic metre", "ملی گرام فی مکعب میٹر"),
    "unit_sq_km": ("sq km", "مربع کلومیٹر"),
    "unit_km": ("km", "کلومیٹر"),

    # ------------------------------------------------------------------ header and modes
    "app_name": ("Airlume", "Airlume"),
    "tagline": ("Air quality in Pakistan's monitored cities, as a 3D map you can talk to",
                "پاکستان کے جن شہروں میں مانیٹرنگ ہوتی ہے وہاں کی ہوا کا معیار، ایک 3D نقشے "
                "کی صورت جس سے آپ بات کر سکتے ہیں"),
    "badge_live": ("Live data", "لائیو ڈیٹا"),
    "badge_archive": ("History only", "صرف ماضی کا ریکارڈ"),
    "badge_fake": ("Demo data, not real readings", "ڈیمو ڈیٹا، اصل ریڈنگ نہیں"),
    "error_config_problems": ("Configuration problems: ", "کنفیگریشن میں مسائل: "),

    # ------------------------------------------------------------------ sidebar
    "sidebar_settings": ("Settings", "ترتیبات"),
    "sidebar_status": ("Status", "صورتِ حال"),
    "label_language_model": ("Language model", "زبان کا ماڈل"),
    "help_language_model": ("Falls back to the rule-based stand-in if the model call fails.",
                            "اگر ماڈل سے رابطہ ناکام ہو جائے تو قواعد پر چلنے والا متبادل "
                            "جواب دیتا ہے۔"),
    "toggle_show_form": ("Show the form the model filled", "وہ فارم دکھائیں جو ماڈل نے بھرا"),
    "toggle_show_wind": ("Show wind", "ہوا دکھائیں"),
    "help_show_wind": ("Wind measured at each station, from the EPA's own data. Context only: "
                       "wind moves pollution around, but an arrow never explains a reading.",
                       "ہر اسٹیشن پر ناپی گئی ہوا، EPA کے اپنے ڈیٹا سے۔ یہ صرف پس منظر ہے: "
                       "ہوا آلودگی کو ایک جگہ سے دوسری جگہ لے جاتی ہے، مگر ایک تیر کسی "
                       "ریڈنگ کی وضاحت نہیں کرتا۔"),
    "toggle_city_surface": ("Estimate the whole city", "پورے شہر کا تخمینہ لگائیں"),
    "help_city_surface": ("Paints every square kilometre with an AQI worked out from the "
                          "reporting stations. It is an estimate between monitors, not a "
                          "measurement, and it stops where no station is near enough.",
                          "ہر مربع کلومیٹر کو رپورٹ کرنے والے اسٹیشنوں سے نکالے گئے AQI کے "
                          "رنگ میں دکھاتا ہے۔ یہ مانیٹروں کے درمیان کا تخمینہ ہے، پیمائش "
                          "نہیں، اور جہاں کوئی اسٹیشن کافی قریب نہ ہو وہاں رک جاتا ہے۔"),
    "toggle_alert": ("Alert me above a level", "کسی حد سے اوپر مجھے خبردار کریں"),
    "help_alert": ("Shows a banner while this page is open when a station goes above your "
                   "level. It cannot reach you when the page is closed: nothing is sent "
                   "anywhere.",
                   "جب کوئی اسٹیشن آپ کی مقرر کردہ حد سے اوپر جائے تو یہ صفحہ کھلا ہونے کی "
                   "صورت میں ایک پٹی دکھائی جاتی ہے۔ صفحہ بند ہو تو یہ آپ تک نہیں پہنچ "
                   "سکتی: کچھ بھی کہیں نہیں بھیجا جاتا۔"),
    "label_alert_level": ("Alert level (AQI)", "خبردار کرنے کی حد (AQI)"),
    "help_alert_level": ("Re-arms once the reading falls {points} points back below the level, "
                         "so a reading hovering on the line does not alert over and over.",
                         "جب ریڈنگ اس حد سے {points} پوائنٹ نیچے آ جائے تو یہ دوبارہ فعال ہو "
                         "جاتی ہے، تاکہ حد کے بالکل قریب جھولتی ریڈنگ بار بار خبردار نہ کرے۔"),
    "toggle_3d": ("3D columns", "3D ستون"),
    "help_3d": ("The default map is flat, with the AQI written on every station so it can be "
                "read at a glance. Turn this on for the 3D column view.",
                "عام نقشہ ہموار ہے، ہر اسٹیشن پر AQI لکھا ہوتا ہے تاکہ ایک نظر میں پڑھا جا "
                "سکے۔ 3D ستونوں والے منظر کے لیے یہ آن کریں۔"),
    "btn_start_over": ("Start over", "نئے سرے سے شروع کریں"),
    "help_start_over": ("Forget the previous questions; the next one is read on its own.",
                        "پچھلے سوالات بھلا دیں؛ اگلا سوال اپنے طور پر پڑھا جائے گا۔"),
    "btn_recentre": ("Recentre map", "نقشہ دوبارہ مرکز میں لائیں"),
    "help_recentre": ("Snap the map back to Lahore. Your panning and zooming are kept until "
                      "you press this, so a question never throws away the view you set up "
                      "by hand.",
                      "نقشے کو واپس لاہور پر لے آتا ہے۔ آپ کا کھسکایا اور زوم کیا ہوا منظر "
                      "اس وقت تک قائم رہتا ہے جب تک آپ یہ نہ دبائیں، تاکہ کوئی سوال آپ کے "
                      "ہاتھ سے بنائے ہوئے منظر کو ضائع نہ کرے۔"),
    "mode_live": ("Live data", "لائیو ڈیٹا"),
    "mode_archive": ("History only (no live readings yet)",
                     "صرف ماضی کا ریکارڈ (ابھی کوئی لائیو ریڈنگ نہیں)"),
    "mode_fake": ("FAKE DATA (demo)", "فرضی ڈیٹا (ڈیمو)"),
    "stat_hourly_readings": ("hourly readings", "گھنٹہ وار ریڈنگ"),
    "stat_city_hours": ("city-hours", "شہر-گھنٹے"),
    "stat_daily_history_rows": ("daily history rows", "روزانہ ریکارڈ کی سطریں"),
    "stat_map_tiles": ("Map tiles", "نقشے کی ٹائلیں"),
    "tiles_default": ("default", "طے شدہ"),
    "tiles_carto": ("CARTO", "CARTO"),
    "caption_question_cap": ("Question limit for this session reached (30 per hour); "
                             "answering with the rule-based router.",
                             "اس سیشن کے سوالات کی حد پوری ہو گئی (فی گھنٹہ 30)؛ جواب "
                             "قواعد پر چلنے والے راؤٹر سے دیا جا رہا ہے۔"),

    # ------------------------------------------------------------------ ask bar
    "ask_label": ("Ask about the air", "ہوا کے بارے میں پوچھیں"),
    "ask_placeholder": ("Ask about the air in Lahore or any monitored city, in English or "
                        "Roman Urdu",
                        "لاہور یا کسی بھی زیرِ نگرانی شہر کی ہوا کے بارے میں پوچھیں، انگریزی "
                        "یا رومن اردو میں"),
    "example_1": ("Which Lahore station is worst right now?",
                  "اس وقت لاہور کا کون سا اسٹیشن سب سے خراب ہے؟"),
    "example_2": ("How is the air in Lahore today?", "آج لاہور کی ہوا کیسی ہے؟"),
    "example_3": ("Compare Lahore and Multan this week",
                  "اس ہفتے لاہور اور ملتان کا موازنہ کریں"),
    "example_4": ("kal Lahore ki hawa kaisi hogi?", "کل لاہور کی ہوا کیسی ہوگی؟"),

    # ------------------------------------------------------------------ routing, refusal
    "form_heading": ("View-intent form", "ویو-انٹینٹ فارم"),
    "form_model": ("model", "ماڈل"),
    "form_cached": ("cached", "کیش سے"),
    "refuse_out_of_scope": ("I can only answer about air quality in Pakistan's monitored "
                            "cities. Try, for example: \"Which Lahore station is worst right "
                            "now?\" or \"What is the AQI forecast for Lahore?\"",
                            "میں صرف پاکستان کے زیرِ نگرانی شہروں کی ہوا کے معیار کے بارے "
                            "میں جواب دے سکتا ہوں۔ مثال کے طور پر پوچھیں: ”اس وقت لاہور کا "
                            "کون سا اسٹیشن سب سے خراب ہے؟“ یا ”لاہور کے لیے AQI کی پیش گوئی "
                            "کیا ہے؟“"),

    # ------------------------------------------------------------------ answer card
    "kicker_answer": ("Answer", "جواب"),
    "kicker_nearest_station": ("Nearest measured station", "قریب ترین ناپا گیا اسٹیشن"),
    "kicker_estimated_no_station": ("Estimated, no station in {place}",
                                    "تخمینہ، {place} میں کوئی اسٹیشن نہیں"),
    "estimate_range": ("Likely between {low} and {high} (give or take about {mae} AQI points).",
                       "غالباً {low} اور {high} کے درمیان (کم و بیش {mae} AQI پوائنٹ کا فرق)۔"),
    "estimate_worked_out": ("Worked out from {n} reporting stations, the nearest {km} km away "
                            "({name}).",
                            "{n} رپورٹ کرنے والے اسٹیشنوں سے نکالا گیا، جن میں قریب ترین "
                            "{km} کلومیٹر دور ہے ({name})۔"),
    "estimate_no_station_here": ("No station measures {place} itself.",
                                 "کوئی اسٹیشن خود {place} کی پیمائش نہیں کرتا۔"),
    "expander_estimate_method": ("How this estimate is worked out, and where it is weak",
                                 "یہ تخمینہ کیسے لگایا جاتا ہے، اور یہ کہاں کمزور ہے"),
    "advice_what_to_do": ("What to do", "کیا کریں"),
    "advice_what_to_do_near": ("What to do near {place}", "{place} کے قریب کیا کریں"),
    "expander_earlier": ("Earlier in this conversation ({n})", "اس گفتگو میں پہلے ({n})"),
    "thread_you": ("You:", "آپ:"),

    # ------------------------------------------------------------------ compare / timeline
    "split_this_window": ("This window", "یہ دورانیہ"),
    "split_compared_with": ("Compared with", "جس سے موازنہ کیا گیا"),
    "axis_change_in": ("change in {metric} (positive = worse now)",
                       "{metric} میں تبدیلی (مثبت = اب زیادہ خراب)"),
    "empty_compare_windows": ("Not enough hourly data in one of the two windows yet; the "
                              "archive grows every hour.",
                              "دونوں دورانیوں میں سے کسی ایک کا گھنٹہ وار ڈیٹا ابھی کافی "
                              "نہیں؛ آرکائیو ہر گھنٹے بڑھتا ہے۔"),
    "empty_timeline_window": ("No hourly readings in that window yet.",
                              "اس دورانیے کی ابھی کوئی گھنٹہ وار ریڈنگ نہیں۔"),
    "caption_cleanest_hour": ("Cleanest hour of day in this window: {best} (mean {best_mean}); "
                              "worst: {worst} (mean {worst_mean}).",
                              "اس دورانیے میں دن کا سب سے صاف گھنٹہ: {best} (اوسط "
                              "{best_mean})؛ سب سے خراب: {worst} (اوسط {worst_mean})۔"),
    "tooltip_now": ("now", "ابھی"),
    "tooltip_then": ("then", "اُس وقت"),

    # ------------------------------------------------------------------ headline cards
    "card_worst_now": ("Worst right now", "اس وقت سب سے خراب"),
    "card_cleanest_now": ("Cleanest right now", "اس وقت سب سے صاف"),
    "note_estimated_past_500": ("estimated, past 500", "تخمینہ، 500 سے اوپر"),
    "card_stations_reporting": ("Stations reporting", "رپورٹ کرنے والے اسٹیشن"),
    "stamp_updated": ("Updated {time} PKT", "تازہ کاری {time} PKT"),
    "stamp_no_readings": ("No readings yet", "ابھی کوئی ریڈنگ نہیں"),
    "phrase_latest_reading": ("the latest reading", "تازہ ترین ریڈنگ"),

    # ------------------------------------------------------------------ map and its notes
    "warn_all_stale": ("No columns are drawn because every station's newest stored reading is "
                       "{hours} hours old (last round {when} PKT), past the 3-hour freshness "
                       "cut-off. A stale value is never drawn as though it were live. The "
                       "columns and the ranked bars return on the next successful collection "
                       "round; the app rebuilds its database hourly, so a round collected in "
                       "the last few minutes may need a restart to appear.",
                       "کوئی ستون نہیں بنایا گیا کیونکہ ہر اسٹیشن کی تازہ ترین محفوظ ریڈنگ "
                       "{hours} گھنٹے پرانی ہے (آخری راؤنڈ {when} PKT)، یعنی 3 گھنٹے کی حد "
                       "سے باہر۔ پرانی قدر کو کبھی لائیو بنا کر نہیں دکھایا جاتا۔ ستون اور "
                       "درجہ بند بار اگلے کامیاب کلیکشن راؤنڈ پر واپس آ جائیں گے؛ ایپ اپنا "
                       "ڈیٹابیس ہر گھنٹے دوبارہ بناتی ہے، اس لیے چند منٹ پہلے جمع ہوئے "
                       "راؤنڈ کو ظاہر ہونے کے لیے ری اسٹارٹ درکار ہو سکتا ہے۔"),
    "warn_no_readings_stored": ("No columns are drawn because no station readings are stored "
                                "yet.",
                                "کوئی ستون نہیں بنایا گیا کیونکہ ابھی کسی اسٹیشن کی ریڈنگ "
                                "محفوظ نہیں ہے۔"),
    "warn_no_coordinates": ("No station has coordinates to draw yet.",
                            "ابھی کسی اسٹیشن کے نقشے پر دکھانے کے لیے کوآرڈینیٹس موجود نہیں۔"),
    "caption_data_as_of": ("Data as of {when} PKT · Source: Environmental Protection Agency, "
                           "Punjab · station coordinates as published by the EPA",
                           "ڈیٹا {when} PKT تک · ماخذ: محکمہ تحفظ ماحول پنجاب · اسٹیشنوں کے "
                           "کوآرڈینیٹس وہی جو EPA نے شائع کیے"),
    "caption_city_surface": ("The shaded squares are an estimate for each square kilometre, "
                             "worked out from the {n} reporting stations - an interpolation "
                             "between monitors, not a measurement. Squares stop where no "
                             "station is within 15 km rather than fading into country nobody "
                             "measures. The bright circles are the measured stations.",
                             "رنگین مربع ہر مربع کلومیٹر کا تخمینہ ہیں، جو {n} رپورٹ کرنے "
                             "والے اسٹیشنوں سے نکالا گیا ہے - یہ مانیٹروں کے درمیان کا "
                             "اندازہ ہے، پیمائش نہیں۔ جہاں 15 کلومیٹر کے اندر کوئی اسٹیشن "
                             "نہ ہو وہاں مربع رک جاتے ہیں، تاکہ ایسے علاقے کا رنگ نہ "
                             "دکھایا جائے جسے کوئی نہیں ناپتا۔ روشن دائرے ناپے گئے اسٹیشن "
                             "ہیں۔"),
    "caption_wind": ("Arrows show the direction the wind is blowing, measured at {n} "
                     "station(s); length is proportional to speed. Wind is shown as context "
                     "and is correlation, never cause — it moves pollution around, but "
                     "nothing here attributes a reading to it.",
                     "تیر ہوا کے چلنے کا رخ دکھاتے ہیں، جو {n} اسٹیشن(وں) پر ناپا گیا؛ "
                     "لمبائی رفتار کے تناسب سے ہے۔ ہوا صرف پس منظر کے طور پر دکھائی جاتی "
                     "ہے اور یہ تعلق ہے، سبب نہیں — یہ آلودگی کو ایک جگہ سے دوسری جگہ لے "
                     "جاتی ہے، مگر یہاں کوئی ریڈنگ اس کے کھاتے میں نہیں ڈالی جاتی۔"),
    "caption_wind_none": ("No wind readings stored yet. The EPA's per-station wind arrives "
                          "with each hourly round from 15 October.",
                          "ہوا کی ابھی کوئی ریڈنگ محفوظ نہیں۔ EPA کی فی اسٹیشن ہوا 15 اکتوبر "
                          "سے ہر گھنٹہ وار راؤنڈ کے ساتھ آتی ہے۔"),

    # ------------------------------------------------------------------ ranked panels
    "head_cities_ranked": ("Cities, ranked", "شہر، درجہ بندی کے ساتھ"),
    "empty_city_data": ("No city-level data yet. Run a collection round.",
                        "ابھی شہر کی سطح کا کوئی ڈیٹا نہیں۔ ایک کلیکشن راؤنڈ چلائیں۔"),
    "head_stations_worst_best": ("Stations, worst to best",
                                 "اسٹیشن، سب سے خراب سے سب سے بہتر تک"),
    "caption_past_ceiling": ("{n} station(s) are past the 500 ceiling the portal stops at. "
                             "Those bars are estimated by continuing the top published band "
                             "from the measured concentration; they are not published "
                             "readings.",
                             "{n} اسٹیشن 500 کی اُس حد سے آگے ہیں جہاں پورٹل رک جاتا ہے۔ ان "
                             "کے بار ناپی گئی کثافت سے سب سے اوپر والے شائع شدہ درجے کو "
                             "آگے بڑھا کر تخمینہ لگائے گئے ہیں؛ یہ شائع شدہ ریڈنگ نہیں ہیں۔"),
    "caption_no_recent_data": ("No recent data: ", "حال کا کوئی ڈیٹا نہیں: "),
    "head_cities_worst_best": ("Cities, worst to best", "شہر، سب سے خراب سے سب سے بہتر تک"),
    "caption_city_ranking": ("The ten worst of {n} cities reporting now. The portal ranks "
                             "cities the same way; a city here is the mean of its own "
                             "reporting stations, and a city with nothing reporting is left "
                             "out rather than carried forward.",
                             "اس وقت رپورٹ کرنے والے {n} شہروں میں سے بدترین دس۔ پورٹل بھی "
                             "شہروں کی درجہ بندی اسی طرح کرتا ہے؛ یہاں شہر کی قدر اس کے "
                             "اپنے رپورٹ کرنے والے اسٹیشنوں کی اوسط ہے، اور جس شہر سے کچھ "
                             "رپورٹ نہ ہو اسے پرانی قدر کے ساتھ آگے نہیں بڑھایا جاتا بلکہ "
                             "چھوڑ دیا جاتا ہے۔"),

    # ------------------------------------------------------------------ town-wise table
    "expander_town_table": ("Every station in {city}, worst first",
                            "{city} کا ہر اسٹیشن، سب سے خراب پہلے"),
    "empty_no_stations_registered": ("No stations are registered for this city yet.",
                                     "اس شہر کے لیے ابھی کوئی اسٹیشن درج نہیں۔"),
    "col_rank": ("#", "#"),
    "col_station": ("Station", "اسٹیشن"),
    "col_aqi": ("AQI", "AQI"),
    "col_level": ("Level", "درجہ"),
    "col_pm25": ("PM2.5", "PM2.5"),
    "col_pm10": ("PM10", "PM10"),
    "col_co": ("CO", "CO"),
    "col_so2": ("SO2", "SO2"),
    "col_no2": ("NO2", "NO2"),
    "col_o3": ("O3", "O3"),
    "col_updated": ("Updated", "تازہ کاری"),
    "col_status": ("Status", "حالت"),
    "caption_town_reporting": ("{n} of {total} stations reporting. A station that is not "
                               "reporting keeps its row with no values, instead of "
                               "disappearing from the table.",
                               "{total} میں سے {n} اسٹیشن رپورٹ کر رہے ہیں۔ جو اسٹیشن رپورٹ "
                               "نہیں کر رہا اس کی سطر بغیر قدروں کے باقی رہتی ہے، وہ جدول "
                               "سے غائب نہیں ہوتا۔"),
    "caption_town_ceiling": ("{n} stations are at the published 500 ceiling, so the order "
                             "among those is not known from the published number alone.",
                             "{n} اسٹیشن شائع شدہ 500 کی حد پر ہیں، اس لیے صرف شائع شدہ "
                             "نمبر سے ان کے درمیان ترتیب معلوم نہیں ہوتی۔"),

    # ------------------------------------------------------------------ any place, estimated
    "expander_areas": ("Air at any place in {city}, estimated",
                       "{city} کی کسی بھی جگہ کی ہوا، تخمینہ"),
    "empty_areas": ("No station is reporting, so nothing can be estimated right now.",
                    "کوئی اسٹیشن رپورٹ نہیں کر رہا، اس لیے اس وقت کوئی تخمینہ نہیں لگایا "
                    "جا سکتا۔"),
    "label_find_place": ("Find a place", "کوئی جگہ تلاش کریں"),
    "placeholder_find_place": ("Johar Town, Model Town, Bahria Town...",
                               "جوہر ٹاؤن، ماڈل ٹاؤن، بحریہ ٹاؤن..."),
    "caption_places_count": ("{shown} of {total} places. Worst first.",
                             "{total} میں سے {shown} جگہیں۔ سب سے خراب پہلے۔"),
    "col_place": ("Place", "جگہ"),
    "col_give_or_take": ("Give or take", "کمی بیشی"),
    "help_give_or_take": ("The measured error of this estimate at this level",
                          "اس سطح پر اس تخمینے کی ناپی گئی خطا"),
    "col_nearest_station": ("Nearest station", "قریب ترین اسٹیشن"),
    "col_measured_here": ("Measured here", "یہاں ناپا گیا"),
    "help_km_nearest": ("Distance to the nearest reporting station",
                        "قریب ترین رپورٹ کرنے والے اسٹیشن سے فاصلہ"),
    "caption_areas_method": ("Every figure here is an estimate between the reporting "
                             "stations, not a measurement, except the rows marked measured, "
                             "where a station sits on the place. The error column is what the "
                             "method got wrong on held-out stations at that level.",
                             "یہاں ہر عدد رپورٹ کرنے والے اسٹیشنوں کے درمیان کا تخمینہ ہے، "
                             "پیمائش نہیں؛ سوائے اُن سطروں کے جن پر ”ناپا گیا“ لکھا ہے، "
                             "جہاں اسٹیشن خود اُسی جگہ پر ہے۔ خطا کا خانہ بتاتا ہے کہ اس "
                             "سطح پر یہ طریقہ الگ رکھے گئے اسٹیشنوں پر کتنا غلط رہا۔"),

    # ------------------------------------------------------------------ FAQ
    "expander_faq": ("Common questions, answered from the stored readings",
                     "عام سوالات، محفوظ شدہ ریڈنگ سے دیے گئے جواب"),
    "phrase_no_reading_yet": ("no reading yet", "ابھی کوئی ریڈنگ نہیں"),
    "caption_faq_code_written": ("Every answer here is written by code from the numbers in the "
                                 "archive, never by the language model (design rule 2), so it "
                                 "cannot invent a figure.",
                                 "یہاں ہر جواب آرکائیو کے اعداد سے کوڈ لکھتا ہے، زبان کا "
                                 "ماڈل نہیں (ڈیزائن اصول 2)، اس لیے کوئی عدد گھڑا نہیں جا "
                                 "سکتا۔"),

    # ------------------------------------------------------------------ priority and response
    "head_priority_response": ("Priority and response", "ترجیح اور ردِعمل"),
    "caption_priority_intro": ("Which stations deserve attention first, what the current band "
                               "means for the people living around it, and the arithmetic "
                               "behind one commonly proposed intervention. Every number and "
                               "every sentence below is computed by code from the stored "
                               "readings; none of it is written by the language model (design "
                               "rule 2).",
                               "کون سے اسٹیشن پہلے توجہ کے مستحق ہیں، موجودہ درجے کا اس کے "
                               "ارد گرد رہنے والے لوگوں کے لیے کیا مطلب ہے، اور ایک عام "
                               "تجویز کردہ اقدام کا حساب کتاب۔ نیچے کا ہر عدد اور ہر جملہ "
                               "محفوظ شدہ ریڈنگ سے کوڈ نے نکالا ہے؛ ان میں سے کچھ بھی زبان "
                               "کے ماڈل نے نہیں لکھا (ڈیزائن اصول 2)۔"),
    "tab_station_priority": ("Station priority", "اسٹیشنوں کی ترجیح"),
    "tab_health_response": ("Health response", "صحت کا ردِعمل"),
    "tab_official_advisory": ("Official advisory (Punjab EPA)",
                              "سرکاری ہدایت نامہ (پنجاب EPA)"),
    "tab_scenario": ("Scenario calculator", "منظرنامہ کیلکولیٹر"),
    "severity_critical": ("Critical", "نازک"),
    "severity_high": ("High", "زیادہ"),
    "severity_elevated": ("Elevated", "بلند"),
    "severity_moderate": ("Moderate", "درمیانہ"),
    "severity_low": ("Low", "کم"),
    "severity_unknown": ("Unknown", "نامعلوم"),
    "label_window": ("Window", "دورانیہ"),
    "window_24h": ("Last 24 hours", "گزشتہ 24 گھنٹے"),
    "window_7d": ("Last 7 days", "گزشتہ 7 دن"),
    "window_30d": ("Last 30 days", "گزشتہ 30 دن"),
    "empty_priority_scores": ("No hourly readings stored for the {window}, so no station can "
                              "be scored. The archive grows by one round an hour.",
                              "{window} کی کوئی گھنٹہ وار ریڈنگ محفوظ نہیں، اس لیے کسی "
                              "اسٹیشن کا اسکور نہیں بن سکتا۔ آرکائیو میں ہر گھنٹے ایک "
                              "راؤنڈ کا اضافہ ہوتا ہے۔"),
    "axis_priority_score": ("priority score", "ترجیحی اسکور"),
    "col_score": ("score", "اسکور"),
    "col_severity": ("severity", "شدت"),
    "col_worst_streak": ("worst streak (h)", "سب سے طویل خراب سلسلہ (گھنٹے)"),
    "col_trend_per_day": ("trend (AQI/day)", "رجحان (AQI فی دن)"),
    "col_hours_present": ("hours present", "موجود گھنٹے"),
    "col_data_confidence": ("data confidence", "ڈیٹا پر اعتماد"),
    "warn_provisional": ("Scored on fewer than half the expected hours, so these are "
                         "provisional: ",
                         "متوقع گھنٹوں کے نصف سے بھی کم پر اسکور کیے گئے، اس لیے یہ عارضی "
                         "ہیں: "),
    "caption_silent_stations": ("No readings at all in this window: ",
                                "اس دورانیے میں کوئی ریڈنگ نہیں: "),
    "caption_priority_method": ("Score 0-100 = 50% band severity (share of hours, weighted by "
                                "how bad each band is) + 30% persistence (longest unbroken run "
                                "at AQI 151 or above; 48 h scores full marks) + 20% trend "
                                "(slope of AQI across the window; +20 a day scores full "
                                "marks). Labels: Critical 70+, High 50-69, Elevated 30-49, "
                                "Moderate 15-29, Low below 15. A ranking of the hours actually "
                                "measured, not a verdict on any neighbourhood - a station that "
                                "reported little scores low because it has less evidence "
                                "against it, which is why the data-confidence column sits "
                                "beside the score.",
                                "اسکور 0-100 = 50% درجے کی شدت (گھنٹوں کا حصہ، اس وزن کے "
                                "ساتھ کہ ہر درجہ کتنا برا ہے) + 30% تسلسل (AQI 151 یا اس سے "
                                "اوپر کا سب سے طویل بلا تعطل سلسلہ؛ 48 گھنٹے پر پورے نمبر) "
                                "+ 20% رجحان (دورانیے میں AQI کا جھکاؤ؛ روزانہ +20 پر پورے "
                                "نمبر)۔ عنوانات: نازک 70+، زیادہ 50-69، بلند 30-49، درمیانہ "
                                "15-29، کم 15 سے نیچے۔ یہ اُن گھنٹوں کی درجہ بندی ہے جو "
                                "واقعی ناپے گئے، کسی محلے پر فیصلہ نہیں - جس اسٹیشن نے کم "
                                "رپورٹ کیا اس کا اسکور کم رہتا ہے کیونکہ اس کے خلاف ثبوت ہی "
                                "کم ہے، اسی لیے اسکور کے ساتھ ڈیٹا پر اعتماد کا خانہ بھی "
                                "دیا گیا ہے۔"),
    "empty_no_current_advisory": ("No station is reporting a current AQI, so no advisory can "
                                  "be shown.",
                                  "کوئی اسٹیشن موجودہ AQI رپورٹ نہیں کر رہا، اس لیے کوئی "
                                  "ہدایت نامہ نہیں دکھایا جا سکتا۔"),
    "note_pick_worst": ("Showing the worst-reporting station in Lahore right now.",
                        "اس وقت لاہور کا سب سے خراب رپورٹ کرنے والا اسٹیشن دکھایا جا رہا ہے۔"),
    "note_pick_resolved": ("Showing the station your question resolved to.",
                           "وہ اسٹیشن دکھایا جا رہا ہے جس پر آپ کا سوال ٹھہرا۔"),
    "adv_health_advisory": ("Health advisory.", "صحت کی ہدایت۔"),
    "adv_sensitive_groups": ("Sensitive groups.", "حساس افراد۔"),
    "adv_outdoor_activity": ("Outdoor activity.", "باہر کی سرگرمی۔"),
    "adv_schools": ("Schools.", "اسکول۔"),
    "adv_government_action": ("Government action.", "سرکاری اقدامات۔"),
    "expander_graded_table": ("The whole graded-response table (all seven bands)",
                              "درجہ بہ درجہ ردِعمل کا پورا جدول (ساتوں درجے)"),
    "col_band": ("band", "درجہ"),
    "col_band_cap": ("Band", "درجہ"),
    "col_health_advisory": ("health advisory", "صحت کی ہدایت"),
    "col_sensitive_groups": ("sensitive groups", "حساس افراد"),
    "col_outdoor_activity": ("outdoor activity", "باہر کی سرگرمی"),
    "col_schools": ("schools", "اسکول"),
    "col_government_action": ("government action", "سرکاری اقدامات"),
    "caption_graded_sources": ("Compiled from the Punjab Smog Policy 2023, the National "
                               "Environmental Quality Standards, the WHO Air Quality "
                               "Guidelines 2021 and the Lahore Smog Commission "
                               "recommendations 2023-2024. General public-health guidance tied "
                               "to a band, not medical advice, and not an instruction from any "
                               "authority. The government-action column records what those "
                               "documents recommend at each level; it is not a claim about "
                               "what is being done.",
                               "پنجاب سموگ پالیسی 2023، نیشنل انوائرنمنٹل کوالٹی اسٹینڈرڈز، "
                               "عالمی ادارۂ صحت کی فضائی معیار کی ہدایات 2021 اور لاہور "
                               "سموگ کمیشن کی سفارشات 2023-2024 سے مرتب کیا گیا۔ یہ کسی "
                               "درجے سے جُڑی عام طبی رہنمائی ہے، طبی مشورہ نہیں، اور کسی "
                               "ادارے کا حکم بھی نہیں۔ سرکاری اقدامات کا خانہ یہ بتاتا ہے "
                               "کہ وہ دستاویزات ہر سطح پر کیا سفارش کرتی ہیں؛ یہ دعویٰ نہیں "
                               "کہ عملاً کیا ہو رہا ہے۔"),
    "caption_portal_advisory_intro": ("The Punjab government publishes a health advisory for "
                                      "each AQI band. This is that advisory, adapted, next to "
                                      "what the air is doing right now. It is not medical "
                                      "advice.",
                                      "حکومتِ پنجاب ہر AQI درجے کے لیے صحت کا ہدایت نامہ "
                                      "شائع کرتی ہے۔ یہ وہی ہدایت نامہ ہے، کچھ ترمیم کے "
                                      "ساتھ، اس کے ساتھ کہ اس وقت ہوا کا حال کیا ہے۔ یہ "
                                      "طبی مشورہ نہیں ہے۔"),
    "adv_everyone": ("Everyone", "سب کے لیے"),
    "adv_more_at_risk": ("People more at risk", "زیادہ خطرے میں لوگ"),
    "adv_masks": ("Masks", "ماسک"),
    "empty_advisory_band": ("No station is reporting, so no band is shown. The advisory table "
                            "is below.",
                            "کوئی اسٹیشن رپورٹ نہیں کر رہا، اس لیے کوئی درجہ نہیں دکھایا "
                            "گیا۔ ہدایت نامے کا جدول نیچے ہے۔"),

    # ------------------------------------------------------------------ scenario calculator
    "caption_scenario_intro": ("How many anti-smog guns it would take to cover an area, under "
                               "assumptions you set. This is arithmetic about coverage, not a "
                               "prediction that the air would improve. Published work on "
                               "anti-smog guns in Delhi generally finds limited local effect "
                               "(Gupta et al. 2022). Airlume does not model the effect and "
                               "does not claim one.",
                               "آپ کے مقرر کردہ مفروضوں پر، کسی علاقے کو ڈھانپنے کے لیے "
                               "کتنی اینٹی سموگ گنیں درکار ہوں گی۔ یہ صرف احاطے کا حساب ہے، "
                               "یہ پیش گوئی نہیں کہ ہوا بہتر ہو جائے گی۔ دہلی میں اینٹی "
                               "سموگ گنوں پر شائع شدہ کام عموماً مقامی اثر محدود پاتا ہے "
                               "(Gupta et al. 2022)۔ Airlume اس اثر کا ماڈل نہیں بناتا اور "
                               "نہ ہی اس کا دعویٰ کرتا ہے۔"),
    "label_area": ("Area", "علاقہ"),
    "opt_custom_area": ("Custom area", "اپنی مرضی کا علاقہ"),
    "phrase_selected_area": ("the selected area", "منتخب علاقہ"),
    "label_area_sqkm": ("Area (sq km)", "رقبہ (مربع کلومیٹر)"),
    "expander_assumptions": ("Assumptions - change these; the defaults are placeholders",
                             "مفروضات - انہیں بدلیں؛ طے شدہ قدریں عارضی ہیں"),
    "label_spray_radius": ("Spray radius (m)", "چھڑکاؤ کا دائرہ (میٹر)"),
    "label_overlap": ("Usable area after overlap", "اوورلیپ کے بعد قابلِ استعمال رقبہ"),
    "label_cost_per_unit": ("Cost per unit (PKR)", "فی یونٹ لاگت (روپے)"),
    "label_water": ("Water (litres per hour per unit)", "پانی (فی یونٹ فی گھنٹہ لیٹر)"),
    "label_op_hours": ("Operating hours per day", "روزانہ کام کے گھنٹے"),
    "metric_units_needed": ("Units needed", "درکار یونٹ"),
    "metric_estimated_cost": ("Estimated cost", "تخمینی لاگت"),
    "metric_water_per_day": ("Water per day", "روزانہ پانی"),
    "caption_scenario_method": ("Each unit is taken to cover pi x {radius} m squared x "
                                "{overlap} usable = {area} sq m, and the area is divided by "
                                "that. Cost is a placeholder from Lahore WASA procurement "
                                "2023; radius and water use are manufacturer figures; zone "
                                "areas are approximate, from Lahore Development Authority "
                                "zoning. Change any assumption above and the arithmetic "
                                "follows it. No effectiveness is modelled or implied.",
                                "ہر یونٹ کا احاطہ pi x {radius} میٹر مربع x {overlap} "
                                "قابلِ استعمال = {area} مربع میٹر مانا گیا ہے، اور رقبے کو "
                                "اسی پر تقسیم کیا جاتا ہے۔ لاگت لاہور واسا کی 2023 کی "
                                "خریداری سے لی گئی عارضی قدر ہے؛ دائرہ اور پانی کا خرچ "
                                "بنانے والوں کے بتائے ہوئے ہیں؛ زونوں کے رقبے لاہور "
                                "ڈویلپمنٹ اتھارٹی کی زوننگ سے تقریبی ہیں۔ اوپر کوئی بھی "
                                "مفروضہ بدلیں، حساب اس کے ساتھ بدل جائے گا۔ کسی اثر کا "
                                "ماڈل نہیں بنایا گیا اور نہ اشارہ کیا گیا ہے۔"),

    # ------------------------------------------------------------------ history tabs
    "head_history": ("History", "ماضی کا ریکارڈ"),
    "tab_next_24h": ("Next 24 hours", "اگلے 24 گھنٹے"),
    "tab_last_7_days_hourly": ("Last 7 days by hour", "گزشتہ 7 دن، گھنٹہ وار"),
    "tab_daily_bulletins": ("Daily bulletins (EPD, 2022-2025)",
                            "روزانہ بلیٹن (EPD، 2022-2025)"),
    "tab_replay_day": ("Replay a day", "کسی دن کو دہرائیں"),
    "tab_hourly_readings": ("Hourly readings (our collection)",
                            "گھنٹہ وار ریڈنگ (ہماری اپنی جمع کردہ)"),
    "tab_city_blind": ("Where the city is blind", "شہر کہاں اندھا ہے"),
    "tab_data_quality": ("Data quality", "ڈیٹا کا معیار"),
    "empty_no_forecast": ("No forecast captured yet. Each collection round stores EPA Punjab's "
                          "24-hour forecast and the CAMS model forecast.",
                          "ابھی کوئی پیش گوئی محفوظ نہیں ہوئی۔ ہر کلیکشن راؤنڈ EPA پنجاب کی "
                          "24 گھنٹے کی پیش گوئی اور CAMS ماڈل کی پیش گوئی محفوظ کرتا ہے۔"),
    "src_epa_forecast": ("EPA Punjab forecast", "EPA پنجاب کی پیش گوئی"),
    "src_cams": ("CAMS model (Open-Meteo)", "CAMS ماڈل (Open-Meteo)"),
    "src_punjab_portal": ("Punjab portal", "پنجاب پورٹل"),
    "src_cams_short": ("CAMS model", "CAMS ماڈل"),
    "caption_forecast_issued": ("Issued {when} PKT. These are relayed forecasts, not ours; "
                                "whose they are is always shown.",
                                "{when} PKT پر جاری کی گئی۔ یہ آگے پہنچائی گئی پیش گوئیاں "
                                "ہیں، ہماری اپنی نہیں؛ یہ کس کی ہیں، ہمیشہ بتایا جاتا ہے۔"),
    "empty_no_observed_history": ("No observed history yet, so no forecast of ours is drawn.",
                                  "ابھی ناپا گیا کوئی ریکارڈ نہیں، اس لیے ہماری اپنی کوئی "
                                  "پیش گوئی نہیں دکھائی گئی۔"),
    "caption_grey_lines": ("The thin grey lines are other people's forecasts, relayed "
                           "unchanged.",
                           "باریک سرمئی لکیریں دوسروں کی پیش گوئیاں ہیں، بغیر تبدیلی کے آگے "
                           "دی گئی ہیں۔"),
    "empty_own_forecast": ("Our own forecast is not drawn: the archive does not yet hold the "
                           "21 days of history the model was scored with.",
                           "ہماری اپنی پیش گوئی نہیں دکھائی گئی: آرکائیو میں ابھی وہ 21 دن "
                           "کا ریکارڈ موجود نہیں جس پر ماڈل کا اسکور نکالا گیا تھا۔"),
    "head_lowest_window": ("Lowest predicted window", "سب سے کم پیش گوئی والا دورانیہ"),
    "caption_lowest_window": ("The two consecutive forecast hours with the lowest mean "
                              "predicted AQI, from each source's most recent issue, counting "
                              "only hours still ahead. City-level: neither source forecasts "
                              "individual stations, so no neighbourhood is named.",
                              "ہر ماخذ کی تازہ ترین پیش گوئی میں سے وہ دو مسلسل گھنٹے جن کا "
                              "اوسط متوقع AQI سب سے کم ہے، اور صرف وہ گھنٹے گنے گئے ہیں جو "
                              "ابھی آنے والے ہیں۔ یہ شہر کی سطح پر ہے: کوئی ماخذ انفرادی "
                              "اسٹیشنوں کی پیش گوئی نہیں کرتا، اس لیے کسی محلے کا نام نہیں "
                              "لیا گیا۔"),
    "head_scorecard": ("Forecast scorecard", "پیش گوئی کا اسکور کارڈ"),
    "caption_scorecard_intro": ("error in AQI points against what the stations later recorded, "
                                "next to the two no-skill baselines on the same hours. Skill = "
                                "1 - forecast error / baseline error: above 0 the forecast adds "
                                "information; at or below 0 you could have guessed as well "
                                "from yesterday.",
                                "AQI پوائنٹس میں خطا، اس کے مقابلے میں جو اسٹیشنوں نے بعد "
                                "میں ریکارڈ کیا، اور ساتھ ہی انہی گھنٹوں پر دو بے مہارت "
                                "بنیادی طریقے۔ اسکل = 1 - پیش گوئی کی خطا ÷ بنیادی طریقے کی "
                                "خطا: 0 سے اوپر پیش گوئی کچھ نئی معلومات دیتی ہے؛ 0 یا اس "
                                "سے نیچے آپ کل کے اعداد سے بھی اتنا ہی اندازہ لگا سکتے تھے۔"),
    "col_hours_scored": ("hours scored", "اسکور کیے گئے گھنٹے"),
    "col_mean_abs_error": ("mean abs error", "اوسط مطلق خطا"),
    "col_bias": ("bias", "جھکاؤ"),
    "col_same_hour_yesterday_error": ("same-hour-yesterday error", "کل اسی گھنٹے والی خطا"),
    "col_skill_vs_yesterday": ("skill vs yesterday", "کل کے مقابلے میں اسکل"),
    "col_last_value_error": ("last-value error", "آخری قدر والی خطا"),
    "col_skill_vs_last_value": ("skill vs last value", "آخری قدر کے مقابلے میں اسکل"),
    "phrase_not_yet": ("not yet", "ابھی نہیں"),
    "expander_h2h": ("Which of the two relayed forecasts is actually better?",
                     "آگے دی گئی دونوں پیش گوئیوں میں سے واقعی کون بہتر ہے؟"),
    "empty_h2h": ("Not enough hours forecast by both sources yet to compare them fairly.",
                  "ابھی ایسے گھنٹے کافی نہیں جن کی پیش گوئی دونوں ماخذوں نے کی ہو، اس لیے "
                  "منصفانہ موازنہ نہیں ہو سکتا۔"),
    "caption_h2h": ("Paired on the hours both sources forecast, so neither is helped by an "
                    "easier set of hours. The interval is a bootstrap over whole days; where "
                    "it crosses zero the two are not distinguishable on this much data, "
                    "whatever the point estimate says.",
                    "موازنہ انہی گھنٹوں پر کیا گیا جن کی پیش گوئی دونوں ماخذوں نے کی، تاکہ "
                    "کسی کو آسان گھنٹوں کا فائدہ نہ ملے۔ وقفہ پورے دنوں پر بوٹ اسٹریپ سے "
                    "نکالا گیا ہے؛ جہاں یہ صفر کو پار کرتا ہے، اتنے ڈیٹا پر دونوں میں فرق "
                    "نہیں کیا جا سکتا، نقطہ تخمینہ جو بھی کہے۔"),
    "axis_hours_ahead": ("hours ahead", "آگے کے گھنٹے"),
    "axis_mae_aqi": ("mean abs error (AQI)", "اوسط مطلق خطا (AQI)"),
    "series_forecast": ("forecast", "پیش گوئی"),
    "series_same_hour_yesterday": ("same hour yesterday", "کل کا یہی گھنٹہ"),
    "caption_baselines": ("Baselines: 'same hour yesterday' repeats the city's AQI 24 h before "
                          "the target hour; 'last value' repeats the AQI at the time the "
                          "forecast was issued. A forecast that cannot beat these has no skill "
                          "(plan 4.1).",
                          "بنیادی طریقے: ”کل کا یہی گھنٹہ“ ہدف گھنٹے سے 24 گھنٹے پہلے کا شہر "
                          "کا AQI دہراتا ہے؛ ”آخری قدر“ وہ AQI دہراتی ہے جو پیش گوئی جاری "
                          "ہوتے وقت تھا۔ جو پیش گوئی ان سے بہتر نہ ہو، اس میں کوئی اسکل "
                          "نہیں (پلان 4.1)۔"),

    # ------------------------------------------------------------------ week grid
    "empty_week_grid": ("No hourly readings for the last seven days yet.",
                        "گزشتہ سات دن کی ابھی کوئی گھنٹہ وار ریڈنگ نہیں۔"),
    "metric_now": ("Now", "ابھی"),
    "metric_latest_stored": ("Latest stored", "تازہ ترین محفوظ"),
    "metric_worst_hour_week": ("Worst hour this week", "اس ہفتے کا سب سے خراب گھنٹہ"),
    "metric_cleanest_hour_week": ("Cleanest hour this week", "اس ہفتے کا سب سے صاف گھنٹہ"),
    "metric_hours_captured": ("Hours captured", "حاصل کیے گئے گھنٹے"),
    "phrase_pct_of_week": ("{pct}% of the week", "ہفتے کا {pct}%"),
    "phrase_this_hour_is": ("This hour is", "یہ گھنٹہ"),
    "phrase_latest_hour_is": ("The latest stored hour is", "تازہ ترین محفوظ گھنٹہ"),
    "word_worse_than": ("worse than", "زیادہ خراب"),
    "word_better_than": ("better than", "بہتر"),
    "word_the_same_as": ("the same as", "برابر"),
    "sentence_vs_yesterday": ("{lead} {points} AQI points {word} the same hour the day before "
                              "({value_now} against {value_then}).",
                              "{lead} ایک دن پہلے کے اسی گھنٹے سے {points} AQI پوائنٹ {word} "
                              "ہے ({value_now} کے مقابلے میں {value_then})۔"),
    "caption_heat_grid": ("One cell per hour of Pakistan time. A dashed empty cell is an hour "
                          "with no reading: the archive does not have it, and no value is "
                          "guessed to fill it. The portal's own grid leaves such hours blank "
                          "without saying so, which reads as clean air. Captured {pct}% of the "
                          "{hours} hours in this window.",
                          "پاکستانی وقت کے ہر گھنٹے کے لیے ایک خانہ۔ ٹوٹی لکیروں والا خالی "
                          "خانہ وہ گھنٹہ ہے جس کی کوئی ریڈنگ نہیں: آرکائیو میں وہ موجود "
                          "نہیں، اور اسے بھرنے کے لیے کوئی قدر اندازے سے نہیں ڈالی جاتی۔ "
                          "پورٹل کا اپنا گرڈ ایسے گھنٹے خالی چھوڑ دیتا ہے اور بتاتا نہیں، "
                          "جس سے صاف ہوا کا تاثر ملتا ہے۔ اس دورانیے کے {hours} گھنٹوں میں "
                          "سے {pct}% حاصل ہوئے۔"),

    # ------------------------------------------------------------------ daily bulletins
    "empty_daily_history": ("No daily history loaded.", "روزانہ کا کوئی ریکارڈ لوڈ نہیں ہوا۔"),
    "label_series": ("Series", "سلسلہ"),
    "opt_lahore_average": ("Lahore average (where printed)", "لاہور کی اوسط (جہاں شائع ہوئی)"),
    "empty_series": ("Nothing printed for that series.", "اس سلسلے کے لیے کچھ شائع نہیں ہوا۔"),
    "axis_24h_aqi_pm25": ("24-h AQI (PM2.5)", "24 گھنٹے کا AQI (PM2.5)"),
    "caption_daily_history": ("{n} days · 2020-21 bulletins excluded (different index scale) · "
                              "gap after 2 Dec 2025 until our own collection began",
                              "{n} دن · 2020-21 کے بلیٹن شامل نہیں (انڈیکس کا پیمانہ مختلف "
                              "تھا) · 2 دسمبر 2025 کے بعد سے ہماری اپنی کلیکشن شروع ہونے تک "
                              "خلا"),

    # ------------------------------------------------------------------ replay
    "empty_replay_history": ("No station-level history for the current network.",
                             "موجودہ نیٹ ورک کے لیے اسٹیشن کی سطح کا کوئی ریکارڈ نہیں۔"),
    "label_replay_day": ("Day (slide; defaults to the worst day on record)",
                         "دن (سرکائیں؛ طے شدہ طور پر ریکارڈ کا بدترین دن)"),
    "metric_stations_in_bulletin": ("Stations in that day's bulletin",
                                    "اس دن کے بلیٹن میں شامل اسٹیشن"),
    "caption_replay": ("24-hour PM2.5 AQI from the EPD bulletin of that day. Only the stations "
                       "that exist in today's network are shown; the bulletins also covered "
                       "Town Hall, PKLI, LWMC, FMDRC, PU 2 and EPA HQ.",
                       "اس دن کے EPD بلیٹن سے 24 گھنٹے کا PM2.5 والا AQI۔ صرف وہ اسٹیشن "
                       "دکھائے گئے ہیں جو آج کے نیٹ ورک میں موجود ہیں؛ بلیٹن میں Town Hall، "
                       "PKLI، LWMC، FMDRC، PU 2 اور EPA HQ بھی شامل تھے۔"),

    # ------------------------------------------------------------------ hourly animation
    "range_24h": ("24 hours", "24 گھنٹے"),
    "range_7d": ("7 days", "7 دن"),
    "range_30d": ("30 days", "30 دن"),
    "empty_hourly_window": ("No hourly readings in the last {span}. The cloud collector adds "
                            "one row per station every hour.",
                            "گزشتہ {span} میں کوئی گھنٹہ وار ریڈنگ نہیں۔ کلاؤڈ کلیکٹر ہر "
                            "گھنٹے ہر اسٹیشن کی ایک سطر شامل کرتا ہے۔"),
    "toggle_play": ("Play", "چلائیں"),
    "help_play": ("Steps through the window one collected hour at a time.",
                  "دورانیے میں ایک وقت میں ایک جمع کیا گیا گھنٹہ آگے بڑھاتا ہے۔"),
    "label_scrub": ("Scrub through the collected hours",
                    "جمع کیے گئے گھنٹوں میں آگے پیچھے سرکیں"),
    "caption_hour_of": ("Hour {i} of {n} collected in this window · {when} PKT",
                        "اس دورانیے میں جمع کیے گئے {n} گھنٹوں میں سے {i}واں گھنٹہ · "
                        "{when} PKT"),
    "caption_short_animation": ("Only a few hours are stored so far, so the animation is "
                                "short. It lengthens by one frame an hour as the collector "
                                "runs.",
                                "ابھی صرف چند گھنٹے محفوظ ہیں، اس لیے اینیمیشن مختصر ہے۔ "
                                "کلیکٹر چلتا رہے گا تو ہر گھنٹے ایک فریم بڑھتا جائے گا۔"),

    # ------------------------------------------------------------------ data quality
    "head_data_quality": ("What we know about our own data (plan 1.6)",
                          "ہمارے اپنے ڈیٹا کے بارے میں ہم کیا جانتے ہیں (پلان 1.6)"),
    "caption_data_quality_intro": ("Nothing here is corrected automatically: the archive is the "
                                   "data of record, so every suspect value is flagged and left "
                                   "in place for a human to judge. Uptime is measured over the "
                                   "hours the collector actually ran, never a wall-clock range, "
                                   "so the irregular collection before 15 October is not "
                                   "counted against the stations.",
                                   "یہاں کچھ بھی خود بخود درست نہیں کیا جاتا: آرکائیو ہی "
                                   "ریکارڈ کا ڈیٹا ہے، اس لیے ہر مشتبہ قدر پر نشان لگا کر "
                                   "اسے اپنی جگہ چھوڑ دیا جاتا ہے تاکہ انسان فیصلہ کرے۔ اپ "
                                   "ٹائم اُنہی گھنٹوں پر ناپا جاتا ہے جن میں کلیکٹر واقعی "
                                   "چلا، گھڑی کے پورے دورانیے پر نہیں، اس لیے 15 اکتوبر سے "
                                   "پہلے کی بے ترتیب کلیکشن اسٹیشنوں کے کھاتے میں نہیں "
                                   "ڈالی جاتی۔"),
    "empty_no_readings_collected": ("No readings collected yet.",
                                    "ابھی کوئی ریڈنگ جمع نہیں ہوئی۔"),
    "metric_collected_hours": ("Collected hours", "جمع کیے گئے گھنٹے"),
    "metric_stations_seen": ("Stations seen", "نظر آئے اسٹیشن"),
    "metric_flags_raised": ("Flags raised", "اٹھائے گئے نشانات"),
    "head_station_uptime": ("Station uptime", "اسٹیشن کا اپ ٹائم"),
    "col_hours_reported": ("hours_reported", "رپورٹ کیے گئے گھنٹے"),
    "col_hours_expected": ("hours_expected", "متوقع گھنٹے"),
    "col_uptime_pct": ("uptime %", "اپ ٹائم %"),
    "col_last_seen": ("last seen (PKT)", "آخری بار نظر آیا (PKT)"),
    "head_flags": ("Flags", "نشانات"),
    "col_kind": ("kind", "قسم"),
    "col_when_pkt": ("when (PKT)", "کب (PKT)"),
    "col_detail": ("detail", "تفصیل"),
    "ok_no_flags": ("No gaps, stuck sensors, impossible values or spikes in the stored "
                    "readings.",
                    "محفوظ شدہ ریڈنگ میں کوئی خلا، اٹکا ہوا سینسر، ناممکن قدر یا اچانک "
                    "اچھال نہیں ملا۔"),
    "caption_dq_thresholds": ("Thresholds: a gap is {gap}+ consecutive collected hours with no "
                              "row; a sensor is stuck at {stuck} identical readings in "
                              "consecutive hours; a spike is a one-hour move over {abs} ug/m3 "
                              "and over {sigma}x that station's own usual hourly step. Changes "
                              "measured across a collection gap are never called spikes.",
                              "حدیں: خلا وہ ہے جہاں {gap} یا زیادہ مسلسل جمع شدہ گھنٹوں میں "
                              "کوئی سطر نہ ہو؛ سینسر اٹکا ہوا مانا جاتا ہے جب مسلسل گھنٹوں "
                              "میں {stuck} یکساں ریڈنگ آئیں؛ اچھال وہ ہے جہاں ایک گھنٹے میں "
                              "تبدیلی {abs} ug/m3 سے زیادہ ہو اور ساتھ ہی اس اسٹیشن کے اپنے "
                              "عام گھنٹہ وار فرق سے {sigma} گنا زیادہ ہو۔ کلیکشن کے خلا کے "
                              "آر پار ناپی گئی تبدیلی کو کبھی اچھال نہیں کہا جاتا۔"),

    # ------------------------------------------------------------------ coverage tab
    "metric_mean_distance": ("Mean distance to nearest monitor",
                             "قریب ترین مانیٹر سے اوسط فاصلہ"),
    "help_mean_distance": ("Across the built-up area, about 18 km around the centre",
                           "آبادی والے علاقے میں، مرکز کے گرد تقریباً 18 کلومیٹر تک"),
    "metric_share_beyond_5km": ("Share of the city more than 5 km from a monitor",
                                "شہر کا وہ حصہ جو کسی مانیٹر سے 5 کلومیٹر سے زیادہ دور ہے"),
    "metric_share_within_3km": ("Share within 3 km", "3 کلومیٹر کے اندر کا حصہ"),
    "head_suggested_next_station": ("Suggested next station:", "تجویز کردہ اگلا اسٹیشن:"),
    "caption_suggested_next_station": ("{lat} N, {lon} E - currently {km} km from {nearest}; "
                                       "would cut the city mean by {gain} km.",
                                       "{lat} N، {lon} E - اس وقت {nearest} سے {km} کلومیٹر "
                                       "دور؛ اس سے شہر کی اوسط {gain} کلومیٹر کم ہو جائے گی۔"),
    "head_people_not_ground": ("How many people, not how much ground",
                               "کتنے لوگ، نہ کہ کتنی زمین"),
    "metric_people_in_box": ("People in the Lahore box", "لاہور کے مربع خطے میں لوگ"),
    "metric_people_beyond_5km": ("More than 5 km from a monitor",
                                 "کسی مانیٹر سے 5 کلومیٹر سے زیادہ دور"),
    "metric_within_3km": ("Within 3 km", "3 کلومیٹر کے اندر"),
    "phrase_pct_of_city": ("{pct} of the city", "شہر کا {pct}"),
    "caption_population": ("WorldPop 2025, 1 km cells. Population-weighted mean distance to a "
                           "monitor is {pop_km} km, against {area_km} km measured by area - "
                           "people are a little better covered than the average square "
                           "kilometre, because the monitors sit in the built-up city. The two "
                           "are reported separately because they answer different questions.",
                           "WorldPop 2025، 1 کلومیٹر کے خانے۔ آبادی کے وزن کے ساتھ مانیٹر سے "
                           "اوسط فاصلہ {pop_km} کلومیٹر ہے، جبکہ رقبے کے حساب سے {area_km} "
                           "کلومیٹر - لوگوں کی کوریج اوسط مربع کلومیٹر سے کچھ بہتر ہے، "
                           "کیونکہ مانیٹر آباد شہر میں لگے ہیں۔ دونوں الگ الگ بتائے جاتے "
                           "ہیں کیونکہ یہ مختلف سوالوں کا جواب دیتے ہیں۔"),
    "head_next_five": ("Where the next five should go", "اگلے پانچ کہاں لگنے چاہییں"),
    "tab_by_population": ("By population", "آبادی کے لحاظ سے"),
    "tab_population_sources": ("Population + likely sources", "آبادی + ممکنہ ذرائع"),
    "empty_not_computed": ("Not computed.", "حساب نہیں کیا گیا۔"),
    "note_by_population": ("Ranked purely by the people each site brings within 5 km.",
                           "درجہ بندی صرف اس بنیاد پر کہ ہر جگہ کتنے لوگوں کو 5 کلومیٹر کے "
                           "اندر لاتی ہے۔"),
    "note_population_sources": ("Population blended with closeness to major roads and "
                                "industrial land (weight 0.3), so a monitor sits where "
                                "pollution is produced as well as where people are.",
                                "آبادی کے ساتھ بڑی سڑکوں اور صنعتی زمین کی قربت بھی ملائی "
                                "گئی (وزن 0.3)، تاکہ مانیٹر وہاں بھی ہو جہاں آلودگی پیدا "
                                "ہوتی ہے، نہ صرف وہاں جہاں لوگ ہیں۔"),
    "col_latitude": ("latitude", "عرض بلد"),
    "col_longitude": ("longitude", "طول بلد"),
    "col_people_within_5km": ("people brought within 5 km",
                              "5 کلومیٹر کے اندر آنے والے لوگ"),
    "col_still_beyond_5km": ("still beyond 5 km", "اب بھی 5 کلومیٹر سے باہر"),
    "col_share_beyond_after": ("share beyond 5 km after",
                               "بعد میں 5 کلومیٹر سے باہر رہ جانے والا حصہ"),
    "col_mean_km_before": ("mean km before", "پہلے اوسط کلومیٹر"),
    "col_mean_km_after": ("mean km after", "بعد میں اوسط کلومیٹر"),
    "col_km_major_road": ("km to major road", "بڑی سڑک سے کلومیٹر"),
    "col_km_industry": ("km to industry", "صنعت سے کلومیٹر"),
    "col_km_gained": ("km gained", "حاصل ہوئے کلومیٹر"),
    "col_share_gt5_after": ("share >5 km after", "بعد میں >5 کلومیٹر والا حصہ"),
    "caption_sites_together": ("Together: {people} people brought within 5 km, cutting the "
                               "underserved share from {before} to {after}.",
                               "مجموعی طور پر: {people} لوگ 5 کلومیٹر کے اندر آ جائیں گے، "
                               "اور محروم حصہ {before} سے {after} رہ جائے گا۔"),
    "caption_greedy_population": ("Greedy: pick the best site, update coverage, repeat. Cells "
                                  "on the airport, on military land or in water are excluded, "
                                  "so no site is proposed where a monitor could not stand. "
                                  "Recommended for consideration, never an official siting "
                                  "plan - this is a coverage heuristic and ignores pollution "
                                  "gradients, the EPA's own siting rules and land access. "
                                  "Population: WorldPop (CC BY 4.0). Land use: OpenStreetMap "
                                  "contributors (ODbL).",
                                  "طریقہ: سب سے بہتر جگہ چنیں، کوریج کو تازہ کریں، پھر یہی "
                                  "دہرائیں۔ ہوائی اڈے، فوجی زمین اور پانی والے خانے شامل "
                                  "نہیں، تاکہ ایسی جگہ تجویز نہ ہو جہاں مانیٹر لگ ہی نہ "
                                  "سکے۔ یہ غور کے لیے تجویز ہے، کوئی سرکاری منصوبہ نہیں - "
                                  "یہ صرف کوریج کا تخمینی طریقہ ہے اور آلودگی کے فرق، EPA "
                                  "کے اپنے اصولوں اور زمین تک رسائی کو نظر انداز کرتا ہے۔ "
                                  "آبادی: WorldPop (CC BY 4.0)۔ زمین کا استعمال: "
                                  "OpenStreetMap کے معاونین (ODbL)۔"),
    "head_same_five_by_area": ("The same five chosen by area instead (for comparison)",
                               "وہی پانچ، اس بار رقبے کے لحاظ سے چنے گئے (موازنے کے لیے)"),
    "caption_area_five": ("Greedy: pick the best site, update coverage, repeat. Together the "
                          "five would cut the mean distance from {before} km to {after} km, "
                          "and the share of the built-up area more than 5 km from a monitor "
                          "from {share_before} to {share_after}. The gain per station falls "
                          "from {gain_first} km to {gain_last} km, which is the result worth "
                          "reporting rather than the coordinates themselves. Recommended for "
                          "consideration, not a siting plan. These maximise area coverage: "
                          "population is not counted yet, and river, airport and "
                          "restricted-land exclusions are not applied, so a point may fall "
                          "somewhere unusable.",
                          "طریقہ: سب سے بہتر جگہ چنیں، کوریج کو تازہ کریں، پھر یہی دہرائیں۔ "
                          "یہ پانچوں مل کر اوسط فاصلہ {before} کلومیٹر سے {after} کلومیٹر "
                          "تک لے آئیں گے، اور آباد علاقے کا وہ حصہ جو کسی مانیٹر سے 5 "
                          "کلومیٹر سے زیادہ دور ہے {share_before} سے {share_after} رہ جائے "
                          "گا۔ فی اسٹیشن فائدہ {gain_first} کلومیٹر سے گر کر {gain_last} "
                          "کلومیٹر ہو جاتا ہے، اور بتانے کے قابل نتیجہ یہی ہے، نہ کہ "
                          "کوآرڈینیٹس خود۔ یہ غور کے لیے تجویز ہے، کوئی منصوبہ نہیں۔ یہ "
                          "رقبے کی کوریج کو زیادہ سے زیادہ کرتے ہیں: آبادی ابھی شامل نہیں، "
                          "اور دریا، ہوائی اڈے اور ممنوعہ زمین کی پابندیاں لاگو نہیں، اس "
                          "لیے کوئی نقطہ ایسی جگہ بھی آ سکتا ہے جہاں مانیٹر لگانا ممکن "
                          "نہ ہو۔"),
    "caption_coverage_colour": ("Colour = distance from each 1 km cell to the nearest EPA "
                                "station (teal close, orange far). No air-quality value is "
                                "shown for places without a monitor; this map shows where "
                                "measurement is missing, not what the air is like there. "
                                "Station coordinates as published by the EPA.",
                                "رنگ = ہر 1 کلومیٹر خانے سے قریب ترین EPA اسٹیشن کا فاصلہ "
                                "(سبزی مائل نیلا قریب، نارنجی دور)۔ جہاں مانیٹر نہیں، وہاں "
                                "ہوا کے معیار کی کوئی قدر نہیں دکھائی جاتی؛ یہ نقشہ بتاتا "
                                "ہے کہ پیمائش کہاں موجود نہیں، یہ نہیں کہ وہاں ہوا کیسی "
                                "ہے۔ اسٹیشنوں کے کوآرڈینیٹس وہی جو EPA نے شائع کیے۔"),

    # ------------------------------------------------------------------ footer and spinners
    "caption_footer": ("Student project (UMT, DS494 / CC425). Not an official source. Punjab "
                       "EPA bands: Good 0-50 · Satisfactory 51-100 · Moderate 101-150 · "
                       "Unhealthy for sensitive groups 151-200 · Unhealthy 201-300 · Very "
                       "unhealthy 301-400 · Hazardous 401-500.",
                       "طالب علموں کا پروجیکٹ (UMT، DS494 / CC425)۔ یہ سرکاری ماخذ نہیں۔ "
                       "پنجاب EPA کے درجے: اچھا 0-50 · تسلی بخش 51-100 · معتدل 101-150 · "
                       "حساس افراد کے لیے غیر صحت بخش 151-200 · غیر صحت بخش 201-300 · بہت "
                       "غیر صحت بخش 301-400 · خطرناک 401-500۔"),
    "spinner_fitting_forecast": ("Fitting our forecast", "ہماری پیش گوئی تیار ہو رہی ہے"),
    "spinner_city_surface": ("Estimating the rest of the city",
                             "باقی شہر کا تخمینہ لگایا جا رہا ہے"),
    "spinner_areas": ("Estimating every neighbourhood", "ہر محلے کا تخمینہ لگایا جا رہا ہے"),
}

# Keys whose Urdu value is deliberately the same text as the English: a term Pakistani
# readers normally read in Latin script, or a symbol. These are not a translation gap, and
# `same_as_english()` must not report them. Reasons are in
# docs/ui/urdu-strings-2026-12-04.md.
INTENTIONALLY_UNTRANSLATED: frozenset[str] = frozenset({
    "app_name",      # product name
    "tiles_carto",   # vendor name
    "col_rank",      # "#"
    "col_aqi", "word_aqi",
    "col_pm25", "word_pm25",
    "col_pm10", "word_pm10",
    "col_co", "col_so2", "col_no2", "col_o3",
})

LANGUAGES: tuple[str, ...] = ("en", "ur")

LABELS: dict[str, dict[str, str]] = {
    "en": {k: v[0] for k, v in CATALOGUE.items()},
    "ur": {k: v[1] for k, v in CATALOGUE.items()},
}
RTL = {"ur"}


def t(key: str, lang: str = "en") -> str:
    """Label for `key` in `lang`; English if the language or key is missing.

    Falls back in one direction only: requested language -> English -> the key itself (so a
    key that exists in no language is visible in a test rather than raising at render time).
    """
    return LABELS.get(lang, {}).get(key) or LABELS["en"].get(key) or key


def direction(lang: str = "en") -> str:
    """Writing direction for a language: "rtl" for Urdu, "ltr" for everything else."""
    return "rtl" if lang in RTL else "ltr"


def missing(lang: str) -> tuple[str, ...]:
    """Keys with no usable text in `lang` (absent, empty or whitespace), in catalogue order.

    An unknown language reports every key as missing, which is the honest answer: nothing
    in it is translated.
    """
    table = LABELS.get(lang, {})
    return tuple(k for k in CATALOGUE if not str(table.get(k, "")).strip())


def same_as_english(lang: str) -> tuple[str, ...]:
    """Keys whose `lang` text is still the English string and is not meant to be.

    This is the silent failure mode of a translation table: a key that was copied and never
    translated looks finished on the page. `INTENTIONALLY_UNTRANSLATED` is excluded.
    """
    table = LABELS.get(lang, {})
    return tuple(k for k in CATALOGUE
                 if k not in INTENTIONALLY_UNTRANSLATED
                 and table.get(k) == LABELS["en"][k])


def report(lang: str) -> dict[str, object]:
    """One dictionary describing how complete `lang` is, for a test or a status panel."""
    gaps, copies = missing(lang), same_as_english(lang)
    total = len(CATALOGUE)
    return {
        "language": lang,
        "direction": direction(lang),
        "total": total,
        "translated": total - len(gaps) - len(copies),
        "missing": gaps,
        "same_as_english": copies,
        "intentionally_untranslated": tuple(sorted(INTENTIONALLY_UNTRANSLATED)),
        "reviewed_by_native_speaker": False,
    }
