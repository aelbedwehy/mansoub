"""Real-network replay test (new-cairo-network task 4.1).

Skipped when ``data/new_cairo`` is absent. Otherwise asserts that the 2 Dec
2026 replay gives ``station_fault`` at ``LS-CITY-CENTER`` on the generated
network, and that every landmark is located or flagged ``outside_network``.
"""

import json
import os

import pytest

REPO_ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
DATA_DIR = os.path.join(REPO_ROOT, "data", "new_cairo")
INCIDENT_PATH = os.path.join(REPO_ROOT, "data", "incidents", "2026-12-02.json")

pytestmark = pytest.mark.skipif(
    not os.path.isfile(os.path.join(DATA_DIR, "stations.geojson")),
    reason="data/new_cairo absent (generator has not run)",
)


def _read(name):
    with open(os.path.join(DATA_DIR, name), encoding="utf-8") as fh:
        return json.load(fh)


def test_manifest_footprint_check_passes():
    manifest = _read("manifest.json")
    assert manifest["footprint_check"]["pass"] is True
    for fid in ("LM-AUC", "LM-POLICE-SOUTH", "LM-PROS"):
        assert manifest["footprint_check"][fid]["upstream_of_city_center"] is True


def test_dec_replay_is_city_center_station_fault(monkeypatch):
    monkeypatch.setenv("MANSOUB_DATA_DIR", DATA_DIR)
    from mansoub.diagnosis import diagnose_rules
    from mansoub.triage import triage_rules

    with open(INCIDENT_PATH, encoding="utf-8") as fh:
        incident = json.load(fh)
    triaged = [triage_rules(r["text"], report_id=r["id"]) for r in incident["reports"]]
    diagnosis = diagnose_rules(triaged)
    assert diagnosis["hypothesis"] == "station_fault"
    assert diagnosis["station_id"] == "LS-CITY-CENTER"


def test_road_aliases_triage_to_osm_roads(monkeypatch):
    """Road wording from residents resolves to OSM road landmarks (P0 follow-up).

    '90 سم' must not match the bare number 90; directional 90th texts resolve
    to their side; the GAN axis resolves to an in-gazetteer road landmark.
    """
    monkeypatch.setenv("MANSOUB_DATA_DIR", DATA_DIR)
    from mansoub.triage import triage_rules

    assert triage_rules("المية وصلت 90 سم في الشارع")["landmark_id"] is None
    assert triage_rules("غرقت الدنيا عند التسعين الشمالي")["landmark_id"] == "LM-RD-90N"
    assert triage_rules("المية عند التسعين الجنوبي لحد الركب")["landmark_id"] == "LM-RD-90S"
    gan = triage_rules("تقاطع محور جمال عبد الناصر مقفول")
    assert gan["landmark_id"] is not None and gan["landmark_id"].startswith("LM-RD-")
    from mansoub.data import landmarks_by_id

    assert landmarks_by_id()[gan["landmark_id"]]["kind"] == "road"


def test_point_in_polygon_hole_is_outside():
    """Holes count as outside; hole edges count as inside (boundary rule)."""
    from mansoub.geo import point_in_polygon

    outer = [[0.0, 0.0], [4.0, 0.0], [4.0, 4.0], [0.0, 4.0], [0.0, 0.0]]
    hole = [[1.0, 1.0], [3.0, 1.0], [3.0, 3.0], [1.0, 3.0], [1.0, 1.0]]
    assert point_in_polygon(0.5, 0.5, outer, [hole]) is True
    assert point_in_polygon(2.0, 2.0, outer, [hole]) is False
    assert point_in_polygon(2.0, 1.0, outer, [hole]) is True
    assert point_in_polygon(9.0, 9.0, outer, [hole]) is False
    # No holes: old behaviour unchanged.
    assert point_in_polygon(0.5, 0.5, outer) is True


def test_validate_counts_hole_as_outside(capsys):
    """data._validate passes holes through to point_in_polygon."""
    from mansoub import data as data_mod

    stations = [{"type": "Feature", "geometry": {"type": "Point", "coordinates": [0, 0]},
                 "properties": {"id": "LS-X", "kind": "lift_station", "downstream_id": "TP-MAIN"}}]
    catchments = [{"type": "Feature",
                   "geometry": {"type": "Polygon",
                                "coordinates": [[[0.0, 0.0], [4.0, 0.0], [4.0, 4.0], [0.0, 4.0], [0.0, 0.0]],
                                                [[1.0, 1.0], [3.0, 1.0], [3.0, 3.0], [1.0, 3.0], [1.0, 1.0]]]},
                   "properties": {"id": "C-X", "station_id": "LS-X"}}]
    inside = {"id": "LM-IN", "lat": 0.5, "lon": 0.5}
    in_hole = {"id": "LM-HOLE", "lat": 2.0, "lon": 2.0}
    data_mod._validate(stations, catchments, [inside, in_hole])
    out = capsys.readouterr().out
    assert "LM-HOLE" in out and "LM-IN" not in out
    data_mod._validate(stations, catchments, [inside, dict(in_hole, outside_network=True)])
    assert "LM-HOLE" not in capsys.readouterr().out


def test_every_landmark_located_or_outside(monkeypatch):
    monkeypatch.setenv("MANSOUB_DATA_DIR", DATA_DIR)
    from mansoub.geo import catchment_of

    landmarks = _read("landmarks.json")
    catchments = _read("catchments.geojson")
    ids = {lm["id"] for lm in landmarks}
    assert {"LM-AUC", "LM-POLICE-SOUTH", "LM-PROS", "LM-MOST", "LM-HOSPITAL"} <= ids
    for lm in landmarks:
        if lm.get("outside_network"):
            continue
        assert "catchment_id" in lm, lm["id"]
        assert catchment_of(lm["lat"], lm["lon"]) == lm["catchment_id"]
    for feature in catchments["features"]:
        assert feature["geometry"]["type"] in ("Polygon", "MultiPolygon")


def test_invariants_1_and_2_hold():
    stations = _read("stations.geojson")["features"]
    catchments = _read("catchments.geojson")["features"]
    by_id = {s["properties"]["id"]: s["properties"] for s in stations}
    assert "LS-CITY-CENTER" in by_id and "TP-MAIN" in by_id
    assert by_id["LS-CITY-CENTER"]["pumps"] == 12
    for catchment in catchments:
        assert catchment["properties"]["station_id"] in by_id
    plants = {sid for sid, p in by_id.items() if p.get("kind") == "treatment_plant"}
    for sid, props in by_id.items():
        if props.get("kind") != "lift_station":
            continue
        seen, cur, reached = set(), sid, False
        while cur and cur not in seen:
            seen.add(cur)
            node = by_id.get(cur)
            if node is None:
                break
            if cur != sid and cur in plants:
                reached = True
                break
            cur = node.get("downstream_id")
        assert reached, sid


def test_street_prefixed_north_south_90_beat_generic_axis():
    from mansoub.triage import triage_rules

    assert triage_rules("شارع التسعين الشمالي غرقان")["landmark_id"] == "LM-RD-90N"
    assert triage_rules("شارع التسعين الجنوبي غرقان")["landmark_id"] == "LM-RD-90S"
