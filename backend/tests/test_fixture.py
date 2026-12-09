"""Fixture contract tests (task 1.2): invariants 1-4 of docs/12-data-contract.md."""

import json
import os

import pytest

FIXTURE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "new_cairo")


@pytest.fixture()
def bundle():
    def _load(name):
        with open(os.path.join(FIXTURE_DIR, name), encoding="utf-8") as fh:
            return json.load(fh)

    return {
        "stations": _load("stations.geojson")["features"],
        "catchments": _load("catchments.geojson")["features"],
        "landmarks": _load("landmarks.json"),
        "manifest": _load("manifest.json"),
    }


def _props(feature):
    return feature.get("properties") or {}


def test_all_four_files_load_with_expected_counts(bundle):
    assert len(bundle["stations"]) == 4
    assert len(bundle["catchments"]) == 4
    assert len(bundle["landmarks"]) == 6
    assert bundle["manifest"]["counts"] == {"catchments": 4, "landmarks": 6, "stations": 4}


def test_invariant_1_every_catchment_station_exists(bundle):
    station_ids = {_props(s).get("id") for s in bundle["stations"]}
    for catchment in bundle["catchments"]:
        assert _props(catchment).get("station_id") in station_ids


def test_invariant_2_every_lift_station_reaches_a_plant_without_cycles(bundle):
    by_id = {_props(s).get("id"): _props(s) for s in bundle["stations"]}
    plants = {sid for sid, props in by_id.items() if props.get("kind") == "treatment_plant"}
    assert plants, "fixture needs at least one treatment plant"
    for sid, props in by_id.items():
        if props.get("kind") != "lift_station":
            continue
        seen = set()
        current = sid
        reached_plant = False
        while current and current not in seen:
            seen.add(current)
            node = by_id.get(current)
            if node is None:
                break
            if current != sid and current in plants:
                reached_plant = True
                break
            current = node.get("downstream_id")
        assert reached_plant, f"{sid} has no downstream path to a treatment plant"


def test_invariant_3_every_landmark_inside_exactly_one_catchment(bundle):
    from mansoub.geo import point_in_polygon

    for landmark in bundle["landmarks"]:
        hits = 0
        for catchment in bundle["catchments"]:
            ring = (catchment.get("geometry") or {}).get("coordinates", [[]])[0]
            if point_in_polygon(landmark["lon"], landmark["lat"], ring):
                hits += 1
        if landmark.get("outside_network"):
            continue
        assert hits == 1, f"{landmark['id']} lies in {hits} catchments"


def test_invariant_4_dec_flood_areas_share_city_center_catchment(monkeypatch):
    monkeypatch.setenv("MANSOUB_DATA_DIR", FIXTURE_DIR)
    from mansoub.data import catchments_by_id
    from mansoub.geo import catchment_of
    by_id = catchments_by_id()
    auc = catchment_of(30.0197, 31.5000)
    police = catchment_of(30.0060, 31.4300)
    pros = catchment_of(30.0130, 31.4370)
    assert auc is not None and police is not None and pros is not None
    stations = {by_id[c]["station_id"] for c in (auc, police, pros)}
    assert stations == {"LS-CITY-CENTER"}
