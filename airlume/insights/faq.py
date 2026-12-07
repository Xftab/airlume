"""City FAQ: fixed, sourced copy plus sentences written by code from the numbers.

The portal's Lahore page carries an FAQ (today's AQI, worst area, update frequency, the
scale). This one answers the same questions and adds the two Airlume-specific ones a
reader of this app needs: why several stations can show exactly 500, and what is measured
versus modelled. No sentence is written by the language model (design rule 2).
"""

from __future__ import annotations

import pandas as pd

from airlume.aqi import PUNJAB_BANDS, band_for


def _bands_sentence() -> str:
    return "; ".join(f"{b.label} {b.lo}-{b.hi}" for b in PUNJAB_BANDS)


def faq_items(city: str, table: pd.DataFrame, when_label: str) -> list[tuple[str, str]]:
    """`table` is `station_table.town_table(...)` for `city`."""
    rep = table[table["status"] == "reporting"] if not table.empty else table
    n_rep, n_all = len(rep), len(table)
    if n_rep:
        worst = rep.sort_values("aqi", ascending=False).iloc[0]
        cur = (f"{city}: the highest of {n_rep} reporting stations is {int(worst['aqi'])} "
               f"({band_for(int(worst['aqi'])).label.lower()}) at {worst['station']}, "
               f"last updated {when_label}.")
        at_ceiling = int(rep["at_ceiling"].sum())
        worst_a = (f"{worst['station']} has the highest reading right now"
                   + (f", but {at_ceiling} stations are at the 500 ceiling, so the order among them is not known."
                      if at_ceiling > 1 else "."))
    else:
        cur = f"{city}: no station is reporting right now."
        worst_a = "No station is reporting, so no area can be named."
    return [
        (f"What is the air quality in {city} now?", cur),
        ("Which area is worst?", worst_a),
        ("How many stations are reporting?", f"{n_rep} of {n_all} stations in {city}."),
        ("How often is it updated?",
         "The Punjab EPA stations publish hourly. Airlume stores each hour it manages to collect, "
         "and shows the hour of the reading, not the time you opened the page."),
        ("What do the colours and bands mean?", _bands_sentence() + ". These are the Punjab EPA's names and ranges."),
        ("Why can several stations show exactly 500?",
         "The portal's index stops at 500. When the concentrations behind it are higher, many "
         "stations show the same 500 and look tied. Airlume marks these readings and, where the "
         "concentrations allow, shows a labelled estimate above 500 instead."),
        ("Is this measured or modelled?",
         "Station readings are measured by the Punjab EPA's monitors. Forecasts are modelled and "
         "are labelled with the source and its past error. Places without a monitor get no value."),
        ("Is this medical advice?",
         "No. It is general public-health information tied to the air-quality band. If you have a "
         "heart or lung condition, ask your doctor which precautions suit you."),
    ]
