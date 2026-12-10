"""Dispatch tests (tasks 4.1, 4.2): allocation rules and the explanation guard."""

import json
import os

import mansoub.dispatch as dispatch_mod
import pytest
from mansoub.diagnosis import diagnose_rules
from mansoub.dispatch import explain, explain_en, plan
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
    monkeypatch.delenv("TRUCKS_AVAILABLE", raising=False)


def _dec_inputs():
    with open(INCIDENT_PATH, encoding="utf-8") as fh:
        incident = json.load(fh)
    triaged = [triage_rules(r["text"], report_id=r["id"]) for r in incident["reports"]]
    return diagnose_rules(triaged), triaged


def test_station_fault_plan_covers_every_location_within_cap():
    diagnosis, triaged = _dec_inputs()
    assert diagnosis["hypothesis"] == "station_fault"
    result = plan(diagnosis, triaged)
    assert result["station_crew"] == "LS-CITY-CENTER"
    assert len(result["truck_assignments"]) == 5
    assert all(a["trucks"] >= 1 for a in result["truck_assignments"])
    assert sum(a["trucks"] for a in result["truck_assignments"]) <= 25
    assert any("sourced: Youm7" in a["source"] for a in result["assumptions"])


def test_critical_site_scores_first():
    triaged = [
        triage_rules("الطريق عند مستشفى القوات الجوية فيه تجمعات مية", report_id="a"),
        triage_rules("التجمع الأول فيه تجمعات مية", report_id="b"),
    ]
    diagnosis = {"hypothesis": "local_blockage", "station_id": None}
    result = plan(diagnosis, triaged)
    assert result["station_crew"] is None
    by_id = {a["location_id"]: a for a in result["truck_assignments"]}
    assert by_id["LM-HOSPITAL"]["priority_score"] > by_id["LM-FAR"]["priority_score"]
    assert by_id["LM-HOSPITAL"]["trucks"] >= by_id["LM-FAR"]["trucks"]


def test_plan_is_reproducible():
    diagnosis, triaged = _dec_inputs()
    assert plan(diagnosis, triaged) == plan(diagnosis, triaged)


def test_truck_cap_with_more_locations_than_trucks():
    diagnosis, triaged = _dec_inputs()
    result = plan(diagnosis, triaged, trucks_available=2)
    assert sum(a["trucks"] for a in result["truck_assignments"]) == 2
    assert len([a for a in result["truck_assignments"] if a["trucks"] == 1]) == 2


def _chat_with(monkeypatch, text):
    monkeypatch.setattr(
        dispatch_mod, "chat", lambda messages, tools=None, json_mode=False: {"choices": [{"message": {"content": text}}]}
    )


def test_explanation_with_invented_number_uses_template(monkeypatch):
    diagnosis, triaged = _dec_inputs()
    plan_data = plan(diagnosis, triaged, trucks_available=5)
    _chat_with(monkeypatch, "سنرسل 40 سيارة شفط إلى المحطة")
    assert explain(plan_data) == dispatch_mod._template(plan_data)


def test_explanation_with_plan_numbers_is_kept(monkeypatch):
    diagnosis, triaged = _dec_inputs()
    plan_data = plan(diagnosis, triaged, trucks_available=5)
    total = sum(a["trucks"] for a in plan_data["truck_assignments"])
    places = len(plan_data["truck_assignments"])
    _chat_with(monkeypatch, f"سنوزع {total} سيارات على {places} مواقع")
    assert explain(plan_data) == f"سنوزع {total} سيارات على {places} مواقع"


def test_explanation_without_llm_is_template(monkeypatch):
    monkeypatch.delenv("LLM_API_KEY")
    diagnosis, triaged = _dec_inputs()
    plan_data = plan(diagnosis, triaged, trucks_available=5)
    assert explain(plan_data) == dispatch_mod._template(plan_data)


def _located_report(landmark_id, lat, lon, catchment_id, severity, report_id):
    return {
        "report_id": report_id,
        "landmark_id": landmark_id,
        "lat": lat,
        "lon": lon,
        "catchment_id": catchment_id,
        "severity": severity,
        "confidence": 0.8,
        "method": "rules",
        "evidence": "",
    }


def test_operational_numbers_only_guard(monkeypatch):
    diagnosis, triaged = _dec_inputs()
    plan_data = plan(diagnosis, triaged)
    for text in ("سنرسل 30 سيارة شفط", "سنرسل ٣٠ سيارة شفط"):
        _chat_with(monkeypatch, text)
        assert explain(plan_data) == dispatch_mod._template(plan_data)


def test_empty_and_long_explanations_use_template(monkeypatch):
    diagnosis, triaged = _dec_inputs()
    plan_data = plan(diagnosis, triaged)
    for text in ("", "   ", "خطة جيدة " * 200):
        _chat_with(monkeypatch, text)
        assert explain(plan_data) == dispatch_mod._template(plan_data)


def test_largest_remainder_divmod_order():
    triaged = [
        _located_report("LM-AUC", 30.0197, 31.5, "C-CITY-1", "car_seat", f"a{i}") for i in range(4)
    ] + [
        _located_report("LM-FAR", 30.05, 31.55, "C-EAST-1", "unknown", "b"),
        _located_report("LM-MOST", 30.023, 31.43, "C-NORTH-1", "unknown", "c"),
    ]
    diagnosis = {"hypothesis": "local_blockage", "station_id": None}
    result = plan(diagnosis, triaged, trucks_available=5)
    by_id = {a["location_id"]: a["trucks"] for a in result["truck_assignments"]}
    assert by_id == {"LM-AUC": 3, "LM-FAR": 1, "LM-MOST": 1}


def test_rank_tie_prefers_known_severity():
    base = _located_report("LM-AUC", 30.0197, 31.5, "C-CITY-1", "unknown", "a")
    ankle = _located_report("LM-AUC", 30.0197, 31.5, "C-CITY-1", "ankle", "b")
    diagnosis = {"hypothesis": "local_blockage", "station_id": None}
    first = plan(diagnosis, [base, ankle])["truck_assignments"][0]
    second = plan(diagnosis, [ankle, base])["truck_assignments"][0]
    assert first["reason_codes"][0] == "max_severity:ankle"
    assert second["reason_codes"][0] == "max_severity:ankle"


def test_trucks_assumption_source_depends_on_value():
    diagnosis, triaged = _dec_inputs()
    default_sources = {a["parameter"]: a["source"] for a in plan(diagnosis, triaged)["assumptions"]}
    assert default_sources["TRUCKS_AVAILABLE"] == "sourced: Youm7"
    custom_sources = {a["parameter"]: a["source"] for a in plan(diagnosis, triaged, trucks_available=5)["assumptions"]}
    assert custom_sources["TRUCKS_AVAILABLE"] == "assumed"


def test_negative_truck_fleet_clamps_to_zero():
    diagnosis, triaged = _dec_inputs()
    result = plan(diagnosis, triaged, trucks_available=-3)
    assert result["trucks_available"] == 0
    assert result["truck_assignments"] == []


def test_explain_en_station_fault_and_local_blockage():
    diagnosis, triaged = _dec_inputs()
    fault_plan = plan(diagnosis, triaged, trucks_available=25)
    text_fault = explain_en(fault_plan)
    assert "City Center lift station" in text_fault
    assert "25 suction trucks" in text_fault
    assert "5 locations" in text_fault

    local_plan = plan({"hypothesis": "local_blockage", "station_id": None}, triaged[:1], trucks_available=1)
    text_local = explain_en(local_plan)
    assert "1 suction truck" in text_local
    assert "1 location" in text_local
    assert "no fixed station crew" in text_local
