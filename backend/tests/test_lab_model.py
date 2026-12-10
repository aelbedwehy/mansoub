"""GET /api/v1/lab/model, trucks_available input, and the F1 partial-params regression (ui-polish P4)."""

from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REAL_DIR = os.path.join(REPO_ROOT, "data", "new_cairo")

pytestmark = pytest.mark.skipif(
    not os.path.isfile(os.path.join(REAL_DIR, "stations.geojson")),
    reason="data/new_cairo is absent",
)


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("MANSOUB_DATA_DIR", REAL_DIR)
    monkeypatch.delenv("TRUCKS_AVAILABLE", raising=False)
    import main

    main.limiter._storage.reset()
    return TestClient(main.app)


def _dec2(client):
    presets = client.get("/api/v1/lab/presets").json()["presets"]
    return next(p for p in presets if p["id"] == "dec2-replay")


def test_model_returns_calibrated_defaults_and_bounds(client):
    from mansoub.scenario import ScenarioParams

    body = client.get("/api/v1/lab/model").json()
    params = {p["name"]: p for p in body["params"]}
    assert set(params) == set(ScenarioParams.model_fields)
    assert params["ponding_fraction"]["default"] == 0.0008
    assert params["inlet_capture"]["default"] == 0.012
    assert params["ponding_fraction"]["scale"] == params["inlet_capture"]["scale"] == "log"
    assert params["inlet_capture"]["provenance"] == "calibrated"
    assert (params["ponding_fraction"]["min"], params["ponding_fraction"]["max"]) == (0.0005, 0.2)
    assert params["runoff_c"]["default"] == 0.5
    assert {s["id"] for s in body["stations"]} >= {"LS-CITY-CENTER"}
    assert len(body["stations"]) == 8
    cc = next(s for s in body["stations"] if s["id"] == "LS-CITY-CENTER")
    assert cc["capacity_lps"] == 473.21 and cc["provenance"] == "derived"
    assert body["trucks_available"] == {**body["trucks_available"], "default": 25, "min": 0, "max": 200, "provenance": "sourced"}
    assert {c["name"] for c in body["constants"]} == {"flood_threshold_cm", "truck_capacity_m3"}


def test_trucks_available_changes_trucks_assigned(client):
    dec2 = _dec2(client)
    default = client.post("/api/v1/lab/simulate", json=dec2).json()["totals"]
    few = client.post("/api/v1/lab/simulate", json={**dec2, "trucks_available": 5}).json()["totals"]
    assert default["trucks_assigned"] == 25 < default["trucks_needed"]
    assert few["trucks_assigned"] == 5
    assert few["trucks_needed"] == default["trucks_needed"]
    assert client.post("/api/v1/lab/simulate", json={**dec2, "trucks_available": 201}).status_code == 422


def test_unset_trucks_available_keeps_scenario_hash(client):
    dec2 = _dec2(client)
    a = client.post("/api/v1/lab/simulate", json=dec2).json()["scenario_hash"]
    b = client.post("/api/v1/lab/simulate", json={**dec2, "trucks_available": None}).json()["scenario_hash"]
    assert a == b


def test_council_uses_trucks_available(client, monkeypatch):
    import json

    monkeypatch.setenv("COUNCIL_PACE_MS", "0")
    monkeypatch.delenv("COUNCIL_API_KEY", raising=False)
    monkeypatch.delenv("OPENCODE_GO_API_KEY", raising=False)
    monkeypatch.setenv("LLM_CACHE_MODE", "off")
    resp = client.post("/api/v1/lab/council", json={**_dec2(client), "trucks_available": 7})
    events = [json.loads(line) for line in resp.text.splitlines() if line.strip()]
    consensus = next(e for e in events if e["type"] == "consensus")
    assert consensus["prediction"]["trucks_assigned"] == 7


def test_f1_only_runoff_changed_still_floods_city_center_catchments(client):
    """F1: the old panel sent every slider (ponding 0.030) and erased the 2 Dec flood."""
    from mansoub.geo import downstream_chain

    dec2 = _dec2(client)
    base = client.post("/api/v1/lab/simulate", json=dec2).json()
    edited = client.post("/api/v1/lab/simulate", json={**dec2, "params": {"runoff_c": 0.55}}).json()
    flooded = [c for c in edited["catchments"] if c["depth_class"] != "dry"]
    through_cc = [c for c in flooded if "LS-CITY-CENTER" in downstream_chain(c["station_id"])]
    assert len(through_cc) >= base["totals"]["flooded_catchments"] >= 10
    assert edited["root_cause_station"] == "LS-CITY-CENTER"
