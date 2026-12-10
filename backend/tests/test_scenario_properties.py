"""Property-based tests for the scenario engine (Addendum #1).

Generates >= 1000 random valid mixed-hazard scenarios inside the active network
bbox using Hypothesis and checks determinism, monotonicity, mass balance,
depth-class consistency, bounded finite output, and zero-rain dryness.
"""

from __future__ import annotations

import json
import math
import os

from hypothesis import given, settings
from hypothesis import strategies as st
from mansoub import scenario
from mansoub.scenario import min_fix, simulate

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REAL_DIR = os.path.join(REPO_ROOT, "data", "new_cairo")


def _active_bounds_and_stations():
    idx = scenario._network_index()
    return idx.bbox, sorted(idx.lift_station_ids)


@st.composite
def _convex_polygon_shape(draw, bbox):
    min_lon, min_lat, max_lon, max_lat = bbox
    clon = draw(st.floats(min_value=min_lon, max_value=max_lon, allow_nan=False, allow_infinity=False))
    clat = draw(st.floats(min_value=min_lat, max_value=max_lat, allow_nan=False, allow_infinity=False))
    rx = draw(st.floats(min_value=0.002, max_value=0.02, allow_nan=False, allow_infinity=False))
    ry = draw(st.floats(min_value=0.002, max_value=0.015, allow_nan=False, allow_infinity=False))
    n_pts = draw(st.integers(min_value=3, max_value=10))
    phase = draw(st.floats(min_value=0.0, max_value=2.0 * math.pi, allow_nan=False, allow_infinity=False))
    ring = [
        [
            round(clon + rx * math.cos(phase + 2.0 * math.pi * k / n_pts), 6),
            round(clat + ry * math.sin(phase + 2.0 * math.pi * k / n_pts), 6),
        ]
        for k in range(n_pts)
    ]
    return {"kind": "polygon", "ring": ring}


@st.composite
def _circle_shape(draw, bbox):
    min_lon, min_lat, max_lon, max_lat = bbox
    lon = round(draw(st.floats(min_value=min_lon, max_value=max_lon, allow_nan=False, allow_infinity=False)), 6)
    lat = round(draw(st.floats(min_value=min_lat, max_value=max_lat, allow_nan=False, allow_infinity=False)), 6)
    radius_m = round(draw(st.floats(min_value=50.0, max_value=8000.0, allow_nan=False, allow_infinity=False)), 1)
    return {"kind": "circle", "lat": lat, "lon": lon, "radius_m": radius_m}


@st.composite
def _mixed_scenario(draw):
    bbox, station_ids = _active_bounds_and_stations()
    count = draw(st.integers(min_value=1, max_value=12))
    hazards = []
    for i in range(count):
        htype = draw(st.sampled_from(["rain", "station_fault", "power_outage"]))
        if htype == "rain":
            shape = draw(st.one_of(_circle_shape(bbox), _convex_polygon_shape(bbox)))
            hazards.append(
                {
                    "id": f"R{i + 1}",
                    "type": "rain",
                    "shape": shape,
                    "intensity_mm_h": round(
                        draw(st.floats(min_value=0.5, max_value=200.0, allow_nan=False, allow_infinity=False)), 2
                    ),
                    "duration_min": round(
                        draw(st.floats(min_value=5.0, max_value=720.0, allow_nan=False, allow_infinity=False)), 1
                    ),
                }
            )
        elif htype == "station_fault":
            hazards.append(
                {
                    "id": f"F{i + 1}",
                    "type": "station_fault",
                    "station_id": draw(st.sampled_from(station_ids)),
                    "capacity_pct": round(
                        draw(st.floats(min_value=0.0, max_value=100.0, allow_nan=False, allow_infinity=False)), 1
                    ),
                }
            )
        else:
            shape = draw(st.one_of(_circle_shape(bbox), _convex_polygon_shape(bbox)))
            hazards.append(
                {
                    "id": f"P{i + 1}",
                    "type": "power_outage",
                    "shape": shape,
                    "duration_min": round(
                        draw(st.floats(min_value=5.0, max_value=720.0, allow_nan=False, allow_infinity=False)), 1
                    ),
                    "backup_pct": round(
                        draw(st.floats(min_value=0.0, max_value=100.0, allow_nan=False, allow_infinity=False)), 1
                    ),
                }
            )

    params = {
        "runoff_c": round(draw(st.floats(min_value=0.1, max_value=0.95, allow_nan=False, allow_infinity=False)), 3),
        "base_flow_fraction": round(
            draw(st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False)), 3
        ),
        "ponding_fraction": round(
            draw(st.floats(min_value=0.0005, max_value=0.2, allow_nan=False, allow_infinity=False)), 4
        ),
        "inlet_capture": round(
            draw(st.floats(min_value=0.005, max_value=1.0, allow_nan=False, allow_infinity=False)), 4
        ),
    }
    return {"hazards": hazards, "params": params}


def _assert_bounded_non_negative(obj) -> None:
    if isinstance(obj, bool) or obj is None or isinstance(obj, str):
        return
    if isinstance(obj, (int, float)):
        assert math.isfinite(obj), f"non-finite value: {obj}"
        assert obj >= 0, f"negative value: {obj}"
        return
    if isinstance(obj, list):
        for item in obj:
            _assert_bounded_non_negative(item)
        return
    if isinstance(obj, dict):
        for val in obj.values():
            _assert_bounded_non_negative(val)


def _expected_depth_class(depth_cm: float) -> str:
    if depth_cm < 3.0:
        return "dry"
    if depth_cm < 10.0:
        return "ankle"
    if depth_cm < 25.0:
        return "tire"
    if depth_cm < 45.0:
        return "knee"
    return "car_seat"


@settings(max_examples=1000, deadline=None)
@given(payload=_mixed_scenario())
def test_1000_random_scenarios_core_properties(payload):
    """Determinism, mass balance, depth-class consistency, and bounded output across 1000 scenarios."""
    res1 = simulate(payload)
    res2 = simulate(payload)

    # 1. Determinism: byte-identical JSON on rerun (and no NaN/inf).
    raw1 = json.dumps(res1, sort_keys=True, ensure_ascii=False, allow_nan=False)
    raw2 = json.dumps(res2, sort_keys=True, ensure_ascii=False, allow_nan=False)
    assert raw1 == raw2

    # 2. Bounded, finite, non-negative values everywhere.
    _assert_bounded_non_negative(res1)

    # 3. Mass balance per station: inflow = pumped_out + excess (within 0.1% + exact 1-decimal rounding bound).
    dur_s = res1["event_duration_min"] * 60.0
    rounding_bound_lps = 0.1 + 50.0 / dur_s + 1e-6
    for st_rec in res1["stations"]:
        excess_lps = st_rec["overflow_m3"] * 1000.0 / dur_s
        reconstructed = st_rec["pumped_out_lps"] + excess_lps
        tol = max(0.001 * max(st_rec["inflow_lps"], reconstructed), rounding_bound_lps)
        assert abs(st_rec["inflow_lps"] - reconstructed) <= tol, (
            f"station {st_rec['id']} mass imbalance: inflow={st_rec['inflow_lps']} vs {reconstructed}"
        )

    # 4. Network-wide mass balance: sum(catchment overflow) == sum(station overflow) to 0.1% (+ rounding).
    station_ov_sum = sum(s["overflow_m3"] for s in res1["stations"])
    catchment_ov_sum = sum(c["overflow_m3"] for c in res1["catchments"])
    net_tol = max(0.001 * max(station_ov_sum, catchment_ov_sum), 0.05 * (len(res1["catchments"]) + len(res1["stations"])))
    assert abs(station_ov_sum - catchment_ov_sum) <= net_tol, (
        f"network mass imbalance: stations={station_ov_sum} vs catchments={catchment_ov_sum}"
    )
    assert abs(res1["totals"]["overflow_m3"] - station_ov_sum) <= 0.05 * len(res1["stations"]) + 0.1

    # 5. Depth classes are strictly consistent with depth_cm thresholds.
    for c in res1["catchments"]:
        assert c["depth_cm"] <= 120.0
        assert c["depth_class"] == _expected_depth_class(c["depth_cm"])
        if c["depth_class"] == "dry":
            assert c["time_to_flood_min"] is None
        else:
            assert c["time_to_flood_min"] is not None

    assert res1["totals"]["trucks_assigned"] <= res1["totals"]["trucks_needed"]


@settings(max_examples=200, deadline=None)
@given(
    payload=_mixed_scenario(),
    scale=st.floats(min_value=1.0, max_value=3.0, allow_nan=False, allow_infinity=False),
)
def test_rain_scaling_monotonicity(payload, scale):
    """Scaling every rain intensity by k >= 1 (clamped to 200) never lowers any catchment overflow."""
    scaled = {
        "hazards": [
            {**h, "intensity_mm_h": min(200.0, round(h["intensity_mm_h"] * scale, 2))}
            if h["type"] == "rain"
            else dict(h)
            for h in payload["hazards"]
        ],
        "params": dict(payload["params"]),
    }
    base_res = simulate(payload)
    high_res = simulate(scaled)
    base_ov = {c["id"]: c["overflow_m3"] for c in base_res["catchments"]}
    high_ov = {c["id"]: c["overflow_m3"] for c in high_res["catchments"]}
    for cid, base_val in base_ov.items():
        assert high_ov[cid] >= base_val, f"catchment {cid} dropped from {base_val} to {high_ov[cid]}"


@settings(max_examples=200, deadline=None)
@given(
    payload=_mixed_scenario(),
    factor=st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False),
)
def test_capacity_and_backup_lowering_monotonicity(payload, factor):
    """Lowering capacity_pct / backup_pct never lowers total network overflow or a leaf station's overflow."""
    degraded = {
        "hazards": [
            {**h, "capacity_pct": round(h["capacity_pct"] * factor, 2)}
            if h["type"] == "station_fault"
            else (
                {**h, "backup_pct": round(h["backup_pct"] * factor, 2)}
                if h["type"] == "power_outage"
                else dict(h)
            )
            for h in payload["hazards"]
        ],
        "params": dict(payload["params"]),
    }
    base_res = simulate(payload)
    low_res = simulate(degraded)

    # Total network overflow never decreases when station capacities or backups drop.
    assert low_res["totals"]["overflow_m3"] + 0.1 >= base_res["totals"]["overflow_m3"]

    # Every leaf station (no upstream lift stations pumping into it) never decreases in overflow.
    idx = scenario._network_index()
    base_st = {s["id"]: s["overflow_m3"] for s in base_res["stations"]}
    low_st = {s["id"]: s["overflow_m3"] for s in low_res["stations"]}
    for sid, base_val in base_st.items():
        if not idx.upstream_of[sid]:
            assert low_st[sid] >= base_val, (
                f"leaf station {sid} overflow dropped from {base_val} to {low_st[sid]}"
            )


def test_cascade_upstream_fault_physical_ceiling(monkeypatch):
    """Documents the hydraulic cascade ceiling on data/new_cairo (LS-D05 -> LS-CITY-CENTER).

    In a cascading network where inflow_down = base + Q_local + pumped_out_up,
    reducing an upstream station's capacity reduces pumped_out_up and therefore
    reduces the downstream station's individual overflow, while strictly
    increasing the upstream station's overflow and total network overflow.
    """
    monkeypatch.setenv("MANSOUB_DATA_DIR", REAL_DIR)
    idx = scenario._network_index()
    min_lon, min_lat, max_lon, max_lat = idx.bbox
    box_ring = [
        [min_lon, min_lat],
        [max_lon, min_lat],
        [max_lon, max_lat],
        [min_lon, max_lat],
    ]
    high_cap = {
        "hazards": [
            {
                "id": "R1",
                "type": "rain",
                "shape": {"kind": "polygon", "ring": box_ring},
                "intensity_mm_h": 15.0,
                "duration_min": 60,
            },
            {"id": "F1", "type": "station_fault", "station_id": "LS-D05", "capacity_pct": 100},
        ],
        "params": {"inlet_capture": 1.0},
    }
    low_cap = {
        "hazards": [
            high_cap["hazards"][0],
            {"id": "F1", "type": "station_fault", "station_id": "LS-D05", "capacity_pct": 0},
        ],
        "params": {"inlet_capture": 1.0},
    }
    r_high = simulate(high_cap)
    r_low = simulate(low_cap)
    s_high = {s["id"]: s for s in r_high["stations"]}
    s_low = {s["id"]: s for s in r_low["stations"]}

    # Upstream LS-D05 overflow strictly increases; total network overflow does not decrease;
    # downstream LS-CITY-CENTER receives 486 L/s less pumped inflow so its individual overflow drops.
    assert s_low["LS-D05"]["overflow_m3"] > s_high["LS-D05"]["overflow_m3"]
    assert r_low["totals"]["overflow_m3"] >= r_high["totals"]["overflow_m3"]
    assert s_low["LS-CITY-CENTER"]["overflow_m3"] < s_high["LS-CITY-CENTER"]["overflow_m3"]


@settings(max_examples=100, deadline=None)
@given(
    base_flow=st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False),
    ponding=st.floats(min_value=0.005, max_value=0.2, allow_nan=False, allow_infinity=False),
    duration=st.floats(min_value=5.0, max_value=720.0, allow_nan=False, allow_infinity=False),
)
def test_zero_effective_rain_and_full_capacity_is_always_dry(base_flow, ponding, duration):
    """Any scenario with zero effective rain and 100% capacity leaves every catchment dry."""
    bbox, station_ids = _active_bounds_and_stations()
    min_lon, min_lat, max_lon, max_lat = bbox
    payload = {
        "hazards": [
            {"id": "F1", "type": "station_fault", "station_id": station_ids[0], "capacity_pct": 100.0},
            {
                "id": "P1",
                "type": "power_outage",
                "shape": {
                    "kind": "polygon",
                    "ring": [
                        [min_lon, min_lat],
                        [max_lon, min_lat],
                        [max_lon, max_lat],
                        [min_lon, max_lat],
                    ],
                },
                "duration_min": round(duration, 1),
                "backup_pct": 100.0,
            },
        ],
        "params": {
            "runoff_c": 0.5,
            "base_flow_fraction": round(base_flow, 3),
            "ponding_fraction": round(ponding, 4),
        },
    }
    res = simulate(payload)
    assert all(c["depth_class"] == "dry" for c in res["catchments"])
    assert res["totals"]["flooded_catchments"] == 0
    assert res["totals"]["overflow_m3"] == 0.0
    assert res["root_cause_station"] is None


@st.composite
def _fixable_or_mixed_scenario(draw):
    """Generates both general mixed scenarios and fault/outage-heavy fixable scenarios."""
    kind = draw(st.sampled_from(["mixed", "fault_heavy"]))
    if kind == "mixed":
        return draw(_mixed_scenario())
    bbox, station_ids = _active_bounds_and_stations()
    count = draw(st.integers(min_value=1, max_value=min(6, len(station_ids) + 2)))
    hazards = []
    for i in range(count):
        htype = draw(st.sampled_from(["station_fault", "power_outage", "tiny_rain"]))
        if htype == "station_fault":
            hazards.append(
                {
                    "id": f"F{i + 1}",
                    "type": "station_fault",
                    "station_id": draw(st.sampled_from(station_ids)),
                    "capacity_pct": round(
                        draw(st.floats(min_value=0.0, max_value=95.0, allow_nan=False, allow_infinity=False)), 1
                    ),
                }
            )
        elif htype == "power_outage":
            shape = draw(st.one_of(_circle_shape(bbox), _convex_polygon_shape(bbox)))
            hazards.append(
                {
                    "id": f"P{i + 1}",
                    "type": "power_outage",
                    "shape": shape,
                    "duration_min": round(
                        draw(st.floats(min_value=30.0, max_value=360.0, allow_nan=False, allow_infinity=False)), 1
                    ),
                    "backup_pct": round(
                        draw(st.floats(min_value=0.0, max_value=95.0, allow_nan=False, allow_infinity=False)), 1
                    ),
                }
            )
        else:
            min_lon, min_lat, max_lon, max_lat = bbox
            hazards.append(
                {
                    "id": f"R{i + 1}",
                    "type": "rain",
                    "shape": {
                        "kind": "circle",
                        "lat": round(draw(st.floats(min_value=min_lat, max_value=max_lat, allow_nan=False)), 5),
                        "lon": round(draw(st.floats(min_value=min_lon, max_value=max_lon, allow_nan=False)), 5),
                        "radius_m": round(draw(st.floats(min_value=50.0, max_value=400.0, allow_nan=False)), 1),
                    },
                    "intensity_mm_h": round(draw(st.floats(min_value=0.5, max_value=2.0, allow_nan=False)), 2),
                    "duration_min": round(draw(st.floats(min_value=5.0, max_value=60.0, allow_nan=False)), 1),
                }
            )
    params = {
        "runoff_c": round(draw(st.floats(min_value=0.1, max_value=0.95, allow_nan=False)), 3),
        "base_flow_fraction": round(draw(st.floats(min_value=0.2, max_value=0.9, allow_nan=False)), 3),
        "ponding_fraction": round(draw(st.floats(min_value=0.0005, max_value=0.05, allow_nan=False)), 4),
        "inlet_capture": round(draw(st.floats(min_value=0.005, max_value=0.2, allow_nan=False)), 4),
    }
    return {"hazards": hazards, "params": params}


@settings(max_examples=200, deadline=None)
@given(payload=_fixable_or_mixed_scenario())
def test_min_fix_feasibility_and_minimality_200_scenarios(payload):
    """For 200 random scenarios, min_fix is either proven all-dry & 1%-minimal, or proven impossible."""
    result = min_fix(payload)
    assert result["verified"] is True

    if result["possible"]:
        overrides = {f["station_id"]: float(f["to_pct"]) for f in result["fixes"]}
        after = simulate(payload, station_capacity_overrides=overrides)
        assert after["totals"]["flooded_catchments"] == 0
        assert all(c["depth_class"] == "dry" for c in after["catchments"])
        for fix in result["fixes"]:
            assert fix["to_pct"] > fix["from_pct"]
            assert 0 <= fix["to_pct"] <= 100
            lowered = dict(overrides)
            lowered[fix["station_id"]] = max(0.0, float(fix["to_pct"] - 1))
            check = simulate(payload, station_capacity_overrides=lowered)
            assert check["totals"]["flooded_catchments"] > 0, (
                f"fix {fix} was not minimal: lowering by 1% still gave all dry"
            )
    else:
        assert result["fixes"] == []
        assert len(result["blocking_stations"]) > 0
        idx = scenario._network_index()
        full = simulate(payload, station_capacity_overrides={s.id: 100.0 for s in idx.stations_topo})
        assert full["totals"]["flooded_catchments"] > 0

