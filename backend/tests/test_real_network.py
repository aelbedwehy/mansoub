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
