"""API tests for /api/v1/lab/{presets,simulate,council} (task A6). No network."""

from __future__ import annotations

import json
import os

import pytest
from fastapi.testclient import TestClient

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FIXTURE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "new_cairo")
REAL_DIR = os.path.join(REPO_ROOT, "data", "new_cairo")


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("MANSOUB_DATA_DIR", FIXTURE_DIR)
    monkeypatch.setenv("COUNCIL_PACE_MS", "0")
    monkeypatch.delenv("COUNCIL_API_KEY", raising=False)
    monkeypatch.delenv("OPENCODE_GO_API_KEY", raising=False)
    monkeypatch.setenv("LLM_CACHE_MODE", "off")
    import main

    # Reset in-memory limiter storage so repeated tests never trip 6/min limits.
    main.limiter._storage.reset()
    return TestClient(main.app)


def test_lab_router_shares_main_limiter():
    import main
    from mansoub import lab_api

    assert lab_api.limiter is main.limiter


def test_get_presets_and_simulate_each(client):
    resp = client.get("/api/v1/lab/presets")
    assert resp.status_code == 200
    presets = resp.json()["presets"]
    assert [p["id"] for p in presets] == ["dec2-replay", "east-cell", "south-blackout", "multi-cell"]

    for preset in presets:
        sim = client.post("/api/v1/lab/simulate", json=preset)
        assert sim.status_code == 200, f"preset {preset['id']} failed: {sim.text}"
        body = sim.json()
        assert body["stations"]
        assert body["catchments"]
        assert "totals" in body


def test_simulate_rejects_outside_shape_with_422_naming_hazard(client):
    bad = {
        "hazards": [
            {
                "id": "R-OUTSIDE",
                "type": "rain",
                "shape": {"kind": "circle", "lat": 30.60, "lon": 31.47, "radius_m": 1000},
                "intensity_mm_h": 25,
                "duration_min": 60,
            }
        ]
    }
    resp = client.post("/api/v1/lab/simulate", json=bad)
    assert resp.status_code == 422
    assert "R-OUTSIDE" in resp.text


def test_simulate_rejects_unknown_station_with_422(client):
    bad = {
        "hazards": [
            {"id": "F-NOPE", "type": "station_fault", "station_id": "LS-NOPE", "capacity_pct": 50}
        ]
    }
    resp = client.post("/api/v1/lab/simulate", json=bad)
    assert resp.status_code == 422
    assert "LS-NOPE" in resp.text


def test_council_stream_ndjson_matches_simulate_on_real_network(monkeypatch):
    monkeypatch.setenv("MANSOUB_DATA_DIR", REAL_DIR)
    monkeypatch.setenv("COUNCIL_PACE_MS", "0")
    monkeypatch.delenv("COUNCIL_API_KEY", raising=False)
    monkeypatch.delenv("OPENCODE_GO_API_KEY", raising=False)
    monkeypatch.setenv("LLM_CACHE_MODE", "off")
    import main

    main.limiter._storage.reset()
    tc = TestClient(main.app)

    presets = tc.get("/api/v1/lab/presets").json()["presets"]
    dec2 = next(p for p in presets if p["id"] == "dec2-replay")
    sim_body = tc.post("/api/v1/lab/simulate", json=dec2).json()

    with tc.stream("POST", "/api/v1/lab/council", json=dec2) as response:
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("application/x-ndjson")
        lines = [line for line in response.iter_lines() if line.strip()]

    events = [json.loads(line) for line in lines]
    assert events[0]["type"] == "session"
    assert events[0]["mode"] == "scripted"
    assert events[-1]["type"] == "done"
    assert events[-2]["type"] == "consensus"

    cons = events[-2]
    assert cons["prediction"]["root_cause_station"] == "LS-CITY-CENTER"
    assert cons["prediction"]["trucks_assigned"] == sim_body["totals"]["trucks_assigned"]
    assert cons["prediction"]["prevention"]["verified"] is True
    assert cons["engine"] == sim_body


def test_council_stream_emits_error_then_done_on_unexpected_exception(client, monkeypatch):
    from mansoub import lab_api

    def _boom(payload, cancel_event=None):
        raise RuntimeError("boom secret-must-not-leak")

    monkeypatch.setattr(lab_api, "run_council", _boom)
    dec2 = client.get("/api/v1/lab/presets").json()["presets"][0]

    with client.stream("POST", "/api/v1/lab/council", json=dec2) as response:
        assert response.status_code == 200
        lines = [line for line in response.iter_lines() if line.strip()]

    events = [json.loads(line) for line in lines]
    assert events[0]["type"] == "error"
    assert "secret-must-not-leak" not in events[0]["message"]
    assert events[-1] == {"type": "done"}
