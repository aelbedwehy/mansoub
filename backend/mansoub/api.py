"""Mansoub incident-diagnosis router: triage, diagnose, replay, network (design section 6).

Rate limits reuse the shared ``main.limiter`` (same ``get_real_client_ip`` key
function); this module defines no Limiter of its own. ``main.py`` imports this
router after its ``limiter`` definition, so the import below always resolves.
"""

import asyncio
import json
import os
import re
from concurrent.futures import ThreadPoolExecutor

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field, field_validator

try:
    from ..main import limiter
except ImportError:  # top-level ``main`` module (uvicorn main:app from backend/)
    from main import limiter

try:
    from .data import data_dir, load_incident
    from .diagnosis import diagnose_agent
    from .dispatch import explain, explain_en, plan
    from .triage import triage
except ImportError:  # running with backend/mansoub/ itself on sys.path
    from diagnosis import diagnose_agent
    from dispatch import explain, explain_en, plan
    from triage import triage

    from data import data_dir, load_incident

mansoub_router = APIRouter()

_INCIDENT_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


_PACKAGE_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(_PACKAGE_DIR))
_EVAL_RESULTS_ENV = "MANSOUB_EVAL_RESULTS_DIR"


def _eval_latest_path() -> str:
    """Latest evaluation result; ``MANSOUB_EVAL_RESULTS_DIR`` overrides the repo default (tests)."""
    raw = os.getenv(_EVAL_RESULTS_ENV, "").strip()
    results_dir = raw or os.path.join(_REPO_ROOT, "data", "eval", "results")
    return os.path.join(results_dir, "latest.json")


class TriageRequest(BaseModel):
    text: str = Field(min_length=1, max_length=1000)


class ReportIn(BaseModel):
    id: str | None = None
    text: str = Field(min_length=1, max_length=1000)


class DiagnoseRequest(BaseModel):
    reports: list[ReportIn] = Field(min_length=1, max_length=50)


class ReplayRequest(BaseModel):
    incident: str

    @field_validator("incident")
    @classmethod
    def _must_be_date(cls, value: str) -> str:
        if not _INCIDENT_RE.match(value or ""):
            raise ValueError("incident must match YYYY-MM-DD")
        return value


def _with_explanation(diagnosis: dict, triaged: list) -> dict:
    plan_out = plan(diagnosis, triaged)
    plan_out["explanation_ar"] = explain(plan_out)
    plan_out["explanation_en"] = explain_en(plan_out)
    return plan_out


def _triage_batch(resolved: list) -> list:
    """Triage reports concurrently; ``map`` preserves input order, so results match sequential runs."""
    with ThreadPoolExecutor(max_workers=8) as pool:
        return list(pool.map(lambda pair: triage(pair[1], report_id=pair[0]), resolved))


def _diagnose_sync(items: list) -> dict:
    """Sync diagnose pipeline; endpoints run it in a worker thread (never the event loop)."""
    resolved = [(rid or f"report-{i}", text) for i, (rid, text) in enumerate(items)]
    triaged = _triage_batch(resolved)
    diagnosis = diagnose_agent(triaged)
    return {"triaged": triaged, "diagnosis": diagnosis, "plan": _with_explanation(diagnosis, triaged)}


def _replay_sync(incident_id: str) -> dict:
    """Sync replay pipeline; endpoints run it in a worker thread (never the event loop)."""
    try:
        incident = load_incident(incident_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"unknown incident: {incident_id}") from None
    reports = incident.get("reports", [])
    resolved = [(report.get("id") or f"report-{i}", report.get("text", "")) for i, report in enumerate(reports)]
    triaged = _triage_batch(resolved)
    reports_out = [{**report, "triage": result} for report, result in zip(reports, triaged)]
    diagnosis = diagnose_agent(triaged)
    return {
        "incident": incident_id,
        "reports": reports_out,
        "diagnosis": diagnosis,
        "plan": _with_explanation(diagnosis, triaged),
    }


@mansoub_router.post("/api/v1/triage")
@limiter.limit("30/minute")
async def triage_report(request: Request, payload: TriageRequest) -> dict:
    """Triage one free-text report into a located, severity-classed observation."""
    return await asyncio.to_thread(triage, payload.text)


@mansoub_router.post("/api/v1/incidents/diagnose")
@limiter.limit("10/minute")
async def diagnose_incident(request: Request, payload: DiagnoseRequest) -> dict:
    """Triage a batch of reports, diagnose a shared root cause, and dispatch."""
    return await asyncio.to_thread(_diagnose_sync, [(item.id, item.text) for item in payload.reports])


@mansoub_router.post("/api/v1/incidents/replay")
@limiter.limit("10/minute")
async def replay_incident(request: Request, payload: ReplayRequest) -> dict:
    """Replay a recorded incident file end to end (reports carry ``t_offset_min``)."""
    return await asyncio.to_thread(_replay_sync, payload.incident)


def _read_json(path: str):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


_EMPTY_COLLECTION = {"type": "FeatureCollection", "features": []}


@mansoub_router.get("/api/v1/eval/latest")
@limiter.limit("60/minute")
async def get_eval_latest(request: Request) -> dict:
    """Latest triage-evaluation result, or 404 when no run exists yet."""
    path = _eval_latest_path()
    if not os.path.isfile(path):
        raise HTTPException(status_code=404, detail="no evaluation yet")
    return _read_json(path)


@mansoub_router.get("/api/v1/network")
@limiter.limit("60/minute")
async def get_network(request: Request) -> dict:
    """Stations, catchments and landmarks as GeoJSON, with provenance on each feature."""
    base = data_dir()
    stations = _read_json(os.path.join(base, "stations.geojson"))
    catchments = _read_json(os.path.join(base, "catchments.geojson"))
    landmarks = _read_json(os.path.join(base, "landmarks.json"))
    pipes_path = os.path.join(base, "pipes.geojson")
    pipes = _read_json(pipes_path) if os.path.isfile(pipes_path) else _EMPTY_COLLECTION
    landmark_features = [
        {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [lm.get("lon"), lm.get("lat")]},
            "properties": {
                "id": lm.get("id"),
                "name_ar": lm.get("name_ar"),
                "name_en": lm.get("name_en"),
                "aliases": lm.get("aliases", []),
                "critical": bool(lm.get("critical")),
                "provenance": lm.get("provenance"),
                "source": lm.get("source"),
            },
        }
        for lm in landmarks
    ]
    return {
        "stations": stations,
        "catchments": catchments,
        "landmarks": {"type": "FeatureCollection", "features": landmark_features},
        "pipes": pipes,
    }


@mansoub_router.get("/api/v1/network/detail")
@limiter.limit("60/minute")
async def get_network_detail(request: Request) -> dict:
    """Every gravity pipe + manholes for close-zoom display (empty until the generator runs)."""
    base = data_dir()
    detail_path = os.path.join(base, "pipes_detail.geojson")
    manholes_path = os.path.join(base, "manholes.geojson")
    detail = _read_json(detail_path) if os.path.isfile(detail_path) else _EMPTY_COLLECTION
    manholes = _read_json(manholes_path) if os.path.isfile(manholes_path) else _EMPTY_COLLECTION
    return {"pipes": detail, "manholes": manholes}
