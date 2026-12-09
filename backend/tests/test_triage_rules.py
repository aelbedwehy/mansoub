"""Deterministic triage table over the 8 reconstructed 2 Dec reports (task 2.1).

Expected values are written by hand from reading the report texts.
"""

import json
import os

import mansoub.triage as triage_mod
import pytest
from mansoub.triage import triage_rules

FIXTURE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "new_cairo")

INCIDENT_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "incidents", "2026-12-02.json"
)

# report_id -> (expected landmark_id, expected severity)
EXPECTED = {
    "R-001": ("LM-AUC", "unknown"),
    "R-002": ("LM-POLICE-SOUTH", "tire"),
    "R-003": ("LM-PROS", "knee"),
    "R-004": (None, "unknown"),
    "R-005": ("LM-PROS", "car_seat"),
    "R-006": ("LM-AUC", "tire"),
    "R-007": ("LM-MOST", "unknown"),
    "R-008": ("LM-HOSPITAL", "unknown"),
}


def _reports():
    with open(os.path.normpath(INCIDENT_PATH), encoding="utf-8") as fh:
        return json.load(fh)["reports"]


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("MANSOUB_DATA_DIR", FIXTURE_DIR)


def test_all_eight_reports_match_handwritten_table():
    reports = {r["id"]: r for r in _reports()}
    assert set(reports) == set(EXPECTED)
    for report_id, (landmark_id, severity) in EXPECTED.items():
        result = triage_rules(reports[report_id]["text"], report_id=report_id)
        assert result["landmark_id"] == landmark_id, report_id
        assert result["severity"] == severity, report_id
        assert result["method"] == "rules"


def test_r004_has_no_location_and_unknown_severity():
    reports = {r["id"]: r for r in _reports()}
    result = triage_rules(reports["R-004"]["text"], report_id="R-004")
    assert result["landmark_id"] is None
    assert result["lat"] is None and result["lon"] is None and result["catchment_id"] is None
    assert result["severity"] == "unknown"
    assert result["confidence"] <= 0.3


def test_r006_english_maps_to_auc_tire():
    reports = {r["id"]: r for r in _reports()}
    result = triage_rules(reports["R-006"]["text"], report_id="R-006")
    assert result["landmark_id"] == "LM-AUC"
    assert result["severity"] == "tire"


def test_ascii_keywords_need_word_boundaries():
    assert triage_rules("The entire street is wet")["severity"] == "unknown"
    assert triage_rules("sauce on the road")["landmark_id"] is None


def test_name_ar_matches_without_alias(monkeypatch):
    monkeypatch.setattr(
        triage_mod,
        "get_landmarks",
        lambda: [
            {
                "id": "LM-X",
                "name_ar": "كوبرى الحدائق",
                "aliases": ["something else"],
                "lat": 30.05,
                "lon": 31.55,
                "critical": False,
            }
        ],
    )
    result = triage_rules("المية عند كوبري الحدائق")
    assert result["landmark_id"] == "LM-X"
