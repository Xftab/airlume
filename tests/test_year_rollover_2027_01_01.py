"""A year-less portal label read in January must not be stored a year ahead (1 Jan 2027)."""
from datetime import datetime, timezone

import pytest

from airlume.collectors.epa import KARACHI, _parse_updated

NEW_YEAR = datetime(2027, 1, 1, 0, 30, tzinfo=KARACHI)


@pytest.mark.parametrize("label", ["Dec 31, 11:00 PM", "11:00 PM, Dec 31", "11:00 PM, Dec 31, 2026"])
def test_december_label_read_in_january(label):
    assert _parse_updated(label, NEW_YEAR) == datetime(2026, 12, 31, 18, tzinfo=timezone.utc)


def test_current_labels_keep_the_year():
    assert _parse_updated("Jan 1, 12:00 AM", NEW_YEAR) == datetime(2026, 12, 31, 19, tzinfo=timezone.utc)
    assert _parse_updated("Jan 1, 7:00 AM", datetime(2027, 1, 1, 7, 35)) == datetime(2027, 1, 1, 2, tzinfo=timezone.utc)
    old = datetime(2026, 12, 31, 23, 35, tzinfo=KARACHI)
    assert _parse_updated("Dec 31, 11:00 PM", old) == datetime(2026, 12, 31, 18, tzinfo=timezone.utc)
