"""Agent council tests (task A5 + Addendum #2 & #3). Never hits the network."""

from __future__ import annotations

import json
import os
import time

import pytest
from hypothesis import given, settings
from mansoub import council, llm, scenario
from mansoub.council import run_council, verify_numbers
from mansoub.llm import LLMUnavailable
from mansoub.scenario import get_presets, simulate
from tests.test_scenario_properties import _mixed_scenario

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FIXTURE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "new_cairo")
REAL_DIR = os.path.join(REPO_ROOT, "data", "new_cairo")


@pytest.fixture(autouse=True)
def _clean_council_env(monkeypatch):
    monkeypatch.setenv("COUNCIL_PACE_MS", "0")
    monkeypatch.delenv("COUNCIL_API_KEY", raising=False)
    monkeypatch.delenv("OPENCODE_GO_API_KEY", raising=False)
    monkeypatch.delenv("COUNCIL_BASE_URL", raising=False)
    monkeypatch.delenv("COUNCIL_MODELS", raising=False)
    monkeypatch.setenv("LLM_CACHE_MODE", "off")


def test_scripted_council_reaches_consensus_on_dec2_replay(monkeypatch):
    monkeypatch.setenv("MANSOUB_DATA_DIR", REAL_DIR)
    dec2 = next(p for p in get_presets() if p["id"] == "dec2-replay")
    engine_res = simulate(dec2)

    events = list(run_council(dec2))
    assert events[0]["type"] == "session"
    assert events[0]["mode"] == "scripted"
    assert events[0]["session_id"].startswith("c-")
    assert len(events[0]["session_id"]) == 14
    assert len(events[0]["agents"]) == 5
    assert events[-1]["type"] == "done"

    cons = [e for e in events if e["type"] == "consensus"]
    assert len(cons) == 1
    assert events[-2]["type"] == "consensus"
    assert not [e for e in events if e["type"] == "error"]

    messages = [e for e in events if e["type"] == "message"]
    assert len(messages) <= 24
    assert {m["agent"] for m in messages} == {"hydro", "network", "field", "auditor", "commander"}
    assert all(m["verified"] is True for m in messages)
    assert all(m["source"] == "scripted" for m in messages)

    tools = [e for e in events if e["type"] == "tool"]
    for proposer in ("hydro", "network", "field"):
        assert any(t["agent"] == proposer for t in tools)
    sens_tools = [t for t in tools if t["name"] == "sensitivity"]
    assert len(sens_tools) == 4
    assert {t["args"]["param"] for t in sens_tools} == {"runoff_c", "inlet_capture"}

    votes = [e for e in events if e["type"] == "vote"]
    assert len(votes) == 4

    pred = cons[0]["prediction"]
    assert pred["root_cause_station"] == "LS-CITY-CENTER"
    assert pred["trucks_assigned"] == engine_res["totals"]["trucks_assigned"]
    engine_flooded = {c["id"]: c["depth_class"] for c in engine_res["catchments"] if c["depth_class"] != "dry"}
    pred_flooded = {c["catchment_id"]: c["depth_class"] for c in pred["flooded"]}
    assert pred_flooded == engine_flooded

    # Prevention check included and stated in Commander's final message (dec2-replay is fixable!).
    assert pred["prevention"]["verified"] is True
    assert pred["prevention"]["possible"] is True
    assert [f["station_id"] for f in pred["prevention"]["fixes"]] == ["LS-CITY-CENTER"]
    assert messages[-1]["agent"] == "commander"
    assert "LS-CITY-CENTER" in messages[-1]["text"]
    assert "prevention" in messages[-1]["text"].lower()


def test_council_states_verified_min_fix_on_fixable_scenario(monkeypatch):
    monkeypatch.setenv("MANSOUB_DATA_DIR", REAL_DIR)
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
    events = list(run_council(req))
    cons = next(e for e in events if e["type"] == "consensus")
    prev = cons["prediction"]["prevention"]
    assert prev["possible"] is True
    assert prev["verified"] is True
    assert any(f["station_id"] == "LS-CITY-CENTER" for f in prev["fixes"])

    messages = [e for e in events if e["type"] == "message"]
    assert all(m["verified"] is True for m in messages)
    assert messages[-1]["agent"] == "commander"
    assert "LS-CITY-CENTER" in messages[-1]["text"]


def test_number_guard_catches_invented_numbers_and_allows_entity_ids():
    sources = [{"trucks_assigned": 25, "depth_cm": 15.2, "load_ratio": 0.85}]
    masks = ["C-D05-2", "LS-CITY-CENTER", "R1", "Point 90 Mall"]

    assert verify_numbers("Catchment C-D05-2 at 15.2 cm near Point 90 Mall gets 25 trucks under R1.", sources, masks)
    assert verify_numbers("Load reached 85% at LS-CITY-CENTER with 15 cm ponding.", sources, masks)
    assert not verify_numbers("We need 92 trucks at C-D05-2 right now.", sources, masks)
    assert not verify_numbers("نحتاج ٩٢ سيارة شفط فورا.", sources, masks)


def test_llm_mode_success_headers_and_number_guard(monkeypatch, capsys):
    monkeypatch.setenv("MANSOUB_DATA_DIR", FIXTURE_DIR)
    monkeypatch.setenv("COUNCIL_API_KEY", "secret-key-xyz")
    dec2 = next(p for p in get_presets() if p["id"] == "dec2-replay")
    engine_res = simulate(dec2)
    flooded_ids = [c["id"] for c in engine_res["catchments"] if c["depth_class"] != "dry"]
    seen_calls = []

    def _fake_chat_with(base_url, api_key, model, messages, tools=None, json_mode=False, timeout_s=None, headers=None):
        seen_calls.append(
            {
                "base_url": base_url,
                "api_key": api_key,
                "model": model,
                "json_mode": json_mode,
                "headers": headers,
            }
        )
        user_obj = json.loads(messages[1]["content"])
        phase = user_obj["phase"]
        if phase == "propose":
            body = {
                "text": f"Analysis for {flooded_ids[0]} shows 92 trucks might be imagined.",
                "proposal": {
                    "flooded": flooded_ids,
                    "worst": {"catchment_id": flooded_ids[0], "depth_class": "tire"},
                    "root_cause_station": "LS-CITY-CENTER",
                    "first_flood_min": 5,
                    "confidence": 0.8,
                },
                "vote": None,
            }
        elif phase == "vote":
            body = {
                "text": "Agree with the baseline prediction.",
                "proposal": None,
                "vote": {"decision": "agree", "reason": "Verified against engine numbers."},
            }
        else:
            body = {"text": f"Monitoring {flooded_ids[0]} and LS-CITY-CENTER.", "proposal": None, "vote": None}
        return {"choices": [{"message": {"content": json.dumps(body)}}]}

    monkeypatch.setattr(council, "chat_with", _fake_chat_with)

    events = list(run_council(dec2))
    assert events[0]["mode"] == "llm"
    session_id = events[0]["session_id"]
    assert seen_calls
    assert all(c["base_url"] == "https://opencode.ai/inference/go/openai/v1" for c in seen_calls)
    assert all(c["json_mode"] is True for c in seen_calls)
    assert all(c["headers"] == {"x-opencode-session": f"mansoub-council-{session_id}"} for c in seen_calls)
    assert "secret-key-xyz" not in capsys.readouterr().out

    messages = [e for e in events if e["type"] == "message"]
    assert all(m["source"] == "llm" for m in messages)
    # The invented "92 trucks" in propose turns must be flagged verified: false.
    propose_msgs = [m for m in messages if m["phase"] == "propose"]
    assert propose_msgs and all(m["verified"] is False for m in propose_msgs)
    assert events[-2]["type"] == "consensus"
    assert events[-1]["type"] == "done"


def test_llm_mode_one_model_500_falls_back_and_finishes(monkeypatch):
    monkeypatch.setenv("MANSOUB_DATA_DIR", FIXTURE_DIR)
    monkeypatch.setenv("OPENCODE_GO_API_KEY", "go-secret-1")
    dec2 = next(p for p in get_presets() if p["id"] == "dec2-replay")

    def _flaky_chat_with(base_url, api_key, model, messages, tools=None, json_mode=False, timeout_s=None, headers=None):
        if model == "deepseek-v4.1-flash":
            raise LLMUnavailable("LLM returned status 500")
        user_obj = json.loads(messages[1]["content"])
        phase = user_obj["phase"]
        if phase == "propose":
            return {"choices": [{"message": {"content": "not valid json"}}]}
        if phase == "vote":
            return {
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "text": "Agree with engine results.",
                                    "proposal": None,
                                    "vote": {"decision": "agree", "reason": "Matches tool evidence."},
                                }
                            )
                        }
                    }
                ]
            }
        return {
            "choices": [
                {
                    "message": {
                        "content": json.dumps({"text": "Proceeding with LS-CITY-CENTER.", "proposal": None, "vote": None})
                    }
                }
            ]
        }

    monkeypatch.setattr(council, "chat_with", _flaky_chat_with)

    events = list(run_council(dec2))
    messages = [e for e in events if e["type"] == "message"]
    network_msgs = [m for m in messages if m["agent"] == "network"]
    assert network_msgs and all(m["source"] == "fallback" for m in network_msgs)
    propose_msgs = [m for m in messages if m["phase"] == "propose"]
    assert all(m["source"] == "fallback" for m in propose_msgs)
    assert any(m["source"] == "llm" for m in messages)
    assert events[-2]["type"] == "consensus"
    assert events[-1]["type"] == "done"


def test_llm_mode_bounded_even_when_all_agents_object(monkeypatch):
    monkeypatch.setenv("MANSOUB_DATA_DIR", FIXTURE_DIR)
    monkeypatch.setenv("COUNCIL_API_KEY", "test-key")
    dec2 = next(p for p in get_presets() if p["id"] == "dec2-replay")

    def _always_object(base_url, api_key, model, messages, tools=None, json_mode=False, timeout_s=None, headers=None):
        user_obj = json.loads(messages[1]["content"])
        if user_obj["phase"] == "vote":
            return {
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "text": "Objecting to draft.",
                                    "proposal": None,
                                    "vote": {"decision": "object", "reason": "Need another sensitivity check."},
                                }
                            )
                        }
                    }
                ]
            }
        return {
            "choices": [
                {
                    "message": {
                        "content": json.dumps({"text": "Discussing LS-CITY-CENTER.", "proposal": None, "vote": None})
                    }
                }
            ]
        }

    monkeypatch.setattr(council, "chat_with", _always_object)
    events = list(run_council(dec2))
    messages = [e for e in events if e["type"] == "message"]
    assert len(messages) <= 24
    cons = [e for e in events if e["type"] == "consensus"]
    assert len(cons) == 1
    assert cons[0]["rounds"] == 3  # initial round + 2 revise rounds
    assert events[-1]["type"] == "done"


def test_replay_mode_without_key_runs_llm_from_cache(monkeypatch, tmp_path):
    monkeypatch.setenv("MANSOUB_DATA_DIR", FIXTURE_DIR)
    monkeypatch.setattr(llm, "CACHE_DIR", str(tmp_path))
    dec2 = next(p for p in get_presets() if p["id"] == "dec2-replay")

    # 1. Record a full LLM run using mocked httpx transport (no real network).
    monkeypatch.setenv("COUNCIL_API_KEY", "rec-key")
    monkeypatch.setenv("LLM_CACHE_MODE", "record")
    import httpx

    def _handler(request):
        body = json.loads(request.content.decode("utf-8"))
        user_obj = json.loads(body["messages"][1]["content"])
        phase = user_obj["phase"]
        if phase == "vote":
            content = json.dumps(
                {
                    "text": "Agree with cached baseline.",
                    "proposal": None,
                    "vote": {"decision": "agree", "reason": "Matches engine."},
                }
            )
        elif phase == "propose":
            content = json.dumps(
                {
                    "text": "Proposing baseline for LS-CITY-CENTER.",
                    "proposal": {
                        "flooded": ["C-CITY-1"],
                        "worst": {"catchment_id": "C-CITY-1", "depth_class": "tire"},
                        "root_cause_station": "LS-CITY-CENTER",
                        "first_flood_min": 5,
                        "confidence": 0.85,
                    },
                    "vote": None,
                }
            )
        else:
            content = json.dumps({"text": "Cached turn on LS-CITY-CENTER.", "proposal": None, "vote": None})
        return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})

    transport = httpx.MockTransport(_handler)
    real_client = httpx.Client

    def _mock_client(*args, **kwargs):
        kwargs["transport"] = transport
        return real_client(*args, **kwargs)

    monkeypatch.setattr(httpx, "Client", _mock_client)
    rec_events = list(run_council(dec2))
    assert rec_events[0]["mode"] == "llm"

    # 2. Replay with NO API key and a network-blocking httpx client.
    monkeypatch.delenv("COUNCIL_API_KEY")
    monkeypatch.setenv("LLM_CACHE_MODE", "replay")

    def _boom(*args, **kwargs):
        raise AssertionError("network must not be touched in replay mode")

    monkeypatch.setattr(httpx, "Client", _boom)
    rep_events = list(run_council(dec2))
    assert rep_events[0]["mode"] == "llm"
    rep_msgs = [e for e in rep_events if e["type"] == "message"]
    assert rep_msgs and all(m["source"] == "llm" for m in rep_msgs)
    assert rep_events[-2]["type"] == "consensus"
    assert rep_events[-1]["type"] == "done"


def test_scripted_council_speed_targets_on_real_network(monkeypatch):
    monkeypatch.setenv("MANSOUB_DATA_DIR", REAL_DIR)
    monkeypatch.setenv("COUNCIL_PACE_MS", "0")
    dec2 = next(p for p in get_presets() if p["id"] == "dec2-replay")
    simulate(dec2)  # warmup cached network index

    t0 = time.perf_counter()
    first_msg_s = None
    for ev in run_council(dec2):
        if ev["type"] == "message" and first_msg_s is None:
            first_msg_s = time.perf_counter() - t0
    total_s = time.perf_counter() - t0

    assert first_msg_s is not None and first_msg_s < 1.0, f"first message took {first_msg_s:.3f}s"
    assert total_s < 2.0, f"full scripted session took {total_s:.3f}s"


@settings(max_examples=100, deadline=None)
@given(payload=_mixed_scenario())
def test_100_random_scripted_sessions_zero_unverified_numbers(payload):
    """Addendum #2: across 100 random valid scenarios, 0 unverified numbers, <=24 msgs, exact consensus."""
    engine_res = simulate(payload)
    events = list(run_council(payload))

    assert events[0]["type"] == "session"
    assert events[-1]["type"] == "done"
    cons = [e for e in events if e["type"] == "consensus"]
    assert len(cons) == 1

    messages = [e for e in events if e["type"] == "message"]
    assert len(messages) <= 24
    unverified = [m for m in messages if not m["verified"]]
    assert not unverified, f"unverified scripted message(s): {unverified}"

    sens_calls = [e for e in events if e["type"] == "tool" and e["name"] == "sensitivity"]
    assert len(sens_calls) <= 4

    pred = cons[0]["prediction"]
    engine_flooded = {c["id"]: c["depth_class"] for c in engine_res["catchments"] if c["depth_class"] != "dry"}
    pred_flooded = {c["catchment_id"]: c["depth_class"] for c in pred["flooded"]}
    assert pred_flooded == engine_flooded
    assert pred["root_cause_station"] == engine_res["root_cause_station"]
    assert pred["trucks_assigned"] == engine_res["totals"]["trucks_assigned"]
    assert pred["prevention"]["verified"] is True
