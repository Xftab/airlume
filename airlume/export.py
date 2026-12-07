"""CSV export of what is on screen (C6), behind a permission gate.

The EPA has not confirmed that raw readings may be redistributed (docs: the 4 Nov reply is
still [pending]). Until the project sets `REDISTRIBUTION_CONFIRMED = True` after that
answer, `export_allowed()` is False and the app must not offer a download. The CSV carries
an attribution header and a notice, and neutralises spreadsheet formulas.
"""

from __future__ import annotations

import io

import pandas as pd

REDISTRIBUTION_CONFIRMED = False

ATTRIBUTION = ("Source: Punjab Environmental Protection Agency station data via aqi.punjab.gov.pk, "
               "collected by Airlume (UMT). Not an official publication. AQI as published by the portal; "
               "readings can be revised.")


def export_allowed() -> bool:
    return REDISTRIBUTION_CONFIRMED


def _safe(v):
    """Stop a cell being read as a formula by Excel or Sheets."""
    if isinstance(v, str) and v[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + v
    return v


def to_csv(df: pd.DataFrame, columns: list[str] | None = None) -> str:
    if not export_allowed():
        raise PermissionError("Raw-data export is off until the EPA confirms redistribution.")
    d = df[columns] if columns else df
    d = d.copy()
    for c in d.columns:
        if not pd.api.types.is_numeric_dtype(d[c]) and not pd.api.types.is_datetime64_any_dtype(d[c]):
            d[c] = d[c].map(_safe)
    buf = io.StringIO()
    buf.write("# " + ATTRIBUTION + "\n")
    d.to_csv(buf, index=False)
    return buf.getvalue()
