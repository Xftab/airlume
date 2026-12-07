"""The bilingual label catalogue (4 Dec 2026).

What these tests protect:

* the two languages never drift apart key-wise, and no key is blank;
* no Urdu value is quietly left as the English string (the silent failure of a
  translation table), except the terms listed as deliberately Latin-script;
* `t()` falls back to English for a key a language lacks, and never raises;
* the seven Punjab band names round-trip through `t()` in both languages;
* `direction()` is right, and the gap helpers actually report a gap;
* digits and `{placeholders}` survive translation;
* the doc that carries the translation decisions exists, covers every key and still
  says the Urdu has not been reviewed by a native speaker.
"""

import re
from pathlib import Path

import pytest

from airlume.app.labels import (
    CATALOGUE,
    INTENTIONALLY_UNTRANSLATED,
    LABELS,
    LANGUAGES,
    RTL,
    direction,
    missing,
    report,
    same_as_english,
    t,
)
from airlume.aqi import PUNJAB_BANDS

DOC = Path(__file__).resolve().parents[1] / "docs" / "ui" / "urdu-strings-2026-12-04.md"
URDU_SCRIPT = re.compile(r"[؀-ۿ]")
URDU_INDIC_DIGITS = re.compile(r"[٠-٩۰-۹]")
PLACEHOLDER = re.compile(r"{(\w+)}")


# ---------------------------------------------------------------- completeness
def test_every_key_exists_in_both_languages():
    assert set(LABELS["en"]) == set(LABELS["ur"]) == set(CATALOGUE)
    assert set(LANGUAGES) == set(LABELS)
    assert len(CATALOGUE) >= 120, "the catalogue should cover the whole interface"


def test_no_label_is_blank_in_either_language():
    for lang in LANGUAGES:
        assert missing(lang) == (), f"{lang} has blank labels: {missing(lang)}"


def test_the_original_c4_keys_still_work():
    # Keys that existed before the catalogue was extended; nothing was renamed.
    for key in ("now", "forecast", "trends", "stations", "map", "advisory", "near_me",
                "share", "reporting", "updated", "not_reporting", "no_monitor",
                "general_public", "vulnerable"):
        assert key in CATALOGUE
        assert t(key, "ur") != t(key, "en")


# ---------------------------------------------------------------- real translations
def test_no_urdu_value_is_accidentally_the_english_string():
    assert same_as_english("ur") == (), (
        "these keys are still English in the Urdu table; translate them or list them in "
        f"INTENTIONALLY_UNTRANSLATED: {same_as_english('ur')}")


def test_terms_left_in_latin_script_are_declared_and_really_identical():
    assert INTENTIONALLY_UNTRANSLATED <= set(CATALOGUE)
    for key in INTENTIONALLY_UNTRANSLATED:
        assert LABELS["ur"][key] == LABELS["en"][key], key


def test_every_translated_value_is_in_urdu_script():
    for key, (_en, ur) in CATALOGUE.items():
        if key in INTENTIONALLY_UNTRANSLATED:
            continue
        assert URDU_SCRIPT.search(ur), f"{key} is not in Urdu script (Roman Urdu is not Urdu)"


def test_numerals_are_western_digits_and_survive_translation():
    for key, (en, ur) in CATALOGUE.items():
        assert not URDU_INDIC_DIGITS.search(ur), (
            f"{key} uses Urdu-Indic digits; the catalogue is ASCII digits throughout, "
            "see docs/ui/urdu-strings-2026-12-04.md")
        assert sorted(re.findall(r"[0-9]+", en)) == sorted(re.findall(r"[0-9]+", ur)), (
            f"{key} lost or gained a number in translation")


def test_no_label_carries_markdown_emphasis():
    # The app wraps the pseudo-headings and the emphasised clauses in ** itself; the
    # catalogue holds words. Emphasis does not fall on the same words in Urdu, and a **
    # on the boundary of an Urdu run and a Latin run renders badly.
    for lang in LANGUAGES:
        for key, value in LABELS[lang].items():
            assert "**" not in value, f"{key} ({lang}) carries markdown emphasis"


def test_placeholders_survive_translation():
    for key, (en, ur) in CATALOGUE.items():
        assert set(PLACEHOLDER.findall(en)) == set(PLACEHOLDER.findall(ur)), (
            f"{key} does not carry the same {{placeholders}} in both languages")


# ---------------------------------------------------------------- lookup and fallback
def test_t_returns_the_asked_language():
    assert t("card_worst_now", "en") == "Worst right now"
    assert t("card_worst_now", "ur") == CATALOGUE["card_worst_now"][1]


def test_t_falls_back_to_english_for_an_unknown_language():
    assert t("card_worst_now", "fr") == "Worst right now"
    assert t("card_worst_now") == "Worst right now"


def test_t_does_not_raise_or_show_a_key_that_has_english(monkeypatch):
    # A key present in English but not yet in Urdu must render the English, not the key
    # and not an exception - and the gap must be visible through missing().
    ur = dict(LABELS["ur"])
    del ur["card_worst_now"]
    monkeypatch.setitem(LABELS, "ur", ur)
    assert t("card_worst_now", "ur") == "Worst right now"
    assert "card_worst_now" in missing("ur")
    assert report("ur")["translated"] == len(CATALOGUE) - 1


def test_t_on_a_key_nobody_defined_returns_the_key_instead_of_raising():
    assert t("no_such_key_anywhere") == "no_such_key_anywhere"
    assert t("no_such_key_anywhere", "ur") == "no_such_key_anywhere"


def test_an_unknown_language_is_reported_as_wholly_untranslated():
    r = report("fr")
    assert r["missing"] == tuple(CATALOGUE) and r["translated"] == 0
    assert missing("fr") == tuple(CATALOGUE)


# ---------------------------------------------------------------- bands
def test_the_seven_band_names_round_trip():
    assert len(PUNJAB_BANDS) == 7
    urdu = []
    for band in PUNJAB_BANDS:
        assert band.label in CATALOGUE, f"{band.label} has no label key"
        assert t(band.label, "en") == band.label
        u = t(band.label, "ur")
        assert u != band.label and URDU_SCRIPT.search(u), band.label
        urdu.append(u)
    assert len(set(urdu)) == 7, "two bands share an Urdu name; they must stay distinguishable"


def test_the_band_names_in_the_footer_are_the_same_words_as_the_bands():
    footer = t("caption_footer", "ur")
    for band in PUNJAB_BANDS:
        assert t(band.label, "ur") in footer, band.label


def test_severity_labels_are_separate_keys_from_the_band_called_moderate():
    # The priority table and the band table both say "Moderate" in English but mean
    # different things, so they get their own keys.
    assert t("severity_moderate", "en") == t("Moderate", "en") == "Moderate"
    assert t("severity_moderate", "ur") != t("Moderate", "ur")


# ---------------------------------------------------------------- direction
@pytest.mark.parametrize("lang,expected", [("ur", "rtl"), ("en", "ltr"), ("fr", "ltr"),
                                           ("", "ltr")])
def test_direction(lang, expected):
    assert direction(lang) == expected


def test_direction_matches_the_rtl_set_and_the_report():
    assert RTL == {"ur"}
    assert report("ur")["direction"] == "rtl" and report("en")["direction"] == "ltr"


# ---------------------------------------------------------------- app coverage
def test_the_tab_names_the_page_test_pins_are_in_the_catalogue():
    english = set(LABELS["en"].values())
    for label in ("Next 24 hours", "Last 7 days by hour", "Official advisory (Punjab EPA)",
                  "Station priority", "Health response"):
        assert label in english, f"{label} is on the page but has no label key"


def test_the_refusal_and_the_empty_states_are_translated():
    for key in ("refuse_out_of_scope", "stamp_no_readings", "empty_city_data",
                "empty_timeline_window", "warn_no_readings_stored", "empty_no_forecast",
                "empty_no_readings_collected"):
        assert URDU_SCRIPT.search(t(key, "ur")), key


# ---------------------------------------------------------------- the doc
def test_the_doc_exists_and_covers_every_key():
    assert DOC.exists(), "docs/ui/urdu-strings-2026-12-04.md is missing"
    text = DOC.read_text(encoding="utf-8")
    absent = [k for k in CATALOGUE if f"`{k}`" not in text]
    assert not absent, f"keys missing from the doc: {absent[:10]}"


def test_the_doc_still_says_the_urdu_is_unreviewed():
    text = DOC.read_text(encoding="utf-8").lower()
    assert "not been reviewed by a native speaker" in text
    assert report("ur")["reviewed_by_native_speaker"] is False
