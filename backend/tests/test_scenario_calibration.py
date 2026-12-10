"""Calibration tests for inlet_capture on the real New Cairo network."""

from __future__ import annotations

import os

import pytest
from mansoub.dispatch import trucks_available_default
from mansoub.geo import downstream_chain
from mansoub.scenario import INLET_CAPTURE_NOTE, get_presets, min_fix, simulate

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REAL_DIR = os.path.join(REPO_ROOT, "data", "new_cairo")

pytestmark = pytest.mark.skipif(
    not os.path.isfile(os.path.join(REAL_DIR, "stations.geojson")),
    reason="data/new_cairo is absent",
)


@pytest.fixture(autouse=True)
def _use_real_network(monkeypatch):
    monkeypatch.setenv("MANSOUB_DATA_DIR", REAL_DIR)


def test_dec2_rain_only_leaves_all_stations_ok_or_stressed_and_all_dry():
    dec2 = next(p for p in get_presets() if p["id"] == "dec2-replay")
    rain_only = {
        "name": "2 Dec rain only",
        "hazards": [h for h in dec2["hazards"] if h["type"] == "rain"],
    }
    res = simulate(rain_only)
    assert all(s["status"] in ("ok", "stressed") for s in res["stations"])
    assert all(c["depth_class"] == "dry" for c in res["catchments"])
    assert res["totals"]["flooded_catchments"] == 0
    assert res["totals"]["overflow_m3"] == 0.0
    assert res["root_cause_station"] is None


def test_dec2_full_preset_only_floods_city_center_footprint_and_bounded_trucks():
    dec2 = next(p for p in get_presets() if p["id"] == "dec2-replay")
    res = simulate(dec2)

    assert res["root_cause_station"] == "LS-CITY-CENTER"
    flooded = [c for c in res["catchments"] if c["depth_class"] != "dry"]
    assert len(flooded) > 0

    for c in flooded:
        chain = downstream_chain(c["station_id"])
        assert "LS-CITY-CENTER" in chain, (
            f"flooded catchment {c['id']} (station {c['station_id']}) does not drain through LS-CITY-CENTER"
        )

    assert any(c["station_id"] != "LS-CITY-CENTER" for c in flooded), (
        "expected at least one upstream non-CC catchment to flood from City Center backup"
    )
    assert res["totals"]["trucks_needed"] <= 3 * trucks_available_default()

    # Because light rain alone does not overload any station, restoring LS-CITY-CENTER prevents the flood.
    fix = min_fix(dec2)
    assert fix["possible"] is True
    assert fix["verified"] is True
    assert [f["station_id"] for f in fix["fixes"]] == ["LS-CITY-CENTER"]


def test_east_cell_heavy_rain_floods_without_faults():
    east = next(p for p in get_presets() if p["id"] == "east-cell")
    assert all(h["type"] == "rain" for h in east["hazards"])
    res = simulate(east)
    assert res["totals"]["flooded_catchments"] >= 1


def test_south_blackout_and_multi_cell_flood_at_least_one_catchment():
    presets = {p["id"]: p for p in get_presets()}
    for pid in ("south-blackout", "multi-cell"):
        res = simulate(presets[pid])
        assert res["totals"]["flooded_catchments"] >= 1, f"{pid} flooded 0 catchments"


def test_inlet_capture_assumption_reported_with_provenance():
    dec2 = next(p for p in get_presets() if p["id"] == "dec2-replay")
    res = simulate(dec2)
    matches = [a for a in res["assumptions"] if a["name"] == "inlet_capture"]
    assert len(matches) == 1
    assert matches[0]["provenance"] == "calibrated"
    assert matches[0]["note"] == INLET_CAPTURE_NOTE
