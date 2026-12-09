"""Downstream-chain diagnosis tests (design revision 2026-12-09).

Each located report drains through its catchment station AND every lift
station downstream of it. Fixture variants are built in a tmp dir.
"""

import json
import os
import shutil

import pytest
from mansoub.diagnosis import diagnose_rules
from mansoub.triage import triage_rules

FIXTURE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "new_cairo")


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("MANSOUB_DATA_DIR", FIXTURE_DIR)
    monkeypatch.delenv("LLM_API_KEY", raising=False)


def _station(station_id, lon, lat, downstream_id):
    return {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [lon, lat]},
        "properties": {
            "id": station_id,
            "name_ar": station_id,
            "name_en": station_id,
            "kind": "lift_station",
            "pumps": 2,
            "downstream_id": downstream_id,
            "provenance": "assumed",
            "source": "test",
        },
    }


def _variant(tmp_path, extra_stations, catchment_stations):
    for name in ("stations.geojson", "catchments.geojson", "landmarks.json", "manifest.json"):
        shutil.copy(os.path.join(FIXTURE_DIR, name), tmp_path / name)
    stations_path = tmp_path / "stations.geojson"
    with open(stations_path, encoding="utf-8") as fh:
        stations = json.load(fh)
    stations["features"].extend(extra_stations)
    with open(stations_path, "w", encoding="utf-8") as fh:
        json.dump(stations, fh)
    catchments_path = tmp_path / "catchments.geojson"
    with open(catchments_path, encoding="utf-8") as fh:
        catchments = json.load(fh)
    for feature in catchments["features"]:
        props = feature.get("properties") or {}
        if props.get("id") in catchment_stations:
            props["station_id"] = catchment_stations[props["id"]]
    with open(catchments_path, "w", encoding="utf-8") as fh:
        json.dump(catchments, fh)
    return str(tmp_path)


def test_chain_variant_gives_city_center_fault(monkeypatch, tmp_path):
    data_dir = _variant(
        tmp_path,
        [_station("LS-A", 31.435, 30.01, "LS-CITY-CENTER")],
        {"C-CITY-2": "LS-A"},
    )
    monkeypatch.setenv("MANSOUB_DATA_DIR", data_dir)
    triaged = [
        triage_rules("المية لحد الكاوتش قدام الأمريكية", report_id="a"),
        triage_rules("جنوب الأكاديمية غرقان لحد الركبة", report_id="b"),
        triage_rules("عند النائب العام المية لحد الكعب", report_id="c"),
    ]
    diagnosis = diagnose_rules(triaged)
    assert diagnosis["hypothesis"] == "station_fault"
    assert diagnosis["station_id"] == "LS-CITY-CENTER"


def test_scattered_direct_to_plant_gives_no_fault():
    triaged = [
        triage_rules("المية لحد الكاوتش قدام الأمريكية", report_id="a"),
        triage_rules("منطقة المستثمرين غرقانة لحد الكعب", report_id="b"),
        triage_rules("التجمع الأول غرقان لحد الكعب", report_id="c"),
    ]
    diagnosis = diagnose_rules(triaged)
    assert diagnosis["hypothesis"] == "local_blockage"
    assert diagnosis["station_id"] is None


def test_all_reports_in_upstream_station_gives_upstream(monkeypatch, tmp_path):
    data_dir = _variant(
        tmp_path,
        [
            _station("LS-A", 31.435, 30.01, "LS-B"),
            _station("LS-B", 31.45, 30.005, "TP-MAIN"),
        ],
        {"C-CITY-2": "LS-A"},
    )
    monkeypatch.setenv("MANSOUB_DATA_DIR", data_dir)
    triaged = [
        triage_rules("جنوب الأكاديمية غرقان لحد الركبة", report_id="a"),
        triage_rules("عند النائب العام المية لحد الكعب", report_id="b"),
        triage_rules("تقاطع النائب العام مقفول", report_id="c"),
    ]
    assert {t["catchment_id"] for t in triaged} == {"C-CITY-2"}
    diagnosis = diagnose_rules(triaged)
    assert diagnosis["hypothesis"] == "station_fault"
    assert diagnosis["station_id"] == "LS-A"
