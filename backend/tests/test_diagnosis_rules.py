"""Diagnosis rule tests (task 3.1): the 2 Dec pattern, scattered, insufficient."""

import json
import os

import pytest
from mansoub.diagnosis import diagnose_rules
from mansoub.triage import triage_rules

FIXTURE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "new_cairo")
INCIDENT_PATH = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "incidents", "2026-12-02.json")
)


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("MANSOUB_DATA_DIR", FIXTURE_DIR)


def _dec_reports():
    with open(INCIDENT_PATH, encoding="utf-8") as fh:
        incident = json.load(fh)
    return [triage_rules(r["text"], report_id=r["id"]) for r in incident["reports"]]


def test_dec_pattern_is_city_center_station_fault():
    diagnosis = diagnose_rules(_dec_reports())
    assert diagnosis["hypothesis"] == "station_fault"
    assert diagnosis["station_id"] == "LS-CITY-CENTER"
    assert diagnosis["confidence"] >= 0.7
    assert diagnosis["method"] == "rules"
    assert len(diagnosis["trace"]) >= 8
    assert "City Center lift station" in diagnosis["summary_en"]
    assert "%" in diagnosis["summary_en"]


def test_scattered_reports_are_not_station_fault():
    triaged = [
        triage_rules("المية لحد الكاوتش قدام الأمريكية", report_id="a"),  # city center
        triage_rules("منطقة المستثمرين غرقانة لحد الكعب", report_id="b"),  # north
        triage_rules("التجمع الأول غرقان لحد الكعب", report_id="c"),  # east
    ]
    assert {t["catchment_id"] for t in triaged} == {"C-CITY-1", "C-NORTH-1", "C-EAST-1"}
    diagnosis = diagnose_rules(triaged)
    assert diagnosis["hypothesis"] != "station_fault"
    assert "Local blockage" in diagnosis["summary_en"]


def test_single_located_report_is_insufficient_evidence():
    triaged = [triage_rules("المية لحد الكاوتش قدام الأمريكية", report_id="a")]
    diagnosis = diagnose_rules(triaged)
    assert diagnosis["hypothesis"] == "insufficient_evidence"
    assert diagnosis["station_id"] is None
    assert "Insufficient evidence" in diagnosis["summary_en"]
