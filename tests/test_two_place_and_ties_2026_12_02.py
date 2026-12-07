"""The two-place comparison and the saturated-tie bugs found on 2 December 2026.

Three faults, reported from the running app on 2 Dec and all visible in one
screenshot of eleven Lahore stations during heavy smog:

1. "compare aqi of dha phase 6 and multan road" was answered with the plain
   Lahore city figure. The form holds one `city`, one `area` inside it and one
   `other_city`; there is no second area, so the question could not be
   represented and was silently replaced by a different one.
2. "compare aqi of dha phase 6 and narowal" was answered "Lahore: 455 ·
   Narowal: 190". `answer.py` sends anything with `compare_city_id` down the
   city-level branch, which never reads `station_id`, so the station became its
   city without saying so.
3. Seven stations read exactly 500 (the index saturates), and the KPI card and
   the answer sentence named different ones as worst, because one used `idxmax`
   and the other a non-stable `sort_values`.

1 and 2 are now refused with a sentence that says what can be asked instead;
the second area is a schema change and is deliberately not attempted here.
3 is fixed by a tie-break both callers share.
"""

from __future__ import annotations

import pandas as pd
import pytest

from airlume.aqi import sub_index
from airlume.nl.answer import pick_extreme
from airlume.nl.resolve import ResolveError, resolve
from airlume.nl.schema import ViewIntent


# --- 1 and 2: the app says so instead of answering something else ------------

def test_two_areas_of_one_city_are_refused_by_name(registry):
    intent = ViewIntent(city="Lahore", area="DHA Phase 6")
    with pytest.raises(ResolveError) as e:
        resolve(intent, registry, question="compare aqi of dha phase 6 and multan road")
    msg = str(e.value)
    assert "DHA Phase 6" in msg and "Multan Road" in msg
    assert "DHA Phase 6 and Multan Road" in msg   # named in the order written


def test_area_against_a_city_is_refused_rather_than_widened(registry):
    intent = ViewIntent(city="Lahore", area="DHA Phase 6",
                        compare_to="other_city", other_city="Narowal")
    with pytest.raises(ResolveError) as e:
        resolve(intent, registry, question="compare aqi of dha phase 6 and narowal")
    msg = str(e.value)
    assert "DHA Phase 6" in msg and "Narowal" in msg


@pytest.mark.parametrize("fields,question", [
    (dict(city="Lahore", area="DHA Phase 6"), "what is the aqi at dha phase 6"),
    (dict(city="Lahore", compare_to="other_city", other_city="Narowal"),
     "compare lahore and narowal"),
    (dict(city="Lahore", aggregation="max"), "which lahore station is worst right now?"),
    (dict(city="Lahore", area="GT Road", compare_to="yesterday"),
     "is gt road better than yesterday?"),
])
def test_legitimate_questions_still_resolve(registry, fields, question):
    assert resolve(ViewIntent(**fields), registry, question=question) is not None


def test_question_text_is_optional(registry):
    """Scripts and the 276 existing tests call resolve() without it."""
    r = resolve(ViewIntent(city="Lahore", area="DHA Phase 6"), registry)
    assert r.station_id == "LHR-DHA6"


# --- 3: one tie-break, shared by the sentence and the card -------------------

def _saturated_frame() -> pd.DataFrame:
    return pd.DataFrame({
        "station_id": ["LHR-GT", "LHR-SHD", "LHR-MR", "LHR-DHA6", "LHR-WB"],
        "name": ["GT Road", "Shahdara", "Multan Road", "DHA Phase 6", "Wagha Border"],
        "aqi": [500.0, 500.0, 500.0, 500.0, 301.0],
    })


def test_tie_is_broken_by_name_not_by_row_order():
    df = _saturated_frame()
    assert pick_extreme(df, "aqi", df["name"], worst=True)["name"] == "DHA Phase 6"
    assert pick_extreme(df, "aqi", df["name"], worst=False)["name"] == "Wagha Border"


def test_same_answer_whatever_order_the_rows_arrive_in():
    df = _saturated_frame()
    for seed in range(8):
        d = df.sample(frac=1, random_state=seed)
        assert pick_extreme(d, "aqi", d["name"], worst=True)["name"] == "DHA Phase 6"
        assert pick_extreme(d, "aqi", d["name"], worst=False)["name"] == "Wagha Border"


def test_returns_a_row_even_when_the_frame_index_repeats():
    df = _saturated_frame().set_index(pd.Index([0] * 5))
    picked = pick_extreme(df, "aqi", df["name"], worst=True)
    assert isinstance(picked, pd.Series) and picked["name"] == "DHA Phase 6"


# --- the three table edits from the 28 Nov audit (file 22 section 4.3) -------

def test_pm25_top_band_is_350_to_450():
    """Fitted on 39 PM2.5-dominant readings, 39 of 39 exact; was 350.1-500.0."""
    assert sub_index("pm25", 350.1) == 401
    assert sub_index("pm25", 450.0) == 500
    assert sub_index("pm25", 446.83) == 497


def test_co_and_so2_use_the_published_annexure_iv_bands():
    """The placeholders put the NEQS limit at AQI 50 instead of 100, so read half."""
    assert sub_index("co", 5.0) == 100      # NEQS 8-hour limit
    assert sub_index("co", 10.0) == 200     # was 100 under the placeholder
    assert sub_index("so2", 120.0) == 100   # NEQS 24-hour limit
    assert sub_index("so2", 1600.0) == 400


def test_above_the_published_table_gases_are_still_refused():
    assert sub_index("co", 45.0) is None
    assert sub_index("so2", 1700.0) is None


def test_the_500_ceiling_is_still_there_and_is_not_this_fix():
    """Both the portal and this code stop at 500; the agency's own reports have
    printed 666. Showing a number above the ceiling is a separate decision and
    is not made here -- this test exists so the limit is not mistaken for fixed."""
    assert sub_index("pm25", 9999) == 500


# --- the 500 ceiling: estimated above it, and ranked on the estimate ---------

from datetime import datetime, timezone                       # noqa: E402
from zoneinfo import ZoneInfo                                 # noqa: E402

import pandas as pd                                           # noqa: E402

from airlume.aqi import aqi_estimate, estimate_above_ceiling  # noqa: E402
from airlume.nl.answer import answer                          # noqa: E402
from airlume.nl.stub_router import route                      # noqa: E402
from airlume.pipeline.store import Store                      # noqa: E402

_TS = datetime(2026, 12, 2, 4, tzinfo=timezone.utc)
_NOW = datetime(2026, 12, 2, 9, 30, tzinfo=ZoneInfo("Asia/Karachi"))

# The real 09:00 PKT readings of 2 Dec 2026, three of the eleven stations.
_REAL = [
    ("LHR-SHD",  513.00, 856.60, 500),   # estimates to about 705
    ("LHR-DHA6", 449.72, 656.48, 500),   # estimates to about 506
    ("LHR-WB",   250.62, 414.37, 301),   # below the ceiling
]


def _saturated_store(tmp_path) -> Store:
    s = Store(tmp_path / "ceiling.duckdb")
    s.upsert_readings(pd.DataFrame([
        {"station_id": sid, "ts": _TS, "pm25": pm25, "pm10": pm10,
         "aqi": aqi, "aqi_computed": aqi, "source": "punjab_epa"}
        for sid, pm25, pm10, aqi in _REAL
    ]))
    return s


def test_estimate_recovers_the_spread_the_ceiling_hides():
    """Six Lahore stations read 500 on 2 Dec; they were ~200 points apart."""
    assert aqi_estimate(513.00, 856.60)[0] == 705
    assert aqi_estimate(449.72, 656.48)[0] == 506
    assert aqi_estimate(250.62, 414.37) == (None, None)   # below the ceiling


def test_estimate_is_refused_beyond_the_plausibility_bound():
    """Twice the top band edge. The archive's PM10 of 1821 is a suspected spike."""
    assert estimate_above_ceiling("pm10", 1300.0) is not None
    assert estimate_above_ceiling("pm10", 1821.0) is None
    assert estimate_above_ceiling("pm25", 791.0) is not None   # archive maximum
    assert estimate_above_ceiling("pm25", 901.0) is None


def test_gases_are_never_estimated_above_their_last_fitted_band():
    for gas in ("co", "so2", "o3", "no2"):
        assert estimate_above_ceiling(gas, 10_000.0) is None


def test_only_the_current_portal_table_is_estimated():
    assert estimate_above_ceiling("pm25", 600.0, "pk_portal_v1") is None


def test_the_worst_station_is_the_worst_one_not_the_first_tied_one(tmp_path, registry):
    """Both stations publish 500; Shahdara is ~200 points worse and must be named."""
    s = _saturated_store(tmp_path)
    q = resolve(route("Where is the air worst in Lahore right now?"), registry, _NOW)
    a = answer(q, s, registry, now=_NOW)
    assert "Shahdara" in a
    assert a.index("Shahdara") < a.index("Wagha Border")
    assert "705" in a and "estimated" in a


def test_the_sentence_says_the_figure_is_an_estimate(tmp_path, registry):
    s = _saturated_store(tmp_path)
    q = resolve(route("Where is the air worst in Lahore right now?"), registry, _NOW)
    a = answer(q, s, registry, now=_NOW)
    assert "500 ceiling" in a


def test_the_capped_value_is_still_what_the_portal_published(tmp_path, registry):
    """W1 is scored against the portal, which caps. The estimate is display only."""
    from airlume.aqi import aqi_from_concentrations
    assert aqi_from_concentrations(513.00, 856.60)[0] == 500
