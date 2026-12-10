"""Scenario engine unit tests (task A2): specs/scenario-lab/spec.md + edge cases."""

from __future__ import annotations

import json
import math
import os
import time

import pytest
from mansoub import scenario
from mansoub.scenario import ScenarioInput, get_presets, min_fix, sensitivity, simulate
from pydantic import ValidationError

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FIXTURE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "new_cairo")
REAL_DIR = os.path.join(REPO_ROOT, "data", "new_cairo")


@pytest.fixture(params=["fixture", "real"])
def network_dir(request, monkeypatch):
    path = FIXTURE_DIR if request.param == "fixture" else REAL_DIR
    monkeypatch.setenv("MANSOUB_DATA_DIR", path)
    return request.param


def test_presets_validate_and_simulate(network_dir):
    presets = get_presets()
    assert [p["id"] for p in presets] == ["dec2-replay", "east-cell", "south-blackout", "multi-cell"]
    for preset in presets:
        result = simulate(preset)
        assert len(result["scenario_hash"]) == 64
        assert result["stations"]
        assert result["catchments"]
        assert result["landmarks"]
        assert {a["provenance"] for a in result["assumptions"]} <= {"assumed", "calibrated", "sourced"}
        if network_dir == "fixture":
            assert any(a["name"] == "default_pump_capacity_lps" for a in result["assumptions"])
        else:
            assert all(a["name"] != "default_pump_capacity_lps" for a in result["assumptions"])


def test_several_rain_cells_at_once(network_dir):
    multi = next(p for p in get_presets() if p["id"] == "multi-cell")
    result = simulate(multi)
    by_runoff = sorted(result["catchments"], key=lambda c: -c["runoff_lps"])
    assert by_runoff[0]["rain_mm_h"] > 0.0
    assert by_runoff[0]["runoff_lps"] > by_runoff[-1]["runoff_lps"]

    # Catchment directly under the 60 mm/h cell (R3) must be the top runoff catchment.
    r3 = next(h for h in multi["hazards"] if h["id"] == "R3")
    idx = scenario._network_index()
    r3_poly = scenario._project_shape(ScenarioInput.model_validate(multi).hazards[2].shape, idx)
    under_r3 = {
        c.id for c in idx.catchments if c.geom.intersects(r3_poly) and c.geom.intersection(r3_poly).area > 0
    }
    assert r3["intensity_mm_h"] == 60.0
    assert by_runoff[0]["id"] in under_r3


def test_reject_shape_outside_network_names_hazard_id(network_dir):
    bad = {
        "hazards": [
            {
                "id": "R-FAR",
                "type": "rain",
                "shape": {"kind": "circle", "lat": 30.55, "lon": 31.47, "radius_m": 1000},
                "intensity_mm_h": 20.0,
                "duration_min": 60,
            }
        ]
    }
    with pytest.raises(ValidationError) as exc_info:
        ScenarioInput.model_validate(bad)
    assert "R-FAR" in str(exc_info.value)


def test_reject_unknown_station(network_dir):
    bad = {
        "hazards": [
            {
                "id": "F-BAD",
                "type": "station_fault",
                "station_id": "LS-NOPE",
                "capacity_pct": 50,
            }
        ]
    }
    with pytest.raises(ValidationError) as exc_info:
        ScenarioInput.model_validate(bad)
    assert "F-BAD" in str(exc_info.value)
    assert "LS-NOPE" in str(exc_info.value)


def test_validation_errors(network_dir):
    idx = scenario._network_index()
    mid_lon = round(0.5 * (idx.bbox[0] + idx.bbox[2]), 5)
    mid_lat = round(0.5 * (idx.bbox[1] + idx.bbox[3]), 5)

    # Empty hazards
    with pytest.raises(ValidationError):
        ScenarioInput.model_validate({"hazards": []})

    # Duplicate hazard ids
    with pytest.raises(ValidationError):
        ScenarioInput.model_validate(
            {
                "hazards": [
                    {"id": "F1", "type": "station_fault", "station_id": "LS-CITY-CENTER", "capacity_pct": 50},
                    {"id": "F1", "type": "station_fault", "station_id": "LS-CITY-CENTER", "capacity_pct": 40},
                ]
            }
        )

    # Self-intersecting bowtie polygon
    with pytest.raises(ValidationError):
        ScenarioInput.model_validate(
            {
                "hazards": [
                    {
                        "id": "R-BOWTIE",
                        "type": "rain",
                        "shape": {
                            "kind": "polygon",
                            "ring": [
                                [mid_lon - 0.005, mid_lat - 0.005],
                                [mid_lon + 0.005, mid_lat + 0.005],
                                [mid_lon + 0.005, mid_lat - 0.005],
                                [mid_lon - 0.005, mid_lat + 0.005],
                            ],
                        },
                        "intensity_mm_h": 10.0,
                        "duration_min": 60,
                    }
                ]
            }
        )

    # Radius out of range
    with pytest.raises(ValidationError):
        ScenarioInput.model_validate(
            {
                "hazards": [
                    {
                        "id": "R-SMALL",
                        "type": "rain",
                        "shape": {"kind": "circle", "lat": mid_lat, "lon": mid_lon, "radius_m": 10},
                        "intensity_mm_h": 10.0,
                        "duration_min": 60,
                    }
                ]
            }
        )

    # Invalid hazard id regex
    with pytest.raises(ValidationError):
        ScenarioInput.model_validate(
            {
                "hazards": [
                    {"id": "bad id!", "type": "station_fault", "station_id": "LS-CITY-CENTER", "capacity_pct": 50}
                ]
            }
        )

    # Params out of range
    with pytest.raises(ValidationError):
        ScenarioInput.model_validate(
            {
                "hazards": [
                    {"id": "F1", "type": "station_fault", "station_id": "LS-CITY-CENTER", "capacity_pct": 50}
                ],
                "params": {"runoff_c": 1.2},
            }
        )


def test_no_hazard_effect(network_dir):
    idx = scenario._network_index()
    # Pick the interior point of one catchment with a small 250 m cell at 0.5 mm/h for 5 min.
    c0 = idx.catchments[0]
    pt = c0.geom.representative_point()
    lat = idx.lat0 + pt.y / scenario._METRES_PER_DEG
    lon = idx.lon0 + pt.x / (idx.cos_lat0 * scenario._METRES_PER_DEG)
    tiny = {
        "hazards": [
            {
                "id": "R-TINY",
                "type": "rain",
                "shape": {"kind": "circle", "lat": lat, "lon": lon, "radius_m": 250},
                "intensity_mm_h": 0.5,
                "duration_min": 5,
            }
        ]
    }
    result = simulate(tiny)
    assert all(s["status"] == "ok" for s in result["stations"])
    assert all(c["depth_class"] == "dry" for c in result["catchments"])
    assert result["totals"]["flooded_catchments"] == 0
    assert result["root_cause_station"] is None


def test_dec2_replay_floods_upstream_districts_on_real_network(monkeypatch):
    monkeypatch.setenv("MANSOUB_DATA_DIR", REAL_DIR)
    dec2 = next(p for p in get_presets() if p["id"] == "dec2-replay")
    result = simulate(dec2)

    stations_by_id = {s["id"]: s for s in result["stations"]}
    assert stations_by_id["LS-CITY-CENTER"]["status"] == "overloaded"
    assert "F1" in stations_by_id["LS-CITY-CENTER"]["causes"]
    assert result["root_cause_station"] == "LS-CITY-CENTER"

    idx = scenario._network_index()
    upstream_stations = set(idx.upstream_of["LS-CITY-CENTER"])
    assert upstream_stations == {"LS-D01", "LS-D05", "LS-D06"}
    upstream_catchments = [c for c in result["catchments"] if c["station_id"] in upstream_stations]
    assert any(c["depth_class"] != "dry" for c in upstream_catchments)


def test_power_outage_zero_backup_fails_station(network_dir):
    idx = scenario._network_index()
    st = idx.stations_topo[0]
    lat = idx.lat0 + st.point.y / scenario._METRES_PER_DEG
    lon = idx.lon0 + st.point.x / (idx.cos_lat0 * scenario._METRES_PER_DEG)
    outage = {
        "hazards": [
            {
                "id": "P-ZERO",
                "type": "power_outage",
                "shape": {"kind": "circle", "lat": lat, "lon": lon, "radius_m": 300},
                "duration_min": 90,
                "backup_pct": 0,
            }
        ]
    }
    result = simulate(outage)
    st_out = next(s for s in result["stations"] if s["id"] == st.id)
    assert st_out["status"] == "failed"
    assert st_out["load_ratio"] is None
    assert st_out["effective_capacity_lps"] == 0.0
    assert "P-ZERO" in st_out["causes"]


def test_multiple_faults_take_lowest_capacity_pct(network_dir):
    req = {
        "hazards": [
            {"id": "F1", "type": "station_fault", "station_id": "LS-CITY-CENTER", "capacity_pct": 70},
            {"id": "F2", "type": "station_fault", "station_id": "LS-CITY-CENTER", "capacity_pct": 20},
        ]
    }
    result = simulate(req)
    cc = next(s for s in result["stations"] if s["id"] == "LS-CITY-CENTER")
    assert cc["effective_capacity_lps"] == round(cc["capacity_lps"] * 0.2, 1)
    assert cc["causes"] == ["F1", "F2"]


def test_more_rain_never_means_less_water(network_dir):
    base = next(p for p in get_presets() if p["id"] == "multi-cell")
    doubled = {
        "name": base["name"],
        "hazards": [
            {**h, "intensity_mm_h": min(200.0, h["intensity_mm_h"] * 2.0)} if h["type"] == "rain" else dict(h)
            for h in base["hazards"]
        ],
    }
    r1 = simulate(base)
    r2 = simulate(doubled)
    ov1 = {c["id"]: c["overflow_m3"] for c in r1["catchments"]}
    ov2 = {c["id"]: c["overflow_m3"] for c in r2["catchments"]}
    for cid, val in ov1.items():
        assert ov2[cid] >= val


def test_determinism_byte_identical_json(network_dir):
    dec2 = next(p for p in get_presets() if p["id"] == "dec2-replay")
    a = json.dumps(simulate(dec2), sort_keys=True, ensure_ascii=False)
    b = json.dumps(simulate(dec2), sort_keys=True, ensure_ascii=False)
    assert a == b


def test_sensitivity_overrides_param(network_dir):
    dec2 = next(p for p in get_presets() if p["id"] == "dec2-replay")
    low = sensitivity(dec2, "runoff_c", 0.35)
    high = sensitivity(dec2, "runoff_c", 0.65)
    assert high["totals"]["overflow_m3"] >= low["totals"]["overflow_m3"]
    assert low["scenario_hash"] != high["scenario_hash"]
    with pytest.raises(ValueError):
        sensitivity(dec2, "not_a_param", 0.5)


def test_worst_case_12_by_200_point_polygons_p95_under_150ms(monkeypatch):
    monkeypatch.setenv("MANSOUB_DATA_DIR", REAL_DIR)
    idx = scenario._network_index()
    min_lon, min_lat, max_lon, max_lat = idx.bbox
    hazards = []
    for i in range(12):
        clon = min_lon + (max_lon - min_lon) * ((i % 4) + 0.5) / 4.0
        clat = min_lat + (max_lat - min_lat) * ((i // 4) + 0.5) / 3.0
        ring = [
            [
                clon + 0.012 * math.cos(2.0 * math.pi * k / 199.0),
                clat + 0.008 * math.sin(2.0 * math.pi * k / 199.0),
            ]
            for k in range(199)
        ]
        ring.append(ring[0])
        hazards.append(
            {
                "id": f"P{i + 1}",
                "type": "rain",
                "shape": {"kind": "polygon", "ring": ring},
                "intensity_mm_h": 15.0 + i * 5.0,
                "duration_min": 60,
            }
        )
    payload = {"hazards": hazards}
    simulate(payload)  # warmup index cache
    times_ms = []
    for _ in range(50):
        t0 = time.perf_counter()
        simulate(payload)
        times_ms.append((time.perf_counter() - t0) * 1000.0)
    times_ms.sort()
    p95 = times_ms[int(0.95 * len(times_ms))]
    assert p95 < 150.0, f"worst-case simulate() p95={p95:.2f}ms exceeded 150ms"


def test_min_fix_restores_faulted_station_minimally(network_dir):
    # Long duration fault (0% backup on LS-CITY-CENTER) floods in dry weather (base=0.4),
    # so restoring LS-CITY-CENTER should be possible and 1%-minimal.
    idx = scenario._network_index()
    cc = idx.stations_by_id["LS-CITY-CENTER"]
    lat = idx.lat0 + cc.point.y / scenario._METRES_PER_DEG
    lon = idx.lon0 + cc.point.x / (idx.cos_lat0 * scenario._METRES_PER_DEG)
    req = {
        "hazards": [
            {
                "id": "P-CC",
                "type": "power_outage",
                "shape": {"kind": "circle", "lat": lat, "lon": lon, "radius_m": 200},
                "duration_min": 600,
                "backup_pct": 0,
            }
        ],
        "params": {"runoff_c": 0.5, "base_flow_fraction": 0.6, "ponding_fraction": 0.01},
    }
    base = simulate(req)
    assert base["totals"]["flooded_catchments"] > 0

    fix = min_fix(req)
    assert fix["possible"] is True
    assert fix["verified"] is True
    assert any(item["station_id"] == "LS-CITY-CENTER" for item in fix["fixes"])
    overrides = {item["station_id"]: float(item["to_pct"]) for item in fix["fixes"]}
    assert simulate(req, station_capacity_overrides=overrides)["totals"]["flooded_catchments"] == 0
    for item in fix["fixes"]:
        lowered = dict(overrides)
        lowered[item["station_id"]] = max(0.0, float(item["to_pct"] - 1))
        assert simulate(req, station_capacity_overrides=lowered)["totals"]["flooded_catchments"] > 0


def test_min_fix_impossible_when_rain_overloads_at_100_pct(network_dir):
    east = next(p for p in get_presets() if p["id"] == "east-cell")
    fix = min_fix(east)
    assert fix["possible"] is False
    assert fix["fixes"] == []
    assert fix["verified"] is True
    assert len(fix["blocking_stations"]) > 0

