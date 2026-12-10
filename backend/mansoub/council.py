"""Five-agent flood council over the deterministic scenario engine (design section 2).

Streams structured NDJSON-ready events from ``run_council(scenario)``:
``session`` first, ``done`` last, and exactly one ``consensus`` (or ``error``)
before ``done``. The engine always owns the prediction numbers; agents run
read-only tools over the session's engine state, challenge with sensitivity
runs (at most 4), vote, and verify every number in their prose against the
number guard.
"""

from __future__ import annotations

import json
import os
import re
import threading
import time
import uuid
from collections.abc import Iterator
from typing import Any

try:
    from .llm import LLMUnavailable, _cache_key, _cache_paths, chat_with
    from .scenario import (
        DEPTH_CLASSES,
        DEPTH_RANK,
        PARAM_BOUNDS,
        ScenarioInput,
        min_fix,
        scenario_json,
        sensitivity,
        simulate,
    )
except ImportError:  # running with backend/mansoub/ itself on sys.path
    from llm import LLMUnavailable, _cache_key, _cache_paths, chat_with
    from scenario import (
        DEPTH_CLASSES,
        DEPTH_RANK,
        PARAM_BOUNDS,
        ScenarioInput,
        min_fix,
        scenario_json,
        sensitivity,
        simulate,
    )

DEFAULT_COUNCIL_BASE_URL = "https://opencode.ai/inference/go/openai/v1"
DEFAULT_COUNCIL_TIMEOUT_S = 25.0
DEFAULT_COUNCIL_PACE_MS = 700

MAX_AGENT_MESSAGES = 24
MAX_REVISE_ROUNDS = 2
MAX_SENSITIVITY_RUNS = 4

AGENT_SPECS: tuple[dict[str, Any], ...] = (
    {
        "id": "hydro",
        "name": "Hydrologist",
        "role": "rain and runoff per catchment",
        "tools": ("run_simulation", "catchment_detail"),
        "default_model": "qwen3.8-flash",
        "color": "--agent-hydro",
    },
    {
        "id": "network",
        "name": "Network Engineer",
        "role": "station loads, cascade, root cause",
        "tools": ("station_detail", "upstream_of"),
        "default_model": "deepseek-v4.1-flash",
        "color": "--agent-network",
    },
    {
        "id": "field",
        "name": "Field Ops Lead",
        "role": "critical sites, trucks, timing",
        "tools": ("critical_sites", "dispatch_plan"),
        "default_model": "minimax-m3.1-flash",
        "color": "--agent-field",
    },
    {
        "id": "auditor",
        "name": "Risk Auditor",
        "role": "challenges with sensitivity runs",
        "tools": ("sensitivity",),
        "default_model": "glm-5.3-flash",
        "color": "--agent-auditor",
    },
    {
        "id": "commander",
        "name": "Incident Commander",
        "role": "moderates, drafts and finalises the prediction",
        "tools": (
            "run_simulation",
            "catchment_detail",
            "station_detail",
            "upstream_of",
            "critical_sites",
            "dispatch_plan",
            "min_fix",
        ),
        "default_model": "kimi-k3",
        "color": "--agent-commander",
    },
)

VOTER_IDS = ("hydro", "network", "field", "auditor")
PROPOSER_IDS = ("hydro", "network", "field")

_ARABIC_INDIC_DIGITS = {chr(0x0660 + i): str(i) for i in range(10)}
_NUMBER_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9_-])\d+(?:,\d{3})*(?:\.\d+)?(%?)")


# ─── Configuration helpers ───────────────────────────────────────────────


def _council_api_key() -> str:
    return (os.getenv("COUNCIL_API_KEY") or os.getenv("OPENCODE_GO_API_KEY") or "").strip()


def _council_base_url() -> str:
    return (os.getenv("COUNCIL_BASE_URL", DEFAULT_COUNCIL_BASE_URL) or "").strip() or DEFAULT_COUNCIL_BASE_URL


def _council_timeout_s() -> float:
    try:
        val = float(os.getenv("COUNCIL_TIMEOUT_S", str(DEFAULT_COUNCIL_TIMEOUT_S)))
        return val if val > 0 else DEFAULT_COUNCIL_TIMEOUT_S
    except ValueError:
        return DEFAULT_COUNCIL_TIMEOUT_S


def _council_pace_ms() -> int:
    try:
        return max(0, int(os.getenv("COUNCIL_PACE_MS", str(DEFAULT_COUNCIL_PACE_MS))))
    except ValueError:
        return DEFAULT_COUNCIL_PACE_MS


def _resolve_agents() -> list[dict[str, str]]:
    overrides: dict[str, str] = {}
    raw = (os.getenv("COUNCIL_MODELS") or "").strip()
    if raw:
        for pair in raw.split(","):
            if "=" in pair:
                key, val = pair.split("=", 1)
                key, val = key.strip(), val.strip()
                if key and val:
                    overrides[key] = val
    return [
        {
            "id": spec["id"],
            "name": spec["name"],
            "role": spec["role"],
            "model": overrides.get(spec["id"], spec["default_model"]),
            "color": spec["color"],
        }
        for spec in AGENT_SPECS
    ]


# ─── Number guard & reference extraction (design section 2.3) ────────────


def _collect_numbers(obj: Any, out: set[float]) -> None:
    if isinstance(obj, bool) or obj is None or isinstance(obj, str):
        return
    if isinstance(obj, (int, float)):
        out.add(float(obj))
        return
    if isinstance(obj, list | tuple):
        for item in obj:
            _collect_numbers(item, out)
        return
    if isinstance(obj, dict):
        for val in obj.values():
            _collect_numbers(val, out)


def _mask_tokens(text: str, tokens: list[str]) -> str:
    """Replace known entity identifiers and landmark names so embedded digits aren't flagged."""
    masked = text
    for tok in tokens:
        if tok and tok in masked:
            masked = masked.replace(tok, " ")
    return masked


def verify_numbers(
    text: str,
    allowed_sources: list[Any],
    mask_strings: list[str],
) -> bool:
    """True when every numeric token in ``text`` matches a session tool result or scenario input."""
    allowed: set[float] = set()
    for src in allowed_sources:
        _collect_numbers(src, allowed)

    normalised = "".join(_ARABIC_INDIC_DIGITS.get(ch, ch) for ch in text)
    cleaned = _mask_tokens(normalised, mask_strings)

    for match in _NUMBER_TOKEN_RE.finditer(cleaned):
        raw_num = match.group(0)
        is_pct = match.group(1) == "%"
        num_str = raw_num[:-1] if is_pct else raw_num
        num_str = num_str.replace(",", "")
        decimals = len(num_str.split(".")[1]) if "." in num_str else 0
        try:
            value = float(num_str)
        except ValueError:
            continue

        matched = False
        for ref in allowed:
            if abs(round(ref, decimals) - value) <= 1e-9:
                matched = True
                break
            if is_pct and 0.0 <= ref <= 1.0 and abs(round(ref * 100.0, decimals) - value) <= 1e-9:
                matched = True
                break
        if not matched:
            return False
    return True


def _extract_refs(text: str, catchment_ids: list[str], station_ids: list[str]) -> dict[str, list[str]]:
    """Extract referenced catchment and station ids mentioned in ``text`` (longest-first safe)."""
    found_c: list[tuple[int, str]] = []
    remaining = text
    for cid in sorted(catchment_ids, key=len, reverse=True):
        pos = remaining.find(cid)
        if pos != -1:
            found_c.append((text.find(cid), cid))
            remaining = remaining.replace(cid, " " * len(cid))
    found_c.sort(key=lambda item: item[0])

    found_s: list[tuple[int, str]] = []
    remaining_s = text
    for sid in sorted(station_ids, key=len, reverse=True):
        pos = remaining_s.find(sid)
        if pos != -1:
            found_s.append((text.find(sid), sid))
            remaining_s = remaining_s.replace(sid, " " * len(sid))
    found_s.sort(key=lambda item: item[0])

    return {
        "catchments": [cid for _, cid in found_c],
        "stations": [sid for _, sid in found_s],
    }


# ─── Session tools (read-only wrappers over the engine) ──────────────────


class _CouncilToolbox:
    """Holds the session's baseline engine run, sensitivity budget, and tool log."""

    def __init__(self, model: ScenarioInput, engine: dict[str, Any]) -> None:
        self.model = model
        self.scenario_dict = scenario_json(model)
        self.engine = engine
        self.sensitivity_runs = 0
        self.tool_results: list[Any] = [self.scenario_dict, {"hazard_count": len(model.hazards)}]
        self.station_ids = [s["id"] for s in engine["stations"]]
        self.catchment_ids = [c["id"] for c in engine["catchments"]]
        self.landmark_ids = [lm["id"] for lm in engine["landmarks"]]
        self.hazard_ids = [h.id for h in model.hazards]
        names = [lm["name_en"] for lm in engine["landmarks"]] + [s["name_en"] for s in engine["stations"]]
        if model.name:
            names.append(model.name)
        all_tokens = set(self.station_ids + self.catchment_ids + self.landmark_ids + self.hazard_ids + names)
        self.mask_tokens = sorted(all_tokens, key=len, reverse=True)

        self.stations_by_id = {s["id"]: s for s in engine["stations"]}
        self.catchments_by_id = {c["id"]: c for c in engine["catchments"]}
        self.flooded = sorted(
            [c for c in engine["catchments"] if c["depth_class"] != "dry"],
            key=lambda c: (-DEPTH_RANK[c["depth_class"]], -c["depth_cm"], -c["overflow_m3"], c["id"]),
        )
        self.worst = self.flooded[0] if self.flooded else None
        times = [c["time_to_flood_min"] for c in self.flooded if c["time_to_flood_min"] is not None]
        self.first_flood_min = min(times) if times else None
        self.robust_ids: list[str] = []
        self.fragile_ids: list[str] = []
        self.upstream_flooded_catchments: list[str] = []
        self.prevention: dict[str, Any] | None = None

    def _record(self, result: dict[str, Any]) -> dict[str, Any]:
        self.tool_results.append(result)
        return result

    def run_simulation(self) -> tuple[dict[str, Any], str]:
        tot = self.engine["totals"]
        worst_summary = (
            f"{self.worst['id']} {self.worst['depth_class']} ({self.worst['depth_cm']} cm)"
            if self.worst
            else "none (all dry)"
        )
        res = self._record(
            {
                "event_duration_min": self.engine["event_duration_min"],
                "flooded_catchments": tot["flooded_catchments"],
                "total_overflow_m3": tot["overflow_m3"],
                "root_cause_station": self.engine["root_cause_station"],
                "worst": (
                    {
                        "catchment_id": self.worst["id"],
                        "depth_class": self.worst["depth_class"],
                        "depth_cm": self.worst["depth_cm"],
                        "rain_mm_h": self.worst["rain_mm_h"],
                        "runoff_lps": self.worst["runoff_lps"],
                    }
                    if self.worst
                    else None
                ),
            }
        )
        summary = f"{tot['flooded_catchments']} catchments flooded, worst {worst_summary}"
        return res, summary

    def catchment_detail(self, catchment_id: str | None = None) -> tuple[dict[str, Any], str]:
        if catchment_id and catchment_id in self.catchments_by_id:
            target = self.catchments_by_id[catchment_id]
            res = self._record({"catchment": target})
            summary = f"{target['id']}: {target['rain_mm_h']} mm/h, {target['runoff_lps']} L/s, {target['depth_cm']} cm ({target['depth_class']})"
            return res, summary
        top = sorted(
            self.engine["catchments"],
            key=lambda c: (-c["depth_cm"], -c["runoff_lps"], c["id"]),
        )[:5]
        res = self._record({"top_catchments": top, "total_catchments": len(self.engine["catchments"])})
        lead = top[0]
        summary = f"top catchment {lead['id']} at {lead['depth_cm']} cm ({lead['depth_class']}), runoff {lead['runoff_lps']} L/s"
        return res, summary

    def station_detail(self, station_id: str | None = None) -> tuple[dict[str, Any], str]:
        if station_id and station_id in self.stations_by_id:
            st = self.stations_by_id[station_id]
            res = self._record({"station": st})
            summary = f"{st['id']} {st['status']}, inflow {st['inflow_lps']} L/s, overflow {st['overflow_m3']} m3"
            return res, summary
        bad = [s for s in self.engine["stations"] if s["status"] in ("overloaded", "failed")]
        stressed = [s for s in self.engine["stations"] if s["status"] == "stressed"]
        res = self._record(
            {
                "overloaded_or_failed": bad,
                "overloaded_count": len(bad),
                "stressed_count": len(stressed),
                "root_cause_station": self.engine["root_cause_station"],
                "stations": self.engine["stations"],
            }
        )
        summary = f"{len(bad)} overloaded/failed, {len(stressed)} stressed, root cause {self.engine['root_cause_station'] or 'none'}"
        return res, summary

    def upstream_of(self, station_id: str | None) -> tuple[dict[str, Any], str]:
        try:
            from .scenario import _network_index
        except ImportError:
            from scenario import _network_index

        idx = _network_index()
        if not station_id or station_id not in idx.stations_by_id:
            res = self._record({"station_id": station_id, "upstream_ids": [], "upstream_count": 0})
            return res, "no upstream station target"
        ups = sorted(idx.all_upstream_of.get(station_id, frozenset()))
        up_catchments = [c["id"] for c in self.flooded if c["station_id"] in set(ups)]
        self.upstream_flooded_catchments = up_catchments
        res = self._record(
            {
                "station_id": station_id,
                "upstream_ids": ups,
                "upstream_count": len(ups),
                "flooded_upstream_catchments": up_catchments,
                "flooded_upstream_count": len(up_catchments),
            }
        )
        summary = f"{station_id} has {len(ups)} upstream stations ({len(up_catchments)} flooded upstream catchments)"
        return res, summary

    def critical_sites(self) -> tuple[dict[str, Any], str]:
        at_risk = [
            {
                "id": lm["id"],
                "name_en": lm["name_en"],
                "catchment_id": lm["catchment_id"],
                "depth_class": lm["depth_class"],
            }
            for lm in self.engine["landmarks"]
            if lm["critical"] and lm["depth_class"] != "dry"
        ]
        res = self._record({"critical_sites": at_risk, "critical_sites_at_risk": len(at_risk)})
        summary = f"{len(at_risk)} critical sites at risk"
        return res, summary

    def dispatch_plan(self) -> tuple[dict[str, Any], str]:
        tot = self.engine["totals"]
        res = self._record(
            {
                "dispatch": self.engine["dispatch"],
                "trucks_needed": tot["trucks_needed"],
                "trucks_assigned": tot["trucks_assigned"],
                "first_flood_min": self.first_flood_min,
            }
        )
        timing = f"first flood at {self.first_flood_min} min" if self.first_flood_min is not None else "no flooding"
        summary = f"{tot['trucks_assigned']} of {tot['trucks_needed']} trucks assigned, {timing}"
        return res, summary

    def run_sensitivity(self, param: str, value: float) -> tuple[dict[str, Any], str]:
        if self.sensitivity_runs >= MAX_SENSITIVITY_RUNS:
            res = self._record({"error": "sensitivity cap reached", "cap": MAX_SENSITIVITY_RUNS})
            return res, f"sensitivity cap ({MAX_SENSITIVITY_RUNS}) reached"
        lo, hi = PARAM_BOUNDS[param]
        clamped = round(max(lo, min(hi, float(value))), 4)
        self.sensitivity_runs += 1
        out = sensitivity(self.model, param, clamped)
        flooded_ids = [c["id"] for c in out["catchments"] if c["depth_class"] != "dry"]
        res = self._record(
            {
                "param": param,
                "value": clamped,
                "flooded_catchments": len(flooded_ids),
                "flooded_ids": flooded_ids,
                "overflow_m3": out["totals"]["overflow_m3"],
            }
        )
        summary = f"ran sensitivity · {param} {clamped} -> {len(flooded_ids)} flooded, {out['totals']['overflow_m3']} m3"
        return res, summary

    def record_robustness(self, flooded_sets: list[set[str]]) -> dict[str, Any]:
        base_ids = [c["id"] for c in self.flooded]
        self.robust_ids = [cid for cid in base_ids if all(cid in s for s in flooded_sets)]
        self.fragile_ids = [cid for cid in base_ids if not all(cid in s for s in flooded_sets)]
        return self._record(
            {
                "robust_count": len(self.robust_ids),
                "fragile_count": len(self.fragile_ids),
                "baseline_flooded_count": len(base_ids),
                "robust_ids": self.robust_ids,
                "fragile_ids": self.fragile_ids,
            }
        )

    def run_min_fix(self) -> tuple[dict[str, Any], str]:
        res = min_fix(self.model)
        self.prevention = {
            "possible": bool(res["possible"]),
            "fixes": list(res["fixes"]),
            "blocking_stations": list(res["blocking_stations"]),
            "verified": bool(res["verified"]),
        }
        recorded = self._record({**self.prevention, "fix_count": len(res["fixes"]), "max_capacity_pct": 100})
        if res["possible"] and res["fixes"]:
            parts = ", ".join(f"{f['station_id']} {f['from_pct']}%->{f['to_pct']}%" for f in res["fixes"])
            summary = f"min_fix possible: {parts}"
        elif res["possible"]:
            summary = "min_fix: already dry, no capacity change needed"
        else:
            summary = f"min_fix impossible at 100% capacity; blocked by {', '.join(res['blocking_stations'])}"
        return recorded, summary


# ─── Validation for LLM JSON outputs (design section 2.3) ────────────────


def _validate_proposal(raw: Any, valid_catchments: set[str], valid_stations: set[str]) -> dict[str, Any] | None:
    if not isinstance(raw, dict):
        return None
    flooded = raw.get("flooded")
    if not isinstance(flooded, list) or not all(isinstance(c, str) and c in valid_catchments for c in flooded):
        return None
    worst = raw.get("worst")
    if worst is not None:
        if not isinstance(worst, dict):
            return None
        if worst.get("catchment_id") not in valid_catchments or worst.get("depth_class") not in DEPTH_CLASSES:
            return None
    root = raw.get("root_cause_station")
    if root is not None and (not isinstance(root, str) or root not in valid_stations):
        return None
    first_min = raw.get("first_flood_min")
    if first_min is not None:
        if isinstance(first_min, bool) or not isinstance(first_min, (int, float)) or first_min < 0:
            return None
        first_min = round(first_min)
    conf = raw.get("confidence")
    if isinstance(conf, bool) or not isinstance(conf, (int, float)) or not (0.0 <= float(conf) <= 1.0):
        return None
    return {
        "flooded": list(flooded),
        "worst": (
            {"catchment_id": worst["catchment_id"], "depth_class": worst["depth_class"]}
            if worst is not None
            else None
        ),
        "root_cause_station": root,
        "first_flood_min": first_min,
        "confidence": round(float(conf), 2),
    }


def _validate_vote(raw: Any) -> dict[str, str] | None:
    if not isinstance(raw, dict):
        return None
    decision = raw.get("decision")
    reason = raw.get("reason")
    if decision not in ("agree", "object"):
        return None
    if not isinstance(reason, str) or not reason.strip():
        return None
    return {"decision": decision, "reason": reason.strip()[:240]}


# ─── Scripted turn builders (deterministic, role-specific English) ───────


def _base_proposal(tb: _CouncilToolbox, confidence: float) -> dict[str, Any]:
    return {
        "flooded": [c["id"] for c in tb.flooded],
        "worst": (
            {"catchment_id": tb.worst["id"], "depth_class": tb.worst["depth_class"]}
            if tb.worst
            else None
        ),
        "root_cause_station": tb.engine["root_cause_station"],
        "first_flood_min": tb.first_flood_min,
        "confidence": round(confidence, 2),
    }


def _format_hazard_brief(model: ScenarioInput) -> str:
    bits: list[str] = []
    for h in model.hazards:
        if h.type == "rain":
            bits.append(f"{h.id} (rain {h.intensity_mm_h} mm/h for {h.duration_min} min)")
        elif h.type == "station_fault":
            bits.append(f"{h.id} ({h.station_id} at {h.capacity_pct}% capacity)")
        else:
            bits.append(f"{h.id} (power outage {h.backup_pct}% backup for {h.duration_min} min)")
    return "; ".join(bits)


def _format_prevention_sentence(prevention: dict[str, Any]) -> str:
    if prevention["possible"]:
        fixes = prevention["fixes"]
        if not fixes:
            return "Prevention check: every catchment is already dry, so no capacity intervention is required."
        parts = ", ".join(f"{f['station_id']} from {f['from_pct']}% to {f['to_pct']}%" for f in fixes)
        return f"Verified minimum prevention plan: restore {parts} to keep every catchment dry."
    blockers = ", ".join(prevention["blocking_stations"])
    return (
        f"Prevention check: even at 100% station capacity, rain alone still overloads {blockers}; "
        "pump restoration alone cannot keep all catchments dry."
    )


def _scripted_turn(
    agent_id: str,
    phase: str,
    tb: _CouncilToolbox,
    *,
    sens_low_c: float | None = None,
    sens_high_c: float | None = None,
    low_count: int = 0,
    high_count: int = 0,
    sens_low_ic: float | None = None,
    sens_high_ic: float | None = None,
    low_ic_count: int = 0,
    high_ic_count: int = 0,
    objections: list[str] | None = None,
) -> tuple[str, dict[str, Any] | None, dict[str, str] | None]:
    tot = tb.engine["totals"]
    root = tb.engine["root_cause_station"]
    flooded_n = tot["flooded_catchments"]

    if phase == "brief":
        h_summary = _format_hazard_brief(tb.model)
        label = f"'{tb.model.name}'" if tb.model.name else "this scenario"
        text = (
            f"Council convened for {label} with {len(tb.model.hazards)} active hazard(s): {h_summary}. "
            "Hydrologist, Network Engineer and Field Ops Lead — run your tools and submit proposals."
        )
        return text, None, None

    if phase == "propose":
        if agent_id == "hydro":
            if tb.worst:
                text = (
                    f"Runoff analysis over {tb.engine['event_duration_min']} min shows {flooded_n} flooded catchment(s) "
                    f"and {tot['overflow_m3']} m3 total overflow. Worst ponding hits {tb.worst['id']} at "
                    f"{tb.worst['depth_cm']} cm ({tb.worst['depth_class']}) from {tb.worst['rain_mm_h']} mm/h rain "
                    f"({tb.worst['runoff_lps']} L/s runoff)."
                )
            else:
                text = (
                    f"Runoff analysis over {tb.engine['event_duration_min']} min shows {flooded_n} flooded catchments "
                    f"and {tot['overflow_m3']} m3 total overflow — all catchments remain dry."
                )
            return text, _base_proposal(tb, 0.85), None

        if agent_id == "network":
            bad = [s for s in tb.engine["stations"] if s["status"] in ("overloaded", "failed")]
            if root and root in tb.stations_by_id:
                st = tb.stations_by_id[root]
                ups = tb.upstream_flooded_catchments
                ratio_txt = f"load ratio {st['load_ratio']}" if st["load_ratio"] is not None else "complete failure"
                extra = f" Backing up into upstream catchments including {ups[0]}." if ups else ""
                text = (
                    f"Network trace flags {len(bad)} overloaded/failed station(s). Primary bottleneck is {root} "
                    f"({st['status']}, {ratio_txt}, inflow {st['inflow_lps']} L/s vs {st['effective_capacity_lps']} L/s "
                    f"effective capacity, {st['overflow_m3']} m3 overflow).{extra}"
                )
            else:
                text = f"Network trace shows {len(bad)} overloaded or failed stations; all lift stations remain within capacity."
            return text, _base_proposal(tb, 0.86), None

        if agent_id == "field":
            crit_list = [lm for lm in tb.engine["landmarks"] if lm["critical"] and lm["depth_class"] != "dry"]
            crit_n = tot["critical_sites_at_risk"]
            if flooded_n > 0:
                crit_note = (
                    f"including {crit_list[0]['name_en']} in {crit_list[0]['catchment_id']}"
                    if crit_list
                    else "with no critical hospital sites flooded"
                )
                first_txt = (
                    f"First street flooding starts at {tb.first_flood_min} min"
                    if tb.first_flood_min is not None
                    else "Timing is not triggered"
                )
                top_dispatch = tb.engine["dispatch"][0] if tb.engine["dispatch"] else None
                disp_txt = (
                    f" Priority crew goes to {top_dispatch['catchment_id']} ({top_dispatch['trucks']} trucks)."
                    if top_dispatch
                    else ""
                )
                text = (
                    f"Field impact: {crit_n} critical site(s) at risk ({crit_note}). {first_txt}. "
                    f"Dispatch assigns {tot['trucks_assigned']} of {tot['trucks_needed']} needed suction trucks.{disp_txt}"
                )
            else:
                text = (
                    f"Field impact: {crit_n} critical sites at risk and {tot['trucks_assigned']} trucks dispatched. "
                    "No street flooding exceeds the dry threshold."
                )
            return text, _base_proposal(tb, 0.84), None

    if phase == "challenge":
        robust_n = len(tb.robust_ids)
        fragile_n = len(tb.fragile_ids)
        ic_clause = (
            f" and inlet_capture from {sens_low_ic} ({low_ic_count} flooded) to {sens_high_ic} ({high_ic_count} flooded)"
            if sens_low_ic is not None and sens_high_ic is not None
            else ""
        )
        if flooded_n > 0:
            fragile_ref = f" Fragile edge includes {tb.fragile_ids[0]}." if tb.fragile_ids else ""
            robust_ref = f" Robust core includes {tb.robust_ids[0]}." if tb.robust_ids else ""
            text = (
                f"Sensitivity audit varied runoff_c from {sens_low_c} ({low_count} flooded) to {sens_high_c} "
                f"({high_count} flooded){ic_clause}. Of {flooded_n} baseline flooded catchments, {robust_n} are robust "
                f"across all bounds and {fragile_n} are fragile.{robust_ref}{fragile_ref}"
            )
        else:
            text = (
                f"Sensitivity audit varied runoff_c from {sens_low_c} ({low_count} flooded) to {sens_high_c} "
                f"({high_count} flooded){ic_clause}. Baseline has {flooded_n} flooded catchments; zero robust flood zones."
            )
        return text, None, None

    if phase == "respond":
        obj_note = " Addressing prior objections:" if objections else ""
        if agent_id == "hydro":
            if tb.worst:
                text = (
                    f"Keeping runoff proposal.{obj_note} {tb.worst['id']} remains worst at {tb.worst['depth_cm']} cm "
                    f"({tb.worst['depth_class']}), with {len(tb.robust_ids)} robust and {len(tb.fragile_ids)} fragile catchments."
                )
            else:
                text = f"Keeping dry forecast.{obj_note} All catchments remain below the flood threshold."
            return text, None, None
        if agent_id == "network":
            if root:
                text = (
                    f"Keeping network root cause on {root}.{obj_note} "
                    f"It accounts for {tb.stations_by_id[root]['overflow_m3']} m3 overflow under the baseline cascade."
                )
            else:
                text = f"Keeping clean network assessment.{obj_note} No station exceeds capacity."
            return text, None, None
        if agent_id == "field":
            text = (
                f"Keeping field dispatch plan.{obj_note} {tot['trucks_assigned']} suction trucks allocated across "
                f"priority catchments with {tot['critical_sites_at_risk']} critical site(s) monitored."
            )
            return text, None, None

    if phase == "draft":
        prev_sentence = _format_prevention_sentence(tb.prevention or {"possible": True, "fixes": [], "blocking_stations": []})
        if flooded_n > 0 and tb.worst:
            root_txt = f"Root cause station is {root}" if root else "No single station fault dominates"
            text = (
                f"Draft consensus prediction: {flooded_n} flooded catchment(s) ({len(tb.robust_ids)} robust, "
                f"{len(tb.fragile_ids)} fragile), worst {tb.worst['id']} at {tb.worst['depth_cm']} cm ({tb.worst['depth_class']}). "
                f"{root_txt}. {tot['trucks_assigned']} trucks assigned, {tot['critical_sites_at_risk']} critical site(s) at risk. "
                f"{prev_sentence} Voting members, please vote agree or object."
            )
        else:
            text = (
                f"Draft consensus prediction: {flooded_n} flooded catchments and {tot['overflow_m3']} m3 overflow — all catchments dry. "
                f"{prev_sentence} Voting members, please vote agree or object."
            )
        return text, None, None

    if phase == "vote":
        reasons = {
            "hydro": f"Matches catchment runoff and {flooded_n} flooded catchment count.",
            "network": f"Consistent with {root or 'no-fault'} station load trace.",
            "field": f"Aligns with {tot['trucks_assigned']} assigned trucks and {tot['critical_sites_at_risk']} critical site(s).",
            "auditor": f"Respects sensitivity split ({len(tb.robust_ids)} robust, {len(tb.fragile_ids)} fragile).",
        }
        reason = reasons.get(agent_id, "Matches verified engine tool evidence.")
        return f"Agree — {reason}", None, {"decision": "agree", "reason": reason}

    # Final Commander consensus statement (includes verified prevention plan).
    prev_sentence = _format_prevention_sentence(tb.prevention or {"possible": True, "fixes": [], "blocking_stations": []})
    if flooded_n > 0 and tb.worst:
        root_txt = f"root cause {root}" if root else "no single station root cause"
        text = (
            f"Consensus locked: {flooded_n} flooded catchment(s), worst {tb.worst['id']} ({tb.worst['depth_class']}, "
            f"{tb.worst['depth_cm']} cm), {root_txt}, {tot['trucks_assigned']} trucks assigned. {prev_sentence}"
        )
    else:
        text = f"Consensus locked: {flooded_n} flooded catchments (all dry). {prev_sentence}"
    return text, None, None


# ─── LLM turn builder (design section 2.4) ───────────────────────────────


def _build_llm_messages(
    agent: dict[str, str],
    phase: str,
    round_num: int,
    tb: _CouncilToolbox,
    transcript: list[dict[str, Any]],
    tool_context: dict[str, Any],
) -> list[dict[str, str]]:
    system = (
        f"You are the {agent['name']} ({agent['role']}) on the New Cairo flood operations council. "
        "Respond ONLY with a valid JSON object matching "
        '{"text": string, "proposal": object|null, "vote": object|null}. '
        "Every number you write in text MUST appear verbatim in the provided tool results or scenario input. "
        "Keep text concise (1-3 English sentences) and cite exact catchment/station ids."
    )
    if phase == "propose":
        system += (
            ' Include "proposal": {"flooded": [catchment_ids], "worst": {"catchment_id": str, "depth_class": str}|null, '
            '"root_cause_station": str|null, "first_flood_min": int|null, "confidence": float 0..1} and "vote": null.'
        )
    elif phase == "vote":
        system += ' Include "vote": {"decision": "agree"|"object", "reason": one-line string} and "proposal": null.'
    else:
        system += ' Set "proposal": null and "vote": null.'

    user_payload = {
        "phase": phase,
        "round": round_num,
        "scenario": tb.scenario_dict,
        "tool_results": tool_context,
        "recent_messages": [
            {"agent": m["agent"], "phase": m["phase"], "text": m["text"]}
            for m in transcript[-6:]
        ],
    }
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": json.dumps(user_payload, sort_keys=True, ensure_ascii=False)},
    ]


def _has_recorded_council_cache(agent: dict[str, str], tb: _CouncilToolbox) -> bool:
    """True when LLM_CACHE_MODE=replay has a recorded first turn for this scenario."""
    msgs = _build_llm_messages(agent, "brief", 1, tb, [], {"scenario_hash": tb.engine["scenario_hash"]})
    key = _cache_key(agent["model"], msgs, None, True)
    return any(os.path.isfile(path) for path in _cache_paths(key))


def _call_llm_turn(
    *,
    agent: dict[str, str],
    phase: str,
    round_num: int,
    tb: _CouncilToolbox,
    transcript: list[dict[str, Any]],
    tool_context: dict[str, Any],
    base_url: str,
    api_key: str,
    timeout_s: float,
    session_id: str,
) -> tuple[str, dict[str, Any] | None, dict[str, str] | None] | None:
    msgs = _build_llm_messages(agent, phase, round_num, tb, transcript, tool_context)
    try:
        response = chat_with(
            base_url=base_url,
            api_key=api_key,
            model=agent["model"],
            messages=msgs,
            json_mode=True,
            timeout_s=timeout_s,
            headers={"x-opencode-session": f"mansoub-council-{session_id}"},
        )
        raw_content = response["choices"][0]["message"]["content"]
        parsed = json.loads(raw_content) if isinstance(raw_content, str) else raw_content
    except (LLMUnavailable, KeyError, IndexError, TypeError, ValueError):
        return None

    if not isinstance(parsed, dict):
        return None
    text = parsed.get("text")
    if not isinstance(text, str) or not text.strip():
        return None
    text = text.strip()[:1000]

    valid_c = set(tb.catchment_ids)
    valid_s = set(tb.station_ids)
    proposal: dict[str, Any] | None = None
    vote: dict[str, str] | None = None

    if phase == "propose":
        proposal = _validate_proposal(parsed.get("proposal"), valid_c, valid_s)
        if proposal is None:
            return None
    elif phase == "vote":
        vote = _validate_vote(parsed.get("vote"))
        if vote is None:
            return None

    return text, proposal, vote


def _pace_sleep(pace_ms: int, cancel_event: threading.Event | None) -> bool:
    """Sleep ``pace_ms`` cooperatively; returns True if cancelled."""
    if pace_ms <= 0:
        return bool(cancel_event and cancel_event.is_set())
    if cancel_event is not None:
        return cancel_event.wait(pace_ms / 1000.0)
    time.sleep(pace_ms / 1000.0)
    return False


# ─── Public streaming generator (design sections 2.2 & 2.5) ──────────────


def run_council(
    scenario: ScenarioInput | dict[str, Any],
    *,
    cancel_event: threading.Event | None = None,
) -> Iterator[dict[str, Any]]:
    """Run the bounded five-agent council protocol and yield NDJSON-ready events."""
    model = scenario if isinstance(scenario, ScenarioInput) else ScenarioInput.model_validate(scenario)
    engine = simulate(model)
    tb = _CouncilToolbox(model, engine)

    agents = _resolve_agents()
    agents_by_id = {a["id"]: a for a in agents}
    session_id = "c-" + uuid.uuid4().hex[:12]

    api_key = _council_api_key()
    base_url = _council_base_url()
    timeout_s = _council_timeout_s()
    pace_ms = _council_pace_ms()
    cache_mode = os.getenv("LLM_CACHE_MODE", "off").strip().lower()

    if api_key or (cache_mode == "replay" and _has_recorded_council_cache(agents_by_id["commander"], tb)):
        mode = "llm"
    else:
        mode = "scripted"

    yield {
        "type": "session",
        "session_id": session_id,
        "mode": mode,
        "agents": agents,
        "scenario_hash": engine["scenario_hash"],
    }

    transcript: list[dict[str, Any]] = []
    msg_seq = 0
    proposals: dict[str, dict[str, Any]] = {}

    def _cancelled() -> bool:
        return bool(cancel_event and cancel_event.is_set())

    def _emit_turn(
        agent_id: str,
        phase: str,
        round_num: int,
        tool_context: dict[str, Any],
        scripted_kwargs: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        nonlocal msg_seq
        if msg_seq >= MAX_AGENT_MESSAGES:
            return None
        s_text, s_prop, s_vote = _scripted_turn(agent_id, phase, tb, **(scripted_kwargs or {}))
        if mode == "llm":
            llm_out = _call_llm_turn(
                agent=agents_by_id[agent_id],
                phase=phase,
                round_num=round_num,
                tb=tb,
                transcript=transcript,
                tool_context=tool_context,
                base_url=base_url,
                api_key=api_key,
                timeout_s=timeout_s,
                session_id=session_id,
            )
            if llm_out is not None:
                text, prop, vote = llm_out
                source = "llm"
            else:
                text, prop, vote = s_text, s_prop, s_vote
                source = "fallback"
        else:
            text, prop, vote = s_text, s_prop, s_vote
            source = "scripted"

        msg_seq += 1
        verified = verify_numbers(text, tb.tool_results, tb.mask_tokens)
        refs = _extract_refs(text, tb.catchment_ids, tb.station_ids)
        event = {
            "type": "message",
            "id": f"m-{msg_seq}",
            "agent": agent_id,
            "phase": phase,
            "round": round_num,
            "text": text,
            "refs": refs,
            "proposal": prop,
            "vote": vote,
            "verified": verified,
            "source": source,
        }
        transcript.append(event)
        if prop is not None:
            proposals[agent_id] = prop
        return event

    # ── Phase 1: Brief ───────────────────────────────────────────────────
    if _cancelled():
        return
    yield {"type": "phase", "phase": "brief", "round": 1}
    yield {"type": "typing", "agent": "commander"}
    if mode == "scripted" and _pace_sleep(pace_ms, cancel_event):
        return
    ev = _emit_turn("commander", "brief", 1, {"scenario_hash": engine["scenario_hash"]})
    if ev:
        yield ev

    # ── Phase 2: Propose ─────────────────────────────────────────────────
    if _cancelled():
        return
    yield {"type": "phase", "phase": "propose", "round": 1}

    # Hydrologist
    yield {"type": "typing", "agent": "hydro"}
    if mode == "scripted" and _pace_sleep(pace_ms, cancel_event):
        return
    sim_res, sim_sum = tb.run_simulation()
    yield {"type": "tool", "agent": "hydro", "name": "run_simulation", "args": {}, "summary": sim_sum}
    worst_cid = tb.worst["id"] if tb.worst else None
    cat_args = {"catchment_id": worst_cid} if worst_cid else {}
    cat_res, cat_sum = tb.catchment_detail(worst_cid)
    yield {"type": "tool", "agent": "hydro", "name": "catchment_detail", "args": cat_args, "summary": cat_sum}
    ev = _emit_turn("hydro", "propose", 1, {"run_simulation": sim_res, "catchment_detail": cat_res})
    if ev:
        yield ev

    # Network Engineer
    if _cancelled():
        return
    yield {"type": "typing", "agent": "network"}
    if mode == "scripted" and _pace_sleep(pace_ms, cancel_event):
        return
    st_res, st_sum = tb.station_detail()
    yield {"type": "tool", "agent": "network", "name": "station_detail", "args": {}, "summary": st_sum}
    target_st = engine["root_cause_station"] or (tb.station_ids[0] if tb.station_ids else None)
    up_res, up_sum = tb.upstream_of(target_st)
    yield {
        "type": "tool",
        "agent": "network",
        "name": "upstream_of",
        "args": {"station_id": target_st},
        "summary": up_sum,
    }
    ev = _emit_turn("network", "propose", 1, {"station_detail": st_res, "upstream_of": up_res})
    if ev:
        yield ev

    # Field Ops Lead
    if _cancelled():
        return
    yield {"type": "typing", "agent": "field"}
    if mode == "scripted" and _pace_sleep(pace_ms, cancel_event):
        return
    crit_res, crit_sum = tb.critical_sites()
    yield {"type": "tool", "agent": "field", "name": "critical_sites", "args": {}, "summary": crit_sum}
    disp_res, disp_sum = tb.dispatch_plan()
    yield {"type": "tool", "agent": "field", "name": "dispatch_plan", "args": {}, "summary": disp_sum}
    ev = _emit_turn("field", "propose", 1, {"critical_sites": crit_res, "dispatch_plan": disp_res})
    if ev:
        yield ev

    # ── Phase 3: Challenge (Risk Auditor sensitivity runs) ───────────────
    if _cancelled():
        return
    yield {"type": "phase", "phase": "challenge", "round": 1}
    yield {"type": "typing", "agent": "auditor"}
    if mode == "scripted" and _pace_sleep(pace_ms, cancel_event):
        return

    low_c = round(max(PARAM_BOUNDS["runoff_c"][0], min(PARAM_BOUNDS["runoff_c"][1], model.params.runoff_c * 0.7)), 4)
    high_c = round(max(PARAM_BOUNDS["runoff_c"][0], min(PARAM_BOUNDS["runoff_c"][1], model.params.runoff_c * 1.3)), 4)
    low_ic = round(
        max(PARAM_BOUNDS["inlet_capture"][0], min(PARAM_BOUNDS["inlet_capture"][1], model.params.inlet_capture * 0.5)),
        4,
    )
    high_ic = round(
        max(PARAM_BOUNDS["inlet_capture"][0], min(PARAM_BOUNDS["inlet_capture"][1], model.params.inlet_capture * 2.0)),
        4,
    )
    low_res, low_sum = tb.run_sensitivity("runoff_c", low_c)
    yield {
        "type": "tool",
        "agent": "auditor",
        "name": "sensitivity",
        "args": {"param": "runoff_c", "value": low_c},
        "summary": low_sum,
    }
    high_res, high_sum = tb.run_sensitivity("runoff_c", high_c)
    yield {
        "type": "tool",
        "agent": "auditor",
        "name": "sensitivity",
        "args": {"param": "runoff_c", "value": high_c},
        "summary": high_sum,
    }
    low_ic_res, low_ic_sum = tb.run_sensitivity("inlet_capture", low_ic)
    yield {
        "type": "tool",
        "agent": "auditor",
        "name": "sensitivity",
        "args": {"param": "inlet_capture", "value": low_ic},
        "summary": low_ic_sum,
    }
    high_ic_res, high_ic_sum = tb.run_sensitivity("inlet_capture", high_ic)
    yield {
        "type": "tool",
        "agent": "auditor",
        "name": "sensitivity",
        "args": {"param": "inlet_capture", "value": high_ic},
        "summary": high_ic_sum,
    }
    rob_rec = tb.record_robustness(
        [
            set(low_res.get("flooded_ids", [])),
            set(high_res.get("flooded_ids", [])),
            set(low_ic_res.get("flooded_ids", [])),
            set(high_ic_res.get("flooded_ids", [])),
        ]
    )
    ev = _emit_turn(
        "auditor",
        "challenge",
        1,
        {
            "sensitivity_runoff_low": low_res,
            "sensitivity_runoff_high": high_res,
            "sensitivity_inlet_low": low_ic_res,
            "sensitivity_inlet_high": high_ic_res,
            "robustness": rob_rec,
        },
        scripted_kwargs={
            "sens_low_c": low_c,
            "sens_high_c": high_c,
            "low_count": low_res["flooded_catchments"],
            "high_count": high_res["flooded_catchments"],
            "sens_low_ic": low_ic,
            "sens_high_ic": high_ic,
            "low_ic_count": low_ic_res["flooded_catchments"],
            "high_ic_count": high_ic_res["flooded_catchments"],
        },
    )
    if ev:
        yield ev

    # ── Phases 4–6: Respond → Draft → Vote (up to 2 revise rounds) ───────
    revise_rounds = 0
    rounds_completed = 0
    objections: list[str] = []
    final_votes: dict[str, dict[str, str]] = {}
    min_fix_res: dict[str, Any] | None = None

    while True:
        round_num = revise_rounds + 1
        rounds_completed = round_num

        # Phase 4: Respond
        if _cancelled():
            return
        if msg_seq < MAX_AGENT_MESSAGES:
            yield {"type": "phase", "phase": "respond", "round": round_num}
            for pid in PROPOSER_IDS:
                if _cancelled():
                    return
                if msg_seq >= MAX_AGENT_MESSAGES:
                    break
                yield {"type": "typing", "agent": pid}
                if mode == "scripted" and _pace_sleep(pace_ms, cancel_event):
                    return
                ev = _emit_turn(
                    pid,
                    "respond",
                    round_num,
                    {"robustness": rob_rec, "objections": objections},
                    scripted_kwargs={"objections": objections},
                )
                if ev:
                    yield ev

        # Phase 5: Draft (Commander calls min_fix on round 1 and drafts prediction + prevention)
        if _cancelled():
            return
        yield {"type": "phase", "phase": "draft", "round": round_num}
        yield {"type": "typing", "agent": "commander"}
        if mode == "scripted" and _pace_sleep(pace_ms, cancel_event):
            return
        if min_fix_res is None:
            min_fix_res, fix_sum = tb.run_min_fix()
            yield {"type": "tool", "agent": "commander", "name": "min_fix", "args": {}, "summary": fix_sum}
        ev = _emit_turn(
            "commander",
            "draft",
            round_num,
            {"robustness": rob_rec, "prevention": min_fix_res, "objections": objections},
        )
        if ev:
            yield ev

        # Phase 6: Vote (all 4 non-commander agents)
        if _cancelled():
            return
        yield {"type": "phase", "phase": "vote", "round": round_num}
        round_votes: dict[str, dict[str, str]] = {}
        objections = []

        for vid in VOTER_IDS:
            if _cancelled():
                return
            if msg_seq < MAX_AGENT_MESSAGES:
                yield {"type": "typing", "agent": vid}
                if mode == "scripted" and _pace_sleep(pace_ms, cancel_event):
                    return
                ev = _emit_turn(vid, "vote", round_num, {"robustness": rob_rec, "prevention": min_fix_res})
                if ev:
                    yield ev
                    vote_obj = ev["vote"] or {"decision": "agree", "reason": "Matches engine evidence."}
                else:
                    _, _, vote_obj = _scripted_turn(vid, "vote", tb)
                    vote_obj = vote_obj or {"decision": "agree", "reason": "Matches engine evidence."}
            else:
                # Hard message budget (24) reached: still emit structured vote event.
                _, _, vote_obj = _scripted_turn(vid, "vote", tb)
                vote_obj = vote_obj or {"decision": "agree", "reason": "Matches engine evidence."}

            round_votes[vid] = vote_obj
            yield {"type": "vote", "agent": vid, "decision": vote_obj["decision"], "reason": vote_obj["reason"]}
            if vote_obj["decision"] == "object":
                objections.append(f"{vid}: {vote_obj['reason']}")

        final_votes = round_votes
        agree_count = sum(1 for v in final_votes.values() if v["decision"] == "agree")
        if agree_count >= 3 or revise_rounds >= MAX_REVISE_ROUNDS:
            break
        revise_rounds += 1

    # ── Phase 7: Consensus ───────────────────────────────────────────────
    if _cancelled():
        return
    yield {"type": "phase", "phase": "consensus", "round": rounds_completed}

    # Commander's closing message stating consensus and verified prevention plan.
    if msg_seq < MAX_AGENT_MESSAGES:
        yield {"type": "typing", "agent": "commander"}
        if mode == "scripted" and _pace_sleep(pace_ms, cancel_event):
            return
        ev = _emit_turn(
            "commander",
            "consensus",
            rounds_completed,
            {"robustness": rob_rec, "prevention": min_fix_res},
        )
        if ev:
            yield ev

    agree_count = sum(1 for v in final_votes.values() if v["decision"] == "agree")
    robust_set = set(tb.robust_ids)
    flooded_pred = [
        {
            "catchment_id": c["id"],
            "depth_class": c["depth_class"],
            "depth_cm": c["depth_cm"],
            "robust": c["id"] in robust_set,
        }
        for c in tb.flooded
    ]
    critical_pred = [
        {
            "id": lm["id"],
            "name_en": lm["name_en"],
            "catchment_id": lm["catchment_id"],
            "depth_class": lm["depth_class"],
        }
        for lm in engine["landmarks"]
        if lm["critical"] and lm["depth_class"] != "dry"
    ]

    prop_confs = [p["confidence"] for p in proposals.values() if isinstance(p.get("confidence"), (int, float))]
    base_conf = sum(prop_confs) / len(prop_confs) if prop_confs else 0.85
    robust_ratio = (len(tb.robust_ids) / len(tb.flooded)) if tb.flooded else 1.0
    agree_ratio = agree_count / len(VOTER_IDS)
    confidence = round(max(0.1, min(0.95, base_conf * (0.6 + 0.25 * robust_ratio + 0.15 * agree_ratio))), 2)

    prevention_out = tb.prevention or {"possible": True, "fixes": [], "blocking_stations": [], "verified": True}

    yield {
        "type": "consensus",
        "agreement": f"{agree_count}/{len(VOTER_IDS)}",
        "rounds": rounds_completed,
        "prediction": {
            "flooded": flooded_pred,
            "root_cause_station": engine["root_cause_station"],
            "first_flood_min": tb.first_flood_min,
            "critical_sites": critical_pred,
            "trucks_assigned": engine["totals"]["trucks_assigned"],
            "confidence": confidence,
            "prevention": prevention_out,
        },
        "engine": engine,
    }
    yield {"type": "done"}
