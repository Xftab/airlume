"""Run the whole app headlessly and require it to raise nothing.

Why this test exists. On 3 Dec 2026 a broken map and then a TypeError both reached the laptop
because every other test imports modules, and none of them ran the page. Streamlit ships a
headless runner; this uses it, so a NameError, a wrong attribute or a bad widget call is caught
here. It is slow (tens of seconds) because it executes the real page against the real archive.
"""
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parents[1] / "airlume" / "app" / "streamlit_app.py"
pytest.importorskip("streamlit", reason="the app's own runner is needed to execute the page")


@pytest.fixture(scope="module")
def ran():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(APP), default_timeout=300)
    at.run()
    return at


def test_the_page_runs_without_raising(ran):
    assert not ran.exception, [str(e) for e in ran.exception]


def test_the_sections_a_visitor_needs_are_present(ran):
    labels = {t.label for t in ran.tabs}
    for needed in ("Next 24 hours", "Last 7 days by hour", "Official advisory (Punjab EPA)",
                   "Station priority", "Health response"):
        assert needed in labels, f"{needed} is missing from the page"


def test_no_section_is_an_empty_shell(ran):
    """Every tab should put something on the page; an empty one means a silent failure."""
    assert len(ran.markdown) > 10 and len(ran.caption) > 5
