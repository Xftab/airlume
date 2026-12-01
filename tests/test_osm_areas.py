"""OpenStreetMap place names for the nearest-station rule (1 Dec 2026)."""
from airlume.pipeline.registry import Registry


def _reg(registry):
    return Registry(registry.stations, registry.cities,
                    {"mughalpura": (31.5649, 74.3786), "manga mandi": (31.2991, 74.0695)})


def test_listed_place_maps_to_nearest_station(registry):
    sid, note = _reg(registry).match_station("Mughalpura", "PB-LHE")
    assert registry.station(sid).name == "GT Road"
    assert "Mughalpura" in note and "no station of its own" in note and "far" not in note


def test_close_spelling_says_what_it_was_read_as(registry):
    _, note = _reg(registry).match_station("Mulghalpura", "PB-LHE")
    assert "read as Mughalpura" in note


def test_far_place_is_flagged(registry):
    _, note = _reg(registry).match_station("Manga Mandi", "PB-LHE")
    assert "That is far" in note


def test_station_names_and_unknown_places_unchanged(registry):
    reg = _reg(registry)
    sid, note = reg.match_station("GT Road", "PB-LHE")
    assert registry.station(sid).name == "GT Road" and note is None
    assert reg.match_station("Narnia", "PB-LHE") is None
