"""Router tests (task 5.1): the four endpoints through the real app. No network."""

import asyncio
import json
import os
import shutil
import time

import httpx
import mansoub.triage as triage_mod
import pytest
from fastapi.testclient import TestClient
from mansoub.llm import LLMUnavailable

FIXTURE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "new_cairo")


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("MANSOUB_DATA_DIR", FIXTURE_DIR)
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.delenv("LLM_MODEL", raising=False)
    monkeypatch.setenv("LLM_CACHE_MODE", "off")
    from main import app

    return TestClient(app)


def test_triage_auc_text(client):
    response = client.post("/api/v1/triage", json={"text": "المية لحد الكاوتش قدام الأمريكية"})
    assert response.status_code == 200
    body = response.json()
    assert body["landmark_id"] == "LM-AUC"
    assert body["severity"] == "tire"
    assert body["catchment_id"] == "C-CITY-1"


def test_triage_empty_text_is_422(client):
    response = client.post("/api/v1/triage", json={"text": ""})
    assert response.status_code == 422


def test_replay_path_traversal_is_422(client):
    response = client.post("/api/v1/incidents/replay", json={"incident": "../x"})
    assert response.status_code == 422


def test_replay_unknown_date_is_404(client):
    response = client.post("/api/v1/incidents/replay", json={"incident": "2020-01-01"})
    assert response.status_code == 404


def test_replay_dec_returns_station_fault_with_rules(client):
    response = client.post("/api/v1/incidents/replay", json={"incident": "2026-12-02"})
    assert response.status_code == 200
    body = response.json()
    assert body["diagnosis"]["hypothesis"] == "station_fault"
    assert body["diagnosis"]["station_id"] == "LS-CITY-CENTER"
    assert body["diagnosis"]["method"] == "rules"
    assert "City Center lift station" in body["diagnosis"]["summary_en"]
    assert len(body["reports"]) == 8
    assert body["plan"]["station_crew"] == "LS-CITY-CENTER"
    assert "City Center lift station" in body["plan"]["explanation_en"]


def test_diagnose_returns_english_summary_and_explanation(client):
    response = client.post(
        "/api/v1/incidents/diagnose",
        json={
            "reports": [
                {"id": "r1", "text": "المية لحد الكاوتش قدام الأمريكية"},
                {"id": "r2", "text": "جنوب الأكاديمية غرقان لحد الركبة"},
                {"id": "r3", "text": "عند النائب العام المية لحد الكعب"},
            ]
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert "City Center lift station" in body["diagnosis"]["summary_en"]
    assert "City Center lift station" in body["plan"]["explanation_en"]


def test_slow_llm_does_not_block_network(monkeypatch):
    monkeypatch.setenv("MANSOUB_DATA_DIR", FIXTURE_DIR)
    monkeypatch.delenv("LLM_API_KEY", raising=False)

    def _slow_chat(messages, tools=None, json_mode=False, timeout_s=None):
        time.sleep(0.5)
        raise LLMUnavailable("slow test double")

    monkeypatch.setattr(triage_mod, "chat", _slow_chat)
    import asyncio as asyncio_mod

    real_to_thread = asyncio_mod.to_thread
    offloaded = []

    async def _spy(func, /, *args, **kwargs):
        offloaded.append(getattr(func, "__name__", repr(func)))
        return await real_to_thread(func, *args, **kwargs)

    monkeypatch.setattr(asyncio_mod, "to_thread", _spy)
    from main import app

    async def _run():
        order = []
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as ac:

            async def _triage():
                response = await ac.post("/api/v1/triage", json={"text": "المية لحد الكاوتش"})
                order.append("triage")
                return response

            async def _network():
                response = await ac.get("/api/v1/network")
                order.append("network")
                return response

            triage_response, network_response = await asyncio.gather(_triage(), _network())
        return triage_response, network_response, order

    triage_response, network_response, order = asyncio.run(_run())
    assert triage_response.status_code == 200
    assert network_response.status_code == 200
    assert "triage" in offloaded
    assert order == ["network", "triage"]


def test_network_returns_empty_pipes_for_fixture(client):
    response = client.get("/api/v1/network")
    assert response.status_code == 200
    assert response.json()["pipes"] == {"type": "FeatureCollection", "features": []}


def test_network_returns_pipes_when_present(monkeypatch, tmp_path):
    for name in ("stations.geojson", "catchments.geojson", "landmarks.json"):
        shutil.copy(os.path.join(FIXTURE_DIR, name), tmp_path / name)
    pipes = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {"type": "LineString", "coordinates": [[31.44, 30.014], [31.45, 30.03]]},
                "properties": {"id": "P-1", "kind": "force_main", "provenance": "assumed", "source": "test"},
            }
        ],
    }
    with open(tmp_path / "pipes.geojson", "w", encoding="utf-8") as fh:
        json.dump(pipes, fh)
    monkeypatch.setenv("MANSOUB_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    from main import app

    response = TestClient(app).get("/api/v1/network")
    assert response.status_code == 200
    assert response.json()["pipes"] == pipes


def test_network_detail_empty_for_fixture(client):
    response = client.get("/api/v1/network/detail")
    assert response.status_code == 200
    body = response.json()
    assert body["pipes"] == {"type": "FeatureCollection", "features": []}
    assert body["manholes"] == {"type": "FeatureCollection", "features": []}


def test_eval_latest_returns_fixture_run(client, monkeypatch, tmp_path):
    from mansoub.eval import run_eval

    out = tmp_path / "results"
    run_eval(
        posts_path=os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "fixtures", "eval", "posts-4row.csv"
        ),
        results_dir=str(out),
    )
    monkeypatch.setenv("MANSOUB_EVAL_RESULTS_DIR", str(out))
    response = client.get("/api/v1/eval/latest")
    assert response.status_code == 200
    body = response.json()
    assert body["n_scored"] == 3
    assert body["rules"]["location_exact_accuracy"] == 0.667
    assert body["llm"] == {"status": "not_configured"}
    assert body["labelled_by"] == "human"


def test_eval_latest_missing_is_404(client, monkeypatch, tmp_path):
    monkeypatch.setenv("MANSOUB_EVAL_RESULTS_DIR", str(tmp_path / "empty"))
    response = client.get("/api/v1/eval/latest")
    assert response.status_code == 404


def test_network_detail_returns_files_when_present(monkeypatch, tmp_path):
    for name in ("stations.geojson", "catchments.geojson", "landmarks.json"):
        shutil.copy(os.path.join(FIXTURE_DIR, name), tmp_path / name)
    detail = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {"type": "LineString", "coordinates": [[31.44, 30.014], [31.45, 30.03]]},
                "properties": {"id": "PD-1", "diameter_mm": 600, "slope": 0.004, "provenance": "derived", "source": "gen"},
            }
        ],
    }
    manholes = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [31.44, 30.014]},
                "properties": {"id": "MH-1", "provenance": "derived", "source": "gen"}
            }
        ],
    }
    with open(tmp_path / "pipes_detail.geojson", "w", encoding="utf-8") as fh:
        json.dump(detail, fh)
    with open(tmp_path / "manholes.geojson", "w", encoding="utf-8") as fh:
        json.dump(manholes, fh)
    monkeypatch.setenv("MANSOUB_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    from main import app

    response = TestClient(app).get("/api/v1/network/detail")
    assert response.status_code == 200
    body = response.json()
    assert body["pipes"] == detail
    assert body["manholes"] == manholes


def test_replay_triage_runs_concurrently(monkeypatch):
    monkeypatch.setenv("MANSOUB_DATA_DIR", FIXTURE_DIR)
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    monkeypatch.setenv("LLM_MODEL", "test-model")
    monkeypatch.setenv("LLM_CACHE_MODE", "off")

    def _slow_chat(messages, tools=None, json_mode=False, timeout_s=None):
        time.sleep(0.3)
        raise LLMUnavailable("slow test double")

    import mansoub.diagnosis as diagnosis_mod
    import mansoub.dispatch as dispatch_mod

    monkeypatch.setattr(triage_mod, "chat", _slow_chat)
    monkeypatch.setattr(diagnosis_mod, "chat", _slow_chat)
    monkeypatch.setattr(dispatch_mod, "chat", _slow_chat)
    from main import app as _app  # noqa: F401 — fully initialise main before mansoub.api
    from mansoub.api import _replay_sync
    from mansoub.data import load_incident
    from mansoub.triage import triage

    incident = load_incident("2026-12-02")
    started = time.monotonic()
    result = _replay_sync("2026-12-02")
    elapsed = time.monotonic() - started
    assert elapsed < 1.5

    baseline = [
        triage(report.get("text", ""), report_id=report.get("id") or f"report-{i}")
        for i, report in enumerate(incident.get("reports", []))
    ]
    assert [entry["triage"] for entry in result["reports"]] == baseline
