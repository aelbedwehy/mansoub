"""Agent loop and guardrail tests (tasks 3.2, 3.3). LLM calls are canned."""

import json
import os

import mansoub.diagnosis as diagnosis_mod
import pytest
from mansoub.diagnosis import diagnose_agent
from mansoub.triage import triage_rules

FIXTURE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "new_cairo")
INCIDENT_PATH = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "incidents", "2026-12-02.json")
)


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("MANSOUB_DATA_DIR", FIXTURE_DIR)
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    monkeypatch.setenv("LLM_MODEL", "test-model")
    monkeypatch.setenv("LLM_CACHE_MODE", "off")


def _tool_call(call_id, name, args):
    return {
        "id": call_id,
        "type": "function",
        "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False)},
    }


def _turn(*calls):
    return {"choices": [{"message": {"role": "assistant", "content": None, "tool_calls": list(calls)}}]}


def _install_script(monkeypatch, turns, seen_timeouts=None):
    queue = list(turns)

    def _fake_chat(messages, tools=None, json_mode=False, timeout_s=None):
        assert tools, "agent must pass tool schemas"
        if seen_timeouts is not None:
            seen_timeouts.append(timeout_s)
        return queue.pop(0)

    monkeypatch.setattr(diagnosis_mod, "chat", _fake_chat)


def _three_city_center_reports():
    return [
        triage_rules("المية لحد الكاوتش قدام الأمريكية", report_id="a"),
        triage_rules("جنوب الأكاديمية غرقان لحد الركبة", report_id="b"),
        triage_rules("عند النائب العام المية لحد الكعب", report_id="c"),
    ]


def test_agent_trace_for_agreeing_answer(monkeypatch):
    triaged = _three_city_center_reports()
    _install_script(
        monkeypatch,
        [
            _turn(_tool_call("c1", "get_reports", {})),
            _turn(_tool_call("c2", "catchment_of", {"report_id": "a"})),
            _turn(_tool_call("c3", "catchment_of", {"report_id": "b"})),
            _turn(_tool_call("c4", "catchment_of", {"report_id": "c"})),
            _turn(_tool_call("c5", "station_status", {"station_id": "LS-CITY-CENTER"})),
            _turn(
                _tool_call(
                    "c6",
                    "submit_diagnosis",
                    {
                        "hypothesis": "station_fault",
                        "station_id": "LS-CITY-CENTER",
                        "confidence": 0.9,
                        "summary_ar": "المحطة هي السبب",
                    },
                )
            ),
        ],
    )
    diagnosis = diagnose_agent(triaged)
    assert diagnosis["method"] == "agent"
    assert diagnosis["hypothesis"] == "station_fault"
    assert diagnosis["station_id"] == "LS-CITY-CENTER"
    assert "City Center lift station" in diagnosis["summary_en"]
    assert f"{round(diagnosis['confidence'] * 100)}%" in diagnosis["summary_en"]
    assert len(diagnosis["trace"]) == 6
    assert [s["tool"] for s in diagnosis["trace"]] == [
        "get_reports",
        "catchment_of",
        "catchment_of",
        "catchment_of",
        "station_status",
        "submit_diagnosis",
    ]


def test_guardrail_rejects_contradicting_agent(monkeypatch):
    with open(INCIDENT_PATH, encoding="utf-8") as fh:
        incident = json.load(fh)
    triaged = [triage_rules(r["text"], report_id=r["id"]) for r in incident["reports"]]
    _install_script(
        monkeypatch,
        [
            _turn(_tool_call("c1", "get_reports", {})),
            _turn(
                _tool_call(
                    "c2",
                    "submit_diagnosis",
                    {
                        "hypothesis": "station_fault",
                        "station_id": "LS-EAST",
                        "confidence": 0.95,
                        "summary_ar": "تخمين مخالف للأدلة",
                    },
                )
            ),
        ],
    )
    diagnosis = diagnose_agent(triaged)
    assert diagnosis["method"] == "rules"
    assert diagnosis["hypothesis"] == "station_fault"
    assert diagnosis["station_id"] == "LS-CITY-CENTER"
    guard_steps = [s for s in diagnosis["trace"] if s["tool"] == "guardrail"]
    assert len(guard_steps) == 1
    assert "LS-EAST" in guard_steps[0]["result_summary"]


def test_no_llm_key_returns_rules_trace(monkeypatch):
    monkeypatch.delenv("LLM_API_KEY")

    def _boom(messages, tools=None, json_mode=False, timeout_s=None):
        raise AssertionError("network used without key")

    monkeypatch.setattr(diagnosis_mod, "chat", _boom)
    diagnosis = diagnose_agent(_three_city_center_reports())
    assert diagnosis["method"] == "rules"
    assert diagnosis["hypothesis"] == "station_fault"
    assert any(s["tool"] == "catchment_of" for s in diagnosis["trace"])


def _dec_reports():
    with open(INCIDENT_PATH, encoding="utf-8") as fh:
        incident = json.load(fh)
    return [triage_rules(r["text"], report_id=r["id"]) for r in incident["reports"]]


def _submit(station_id, confidence=0.9):
    return _tool_call(
        "submit",
        "submit_diagnosis",
        {"hypothesis": "station_fault", "station_id": station_id, "confidence": confidence,
         "summary_ar": "المحطة هي السبب"},
    )


def test_eight_report_scripted_run_ends_agent(monkeypatch):
    triaged = _dec_reports()
    located_ids = [r["report_id"] for r in triaged if r["catchment_id"]]
    assert len(located_ids) == 7
    turns = [_turn(_tool_call(f"c{i}", "catchment_of", {"report_id": rid})) for i, rid in enumerate(located_ids)]
    turns.append(_turn(_tool_call("status", "station_status", {"station_id": "LS-CITY-CENTER"})))
    turns.append(_turn(_submit("LS-CITY-CENTER")))
    _install_script(monkeypatch, turns)
    diagnosis = diagnose_agent(triaged)
    assert diagnosis["method"] == "agent"
    assert diagnosis["station_id"] == "LS-CITY-CENTER"
    tools = [s["tool"] for s in diagnosis["trace"]]
    assert tools.count("catchment_of") == 7
    assert tools[-2:] == ["station_status", "submit_diagnosis"]


def test_agent_passes_remaining_timeout(monkeypatch):
    seen = []
    _install_script(monkeypatch, [_turn(_submit("LS-CITY-CENTER"))], seen_timeouts=seen)
    monkeypatch.setenv("LLM_TIMEOUT_S", "20")
    diagnosis = diagnose_agent(_three_city_center_reports())
    assert diagnosis["method"] == "agent"
    assert len(seen) == 1
    assert 0 < seen[0] <= 20


def test_agent_stops_when_deadline_passes(monkeypatch):
    clock = {"now": 100.0}
    calls = []

    def _fake_chat(messages, tools=None, json_mode=False, timeout_s=None):
        calls.append(timeout_s)
        clock["now"] = 1_000.0
        return _turn(_tool_call("c1", "get_reports", {}))

    monkeypatch.setattr(diagnosis_mod, "chat", _fake_chat)
    monkeypatch.setattr(diagnosis_mod.time, "monotonic", lambda: clock["now"])
    monkeypatch.setenv("LLM_TIMEOUT_S", "20")
    diagnosis = diagnose_agent(_three_city_center_reports())
    assert diagnosis["method"] == "rules"
    assert len(calls) == 1
    assert calls[0] == 20.0


def test_id_less_reports_get_stable_ids(monkeypatch):
    triaged = [
        {**triage_rules("المية لحد الكاوتش قدام الأمريكية"), "report_id": None},
        {**triage_rules("جنوب الأكاديمية غرقان لحد الركبة"), "report_id": None},
        {**triage_rules("عند النائب العام المية لحد الكعب"), "report_id": None},
    ]
    assert all("report_id" not in r or r["report_id"] is None for r in triaged)
    rules = diagnosis_mod.diagnose_rules(triaged)
    assert rules["hypothesis"] == "station_fault"
    assert all(e["report_id"] == f"report-{i}" for i, e in enumerate(rules["evidence"]))
    _install_script(
        monkeypatch,
        [
            _turn(_tool_call("c1", "catchment_of", {"report_id": "report-1"})),
            _turn(_submit("LS-CITY-CENTER")),
        ],
    )
    diagnosis = diagnose_agent(triaged)
    assert diagnosis["method"] == "agent"


def test_malformed_tool_arguments_do_not_crash(monkeypatch):
    triaged = _three_city_center_reports()
    bad_call = {
        "id": "c1",
        "type": "function",
        "function": {"name": "catchment_of", "arguments": "[1,2]"},
    }
    _install_script(monkeypatch, [_turn(bad_call), _turn(_submit("LS-CITY-CENTER"))])
    diagnosis = diagnose_agent(triaged)
    assert diagnosis["method"] == "agent"
    assert diagnosis["trace"][0]["args"] == {}
    assert diagnosis["station_id"] == "LS-CITY-CENTER"


def test_non_dict_message_falls_back_to_rules(monkeypatch):
    _install_script(monkeypatch, [{"choices": [{"message": ["not", "a", "dict"]}]}])
    diagnosis = diagnose_agent(_three_city_center_reports())
    assert diagnosis["method"] == "rules"
