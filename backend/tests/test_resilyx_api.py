"""Integration checks through the published demo and its API."""

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)
API = "/api/v1/resilyx"


def scenario():
    response = client.get(f"{API}/scenarios")
    assert response.status_code == 200
    (record,) = response.json()["scenarios"]
    return record


def test_demo_entry_and_legacy_urls():
    # Decision 33: the cover sheet at / links all pages; RESILYX stays at /resilyx.
    assert b"resilyx" in client.get("/").content.lower()
    assert b"resilyx" in client.get("/resilyx").content.lower()
    assert client.get("/?autoplay=1").content == client.get("/flood-ops").content
    assert b'id="replay-btn"' in client.get("/flood-ops").content


def test_run_is_reproducible_and_provenance_is_linked(monkeypatch):
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    record = scenario()
    request = {"scenario_id": record["scenario_id"], **record["defaults"]}
    first = client.post(f"{API}/runs", json=request)
    assert first.status_code == 200, first.text
    second = client.post(f"{API}/runs", json=request)
    assert second.status_code == 200, second.text
    run, replay = first.json(), second.json()
    assert run["run_id"] == replay["run_id"]
    assert run["timeline"] == replay["timeline"]
    assert run["dataset_sha256"] == record["dataset_sha256"]
    assert run["seed"] == request["seed"]
    assert {plan["strategy"] for plan in run["strategies"]} == {"B1", "B2", "B3", "B4"}
    assert [plan["metrics"] for plan in run["strategies"]] == [plan["metrics"] for plan in replay["strategies"]]
    assert run["selection"]["status"] == "FEASIBLE"
    plan, = (plan for plan in run["strategies"] if plan["strategy"] == run["selection"]["strategy_id"])
    assert not plan["violations"]
    roles = {event["role"] for event in run["agent_events"]}
    assert roles == {"infrastructure", "hazard", "public_impact", "logistics", "finance", "commander"}
    assert all(event["source"] == "fallback" for event in run["agent_events"])
    assert all(event["evidence_ids"] for event in run["agent_events"])


def test_invalid_input_is_explicit_and_no_plan_keeps_the_trace():
    record = scenario()
    request = {"scenario_id": record["scenario_id"], **record["defaults"]}
    for update in ({"seed": -1}, {"crews": True}, {"severity": "unknown"}, {"scenario_id": "missing"}):
        assert client.post(f"{API}/runs", json={**request, **update}).status_code == 422
    response = client.post(f"{API}/runs", json={**request, "crews": 0})
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["timeline"]
    assert result["selection"]["status"] == "NO_FEASIBLE_PLAN_FOUND"
    assert result["selection"]["strategy_id"] is None
    assert all(plan["reasons"] for plan in result["strategies"])
