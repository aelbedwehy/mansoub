#!/usr/bin/env python3
"""Generate deterministic zero-network demo fixtures for Mansoub (design section 3).

Runs the FastAPI app in-process via ``TestClient`` with:
- ``MANSOUB_DATA_DIR=data/new_cairo``
- ``COUNCIL_PACE_MS=0`` and no council API key (scripted council mode)
- ``LLM_CACHE_MODE=replay`` and ``LLM_MODEL=!!cliproxy:claude-sonnet-5-5``
  (uses the recorded 2 Dec agent run offline without any network call)

Writes ``<out>/manifest.json`` and ``<out>/fixtures/*`` deterministically,
staying well under the 15 MB budget.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from contextlib import contextmanager
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
DEFAULT_OUT_DIR = REPO_ROOT / "frontend" / "demo"
DEMO_LLM_MODEL = "!!cliproxy:claude-sonnet-5-5"
DEMO_FIXED_TIMESTAMP = "2026-12-02T00:00:00+00:00"
SAMPLE_REPORT_IDS = ("R-001", "R-002", "R-003")

# Synthetic deterministic inter-event delay schedule (ms) for council NDJSON
# replay when recorded with COUNCIL_PACE_MS=0.
COUNCIL_DELAY_MS: dict[str, int] = {
    "session": 0,
    "phase": 300,
    "typing": 600,
    "tool": 400,
    "message": 900,
    "vote": 450,
    "consensus": 700,
    "error": 300,
    "done": 200,
}


def _canonical_for_hash(value: Any) -> Any:
    """Normalize JSON values so Python and JS produce identical canonical JSON."""
    if isinstance(value, bool) or value is None or isinstance(value, str):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if value.is_integer():
            return int(value)
        return value
    if isinstance(value, (list, tuple)):
        return [_canonical_for_hash(item) for item in value]
    if isinstance(value, dict):
        return {str(k): _canonical_for_hash(v) for k, v in sorted(value.items())}
    return value


def canonical_json(value: Any) -> str:
    """Compact sorted-key JSON matching ``frontend/shared/demo.js``."""
    return json.dumps(
        _canonical_for_hash(value),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )


def body_hash16(payload: Any) -> str:
    """First 16 hex chars of SHA-256 over canonical JSON (matches demo.js)."""
    return hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()[:16]


def texts_hash16(texts: list[str]) -> str:
    """Hash of trimmed report texts for ID-agnostic diagnose matching."""
    normalized = [t.strip() for t in texts]
    raw = json.dumps(normalized, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def _round_coords(obj: Any, decimals: int = 5) -> Any:
    """Recursively round GeoJSON coordinate lists to ``decimals`` places (~1.1 m at 5)."""
    if isinstance(obj, float):
        return round(obj, decimals)
    if isinstance(obj, list):
        return [_round_coords(x, decimals) for x in obj]
    return obj


def _compact_feature_collection(fc: dict[str, Any], decimals: int = 5) -> dict[str, Any]:
    """Round geometry coordinates in a FeatureCollection to keep fixture size small."""
    features = []
    for feat in fc.get("features", []):
        geom = feat.get("geometry")
        if isinstance(geom, dict) and "coordinates" in geom:
            geom = {**geom, "coordinates": _round_coords(geom["coordinates"], decimals)}
        features.append({**feat, "geometry": geom})
    return {**fc, "features": features}


def _normalize_resilyx_run(payload: dict[str, Any]) -> dict[str, Any]:
    """Strip wall-clock timing/timestamp fields so RESILYX fixtures are deterministic."""
    out = json.loads(json.dumps(payload))
    manifest = out.get("manifest")
    if isinstance(manifest, dict):
        manifest["generated_at"] = DEMO_FIXED_TIMESTAMP
        manifest["code_commit"] = None
    strategies = out.get("strategies")
    if isinstance(strategies, list):
        for strategy in strategies:
            if isinstance(strategy, dict) and "planning_ms" in strategy:
                strategy["planning_ms"] = 0.0
    return out


def _normalize_council_events(preset_id: str, raw_ndjson: str) -> list[dict[str, Any]]:
    """Parse council NDJSON, replace random session_id, and attach deterministic delays."""
    events: list[dict[str, Any]] = []
    for line in raw_ndjson.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        events.append(json.loads(stripped))

    scenario_hash = ""
    for ev in events:
        if ev.get("type") == "session" and isinstance(ev.get("scenario_hash"), str):
            scenario_hash = ev["scenario_hash"]
            break

    det_session_id = "c-" + hashlib.sha256(f"demo-council:{preset_id}:{scenario_hash}".encode()).hexdigest()[:12]

    records: list[dict[str, Any]] = []
    for idx, ev in enumerate(events):
        if ev.get("type") == "session":
            ev = {**ev, "session_id": det_session_id}
        ev_type = str(ev.get("type", ""))
        delay_ms = 0 if idx == 0 else COUNCIL_DELAY_MS.get(ev_type, 300)
        records.append({"delay_ms": delay_ms, "event": ev})
    return records


def _write_json(path: Path, data: Any) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n"
    encoded = text.encode("utf-8")
    path.write_bytes(encoded)
    return len(encoded)


def _write_ndjson(path: Path, records: list[dict[str, Any]]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        json.dumps(rec, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        for rec in records
    ]
    encoded = ("\n".join(lines) + "\n").encode("utf-8")
    path.write_bytes(encoded)
    return len(encoded)


@contextmanager
def _demo_env():
    """Temporarily set deterministic offline env vars and restore afterwards."""
    overrides = {
        "MANSOUB_DATA_DIR": str(REPO_ROOT / "data" / "new_cairo"),
        "COUNCIL_PACE_MS": "0",
        "COUNCIL_API_KEY": "",
        "OPENCODE_GO_API_KEY": "",
        "LLM_CACHE_MODE": "replay",
        "LLM_MODEL": DEMO_LLM_MODEL,
        "LLM_API_KEY": "",
        "APP_COMMIT": "",
    }
    previous = {k: os.environ.get(k) for k in overrides}
    try:
        for k, v in overrides.items():
            os.environ[k] = v
        yield
    finally:
        for k, prev in previous.items():
            if prev is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = prev


def _clear_backend_caches() -> None:
    """Clear lru_caches so MANSOUB_DATA_DIR changes always take effect."""
    for mod_name in ("backend.mansoub.data", "mansoub.data", "backend.mansoub.scenario", "mansoub.scenario"):
        mod = sys.modules.get(mod_name)
        if mod is None:
            continue
        for attr in ("get_catchments", "get_stations", "get_landmarks", "_network_index"):
            fn = getattr(mod, attr, None)
            if fn is not None and hasattr(fn, "cache_clear"):
                fn.cache_clear()


def _load_sample_reports() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    incident_path = REPO_ROOT / "data" / "incidents" / "2026-12-02.json"
    incident = json.loads(incident_path.read_text(encoding="utf-8"))
    all_reports = incident.get("reports", [])
    by_id = {r.get("id"): r for r in all_reports}
    samples = [by_id[rid] for rid in SAMPLE_REPORT_IDS if rid in by_id]
    if len(samples) != len(SAMPLE_REPORT_IDS):
        raise RuntimeError(f"Expected sample reports {SAMPLE_REPORT_IDS} in {incident_path}")
    return samples, all_reports


def build_fixtures(out_dir: Path = DEFAULT_OUT_DIR) -> dict[str, Any]:
    """Build all demo fixtures into ``out_dir`` and return summary metadata."""
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    if str(BACKEND_DIR) not in sys.path:
        sys.path.insert(0, str(BACKEND_DIR))

    from fastapi.testclient import TestClient

    import backend.main as backend_main
    import backend.resilyx.api as resilyx_api

    out_dir = Path(out_dir).resolve()
    fixtures_dir = out_dir / "fixtures"
    if out_dir.exists():
        shutil.rmtree(out_dir)
    fixtures_dir.mkdir(parents=True, exist_ok=True)

    routes: dict[str, dict[str, Any]] = {}
    diagnose_by_texts: dict[str, dict[str, Any]] = {}
    lab_presets_meta: list[dict[str, Any]] = []
    resilyx_grid: list[dict[str, Any]] = []
    file_sizes: dict[str, int] = {}

    def record_json(rel_file: str, data: Any) -> str:
        rel_path = f"fixtures/{rel_file}"
        file_sizes[rel_path] = _write_json(out_dir / rel_path, data)
        return rel_path

    def record_ndjson(rel_file: str, records: list[dict[str, Any]]) -> str:
        rel_path = f"fixtures/{rel_file}"
        file_sizes[rel_path] = _write_ndjson(out_dir / rel_path, records)
        return rel_path

    def register_route(
        method: str,
        path: str,
        rel_path: str,
        *,
        body: Any = None,
        content_type: str = "application/json",
        stream: bool = False,
        preset_id: str | None = None,
    ) -> None:
        key = f"{method.upper()} {path}"
        if body is not None:
            key = f"{key}#{body_hash16(body)}"
        entry: dict[str, Any] = {
            "content_type": content_type,
            "file": rel_path,
        }
        if stream:
            entry["stream"] = True
        if preset_id is not None:
            entry["preset_id"] = preset_id
        routes[key] = entry

    prev_main_limiter = backend_main.limiter.enabled
    prev_resilyx_limiter = resilyx_api.limiter.enabled

    with _demo_env():
        _clear_backend_caches()
        backend_main.limiter.enabled = False
        resilyx_api.limiter.enabled = False
        try:
            with TestClient(backend_main.app) as client:
                # 1. Ops Room: network, network/detail, eval/latest
                resp = client.get("/api/v1/network")
                resp.raise_for_status()
                network_rel = record_json("network.json", resp.json())
                register_route("GET", "/api/v1/network", network_rel)

                resp = client.get("/api/v1/network/detail")
                resp.raise_for_status()
                detail_raw = resp.json()
                detail_compact = {
                    "pipes": _compact_feature_collection(detail_raw.get("pipes", {}), decimals=5),
                    "manholes": _compact_feature_collection(detail_raw.get("manholes", {}), decimals=5),
                }
                detail_rel = record_json("network_detail.json", detail_compact)
                register_route("GET", "/api/v1/network/detail", detail_rel)

                resp = client.get("/api/v1/eval/latest")
                resp.raise_for_status()
                eval_rel = record_json("eval_latest.json", resp.json())
                register_route("GET", "/api/v1/eval/latest", eval_rel)

                # 2. Ops Room: 2 Dec replay (uses recorded agent cache)
                replay_body = {"incident": "2026-12-02"}
                resp = client.post("/api/v1/incidents/replay", json=replay_body)
                resp.raise_for_status()
                replay_data = resp.json()
                replay_rel = record_json("incidents_replay_2026-12-02.json", replay_data)
                register_route("POST", "/api/v1/incidents/replay", replay_rel, body=replay_body)

                # 3. Ops Room: triage + diagnose for 3 sample Arabic reports
                samples, all_incident_reports = _load_sample_reports()
                for idx, sample in enumerate(samples, start=1):
                    triage_body = {"text": sample["text"]}
                    resp = client.post("/api/v1/triage", json=triage_body)
                    resp.raise_for_status()
                    triage_rel = record_json(f"triage_sample_{idx}.json", resp.json())
                    register_route("POST", "/api/v1/triage", triage_rel, body=triage_body)

                    # Single-report diagnose (when live box is submitted before replay)
                    single_body = {"reports": [{"id": sample["id"], "text": sample["text"]}]}
                    resp = client.post("/api/v1/incidents/diagnose", json=single_body)
                    resp.raise_for_status()
                    diag_single_rel = record_json(f"diagnose_sample_{idx}.json", resp.json())
                    register_route("POST", "/api/v1/incidents/diagnose", diag_single_rel, body=single_body)
                    diagnose_by_texts[texts_hash16([sample["text"]])] = {
                        "content_type": "application/json",
                        "file": diag_single_rel,
                    }

                    # Post-replay diagnose (replay 8 reports + sample live report)
                    after_replay_reports = [
                        {"id": r["id"], "text": r["text"]} for r in all_incident_reports
                    ] + [{"id": "LIVE-1", "text": sample["text"]}]
                    after_replay_body = {"reports": after_replay_reports}
                    resp = client.post("/api/v1/incidents/diagnose", json=after_replay_body)
                    resp.raise_for_status()
                    diag_after_rel = record_json(f"diagnose_after_replay_sample_{idx}.json", resp.json())
                    register_route("POST", "/api/v1/incidents/diagnose", diag_after_rel, body=after_replay_body)
                    diagnose_by_texts[texts_hash16([r["text"] for r in after_replay_reports])] = {
                        "content_type": "application/json",
                        "file": diag_after_rel,
                    }

                # Combined 3-sample batch diagnose
                batch3_body = {
                    "reports": [{"id": s["id"], "text": s["text"]} for s in samples],
                }
                resp = client.post("/api/v1/incidents/diagnose", json=batch3_body)
                resp.raise_for_status()
                batch3_rel = record_json("diagnose_samples_batch.json", resp.json())
                register_route("POST", "/api/v1/incidents/diagnose", batch3_rel, body=batch3_body)
                diagnose_by_texts[texts_hash16([s["text"] for s in samples])] = {
                    "content_type": "application/json",
                    "file": batch3_rel,
                }

                # 4. Scenario Lab: presets, simulate + council for every preset
                resp = client.get("/api/v1/lab/presets")
                resp.raise_for_status()
                presets_payload = resp.json()
                presets_rel = record_json("lab_presets.json", presets_payload)
                register_route("GET", "/api/v1/lab/presets", presets_rel)

                for preset in presets_payload.get("presets", []):
                    pid = preset["id"]
                    scenario_body = {"name": preset["name"], "hazards": preset["hazards"]}

                    sim_resp = client.post("/api/v1/lab/simulate", json=scenario_body)
                    sim_resp.raise_for_status()
                    sim_rel = record_json(f"lab_simulate_{pid}.json", sim_resp.json())
                    register_route(
                        "POST",
                        "/api/v1/lab/simulate",
                        sim_rel,
                        body=scenario_body,
                        preset_id=pid,
                    )

                    council_resp = client.post("/api/v1/lab/council", json=scenario_body)
                    council_resp.raise_for_status()
                    council_records = _normalize_council_events(pid, council_resp.text)
                    council_rel = record_ndjson(f"lab_council_{pid}.ndjson", council_records)
                    register_route(
                        "POST",
                        "/api/v1/lab/council",
                        council_rel,
                        body=scenario_body,
                        content_type="application/x-ndjson",
                        stream=True,
                        preset_id=pid,
                    )

                    lab_presets_meta.append(
                        {
                            "id": pid,
                            "name": preset["name"],
                            "hazards": preset["hazards"],
                            "simulate_file": sim_rel,
                            "council_file": council_rel,
                        }
                    )

                # 4b. Scenario Lab: model metadata (ui-polish P4 adds this
                # endpoint; skip gracefully when it does not exist yet).
                resp = client.get("/api/v1/lab/model")
                if resp.status_code != 404:
                    resp.raise_for_status()
                    model_rel = record_json("lab_model.json", resp.json())
                    register_route("GET", "/api/v1/lab/model", model_rel)

                # 5. RESILYX: scenarios + default run
                resp = client.get("/api/v1/resilyx/scenarios")
                resp.raise_for_status()
                scenarios_payload = resp.json()
                scenarios_rel = record_json("resilyx_scenarios.json", scenarios_payload)
                register_route("GET", "/api/v1/resilyx/scenarios", scenarios_rel)

                first_scenario = scenarios_payload["scenarios"][0]
                default_run_body = {
                    "scenario_id": first_scenario["scenario_id"],
                    **first_scenario["defaults"],
                }
                resp = client.post("/api/v1/resilyx/runs", json=default_run_body)
                resp.raise_for_status()
                run_data = _normalize_resilyx_run(resp.json())
                run_rel = record_json("resilyx_run_default.json", run_data)
                register_route("POST", "/api/v1/resilyx/runs", run_rel, body=default_run_body)

                # Grid for the form's discrete controls so the public static copy can answer
                # other severity / backup / crew choices (demo.js snaps budget, horizon and
                # seed to the defaults and picks the nearest recorded run).
                limits = first_scenario["limits"]
                for severity in limits["severity"]:
                    for backup in limits["backup_profile"]:
                        for crews in range(limits["crews"][0], limits["crews"][1] + 1):
                            body = {**default_run_body, "severity": severity, "backup_profile": backup, "crews": crews}
                            if body == default_run_body:
                                resilyx_grid.append({"input": body, "file": run_rel})
                                continue
                            resp = client.post("/api/v1/resilyx/runs", json=body)
                            resp.raise_for_status()
                            grid_rel = record_json(
                                f"resilyx_run_{severity}_{backup}_c{crews}.json", _normalize_resilyx_run(resp.json())
                            )
                            resilyx_grid.append({"input": body, "file": grid_rel})
        finally:
            backend_main.limiter.enabled = prev_main_limiter
            resilyx_api.limiter.enabled = prev_resilyx_limiter
            _clear_backend_caches()

    manifest = {
        "version": 1,
        "routes": dict(sorted(routes.items())),
        "diagnose_by_texts": dict(sorted(diagnose_by_texts.items())),
        "lab_presets": lab_presets_meta,
        "resilyx_runs": resilyx_grid,
    }
    manifest_size = _write_json(out_dir / "manifest.json", manifest)
    file_sizes["manifest.json"] = manifest_size
    total_bytes = sum(file_sizes.values())
    return {
        "out_dir": str(out_dir),
        "file_count": len(file_sizes),
        "total_bytes": total_bytes,
        "files": dict(sorted(file_sizes.items())),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate deterministic Mansoub demo fixtures.")
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_OUT_DIR,
        help="Output directory (default: frontend/demo)",
    )
    args = parser.parse_args(argv)
    summary = build_fixtures(args.out)
    total_mb = summary["total_bytes"] / (1024 * 1024)
    print(f"Generated {summary['file_count']} files in {summary['out_dir']} ({total_mb:.2f} MB)")
    for rel, size in summary["files"].items():
        print(f"  {rel:50s} {size:>10d} B")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
