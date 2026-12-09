"""LLM triage path with validation and fallback (task 2.3). No network."""

import json
import os

import mansoub.triage as triage_mod
import pytest
from mansoub.llm import LLMUnavailable
from mansoub.triage import triage

FIXTURE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "new_cairo")
TEXT = "المية لحد الكاوتش قدام الأمريكية"


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("MANSOUB_DATA_DIR", FIXTURE_DIR)
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    monkeypatch.setenv("LLM_MODEL", "test-model")
    monkeypatch.setenv("LLM_CACHE_MODE", "off")


def _llm_response(payload):
    return {"choices": [{"message": {"content": json.dumps(payload, ensure_ascii=False)}}]}


def test_valid_llm_output_uses_landmark_coordinates(monkeypatch):
    monkeypatch.setattr(
        triage_mod,
        "chat",
        lambda messages, tools=None, json_mode=False: _llm_response(
            {"landmark_id": "LM-AUC", "severity": "tire", "confidence": 0.9, "rationale": "matched AUC"}
        ),
    )
    result = triage(TEXT, report_id="R-x")
    assert result["method"] == "llm"
    assert result["landmark_id"] == "LM-AUC"
    assert (result["lat"], result["lon"]) == (30.0197, 31.5)
    assert result["catchment_id"] == "C-CITY-1"
    assert result["severity"] == "tire"


def test_unknown_landmark_id_falls_back_to_rules(monkeypatch):
    monkeypatch.setattr(
        triage_mod,
        "chat",
        lambda messages, tools=None, json_mode=False: _llm_response(
            {"landmark_id": "LM-NOWHERE", "severity": "tire", "confidence": 0.9, "rationale": "bad"}
        ),
    )
    result = triage(TEXT, report_id="R-x")
    assert result["method"] == "rules"
    assert result["landmark_id"] == "LM-AUC"


def test_llm_unavailable_falls_back_to_rules(monkeypatch):
    def _boom(messages, tools=None, json_mode=False, timeout_s=None):
        raise LLMUnavailable("down")

    monkeypatch.setattr(triage_mod, "chat", _boom)
    result = triage(TEXT, report_id="R-x")
    assert result["method"] == "rules"
    assert result["landmark_id"] == "LM-AUC"
    assert result["severity"] == "tire"


def test_list_landmark_id_falls_back_to_rules(monkeypatch):
    monkeypatch.setattr(
        triage_mod,
        "chat",
        lambda messages, tools=None, json_mode=False, timeout_s=None: _llm_response(
            {"landmark_id": ["LM-AUC"], "severity": "tire", "confidence": 0.9, "rationale": "bad shape"}
        ),
    )
    result = triage(TEXT, report_id="R-x")
    assert result["method"] == "rules"
    assert result["landmark_id"] == "LM-AUC"
