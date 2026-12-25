"""Page wording fixed on 25 Dec 2026."""
from pathlib import Path

APP = Path(__file__).resolve().parents[1] / "airlume"
PAGE = (APP / "app" / "streamlit_app.py").read_text(encoding="utf-8")


def test_the_page_says_where_a_question_goes():
    assert "Your question is sent to Groq" in PAGE and "logged on this computer" in PAGE


def test_health_tab_ranks_on_the_shown_value():
    assert 'resp_frame.nlargest(1, "aqi_shown")' in PAGE


def test_the_source_that_could_not_be_found_is_not_cited():
    for f in (APP / "app" / "streamlit_app.py", APP / "app" / "labels.py", APP / "insights" / "scenario.py"):
        assert "Gupta" not in f.read_text(encoding="utf-8")


def test_our_own_forecast_is_not_called_relayed():
    assert "These are relayed forecasts, not ours" not in PAGE


def test_documents_that_could_not_be_found_are_not_named_as_sources():
    for f in ("app/streamlit_app.py", "app/labels.py", "insights/graded_response.py", "nl/answer.py"):
        s = (APP / f).read_text(encoding="utf-8")
        assert "Smog Policy 2023" not in s and "Lahore Smog Commission" not in s
