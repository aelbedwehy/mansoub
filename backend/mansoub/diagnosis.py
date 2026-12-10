"""Incident diagnosis: shared root cause from triaged reports (design section 4)."""

import json
import os
import re
import time

try:
    from .data import catchments_by_id, landmarks_by_id, stations_by_id
    from .geo import downstream_chain
    from .llm import LLMUnavailable, chat, llm_configured
except ImportError:  # running with backend/mansoub/ itself on sys.path
    from geo import downstream_chain
    from llm import LLMUnavailable, chat, llm_configured

    from data import catchments_by_id, landmarks_by_id, stations_by_id

HYPOTHESES = ("station_fault", "local_blockage", "insufficient_evidence")
_ARABIC_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F]")
# Inspection tool calls per agent run. submit_diagnosis never counts toward this cap.
MAX_INSPECTION_CALLS = 16  # one catchment_of per report (8 in the 2 Dec replay) + station checks

_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_reports",
            "description": "List the triaged reports (ids, landmark names, severity). No coordinates.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "catchment_of",
            "description": "Return the catchment, the station draining a report's location, and the downstream lift-station chain.",
            "parameters": {
                "type": "object",
                "properties": {"report_id": {"type": "string"}},
                "required": ["report_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "station_status",
            "description": "Return static facts about a lift station or plant.",
            "parameters": {
                "type": "object",
                "properties": {"station_id": {"type": "string"}},
                "required": ["station_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "stations_upstream_of",
            "description": "Return station ids whose downstream chain passes through a station.",
            "parameters": {
                "type": "object",
                "properties": {"station_id": {"type": "string"}},
                "required": ["station_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "submit_diagnosis",
            "description": "Submit the final diagnosis and stop.",
            "parameters": {
                "type": "object",
                "properties": {
                    "hypothesis": {"type": "string"},
                    "station_id": {"type": ["string", "null"]},
                    "confidence": {"type": "number"},
                    "summary_ar": {"type": "string"},
                },
                "required": ["hypothesis", "confidence", "summary_ar"],
            },
        },
    },
]

_SYSTEM_PROMPT = (
    "You diagnose flood incidents on a drainage network. The reports are listed in "
    "the user message with ids, landmark names and severity. Call catchment_of for "
    "located reports, then station_status for candidate stations (get_reports can "
    "repeat the list if needed). A report drains through its catchment station and "
    "every lift station downstream of it; a blocked station backs up everything "
    "upstream, so prefer the most upstream station whose reports meet the thresholds. "
    "You have at most 16 inspection calls, so do not repeat a call. Never guess coordinates. "
    "Finish by calling submit_diagnosis with hypothesis (station_fault, local_blockage "
    "or insufficient_evidence), station_id (or null), confidence (0-1) and summary_ar "
    "(two or three short sentences in Arabic only: write depths as كعب/كاوتش/ركبة/كرسي العربية, "
    "never English labels)."
)


def _report_id(report: dict, i: int) -> str:
    """Stable id for a triaged report, even when it carries no ``report_id``."""
    return report.get("report_id") or f"report-{i}"


def _station_of_catchment(catchment_id: str | None) -> str | None:
    if catchment_id is None:
        return None
    props = catchments_by_id().get(catchment_id)
    return props.get("station_id") if props else None


def _lift_station_ids() -> set:
    return {sid for sid, props in stations_by_id().items() if props.get("kind") == "lift_station"}


def drainage_chain(station_id: str | None) -> list:
    """Lift stations a report drains through: its catchment station plus downstream lift stations.

    Treatment plants never count.
    """
    if not station_id:
        return []
    lift = _lift_station_ids()
    return [sid for sid in downstream_chain(station_id) if sid in lift]


def _reports_by_station(triaged: list) -> dict:
    """Map each lift station to the located reports draining through it."""
    by_station: dict[str, list] = {}
    for report in _located(triaged):
        for sid in drainage_chain(_station_of_catchment(report.get("catchment_id"))):
            by_station.setdefault(sid, []).append(report)
    return by_station


def _most_upstream(qualified_ids: list) -> str | None:
    """Most upstream qualifier: no other qualifying station lies upstream of it. Ties by id."""
    candidates = [
        sid
        for sid in qualified_ids
        if not any(sid != other and sid in downstream_chain(other) for other in qualified_ids)
    ]
    return min(candidates) if candidates else None


def _located(triaged: list) -> list:
    return [r for r in triaged if r.get("catchment_id")]


def _station_name_en(station_id: str) -> str:
    props = stations_by_id().get(station_id) or {}
    name = props.get("name_en")
    if isinstance(name, str) and name.strip() and not _ARABIC_RE.search(name):
        return name.strip()
    return str(station_id)


def _landmark_name_en(landmark_id: str) -> str:
    landmark = landmarks_by_id().get(landmark_id) or {}
    name = landmark.get("name_en")
    if isinstance(name, str) and name.strip() and not _ARABIC_RE.search(name):
        return name.strip()
    for alias in landmark.get("aliases") or []:
        if isinstance(alias, str) and alias.strip() and not _ARABIC_RE.search(alias):
            return alias.strip()
    return str(landmark_id)


def _places_en(reports: list) -> list[str]:
    return sorted({_landmark_name_en(r["landmark_id"]) for r in reports if r.get("landmark_id")})


def _build_summary_en(
    hypothesis: str,
    station_id: str | None,
    confidence: float,
    triaged: list,
) -> str:
    """Deterministic English diagnosis summary built from rule and diagnosis fields."""
    located = _located(triaged)
    located_count = len(located)
    pct = round(confidence * 100)
    report_word = "report" if located_count == 1 else "reports"
    if hypothesis == "station_fault" and station_id:
        station_reports = _reports_by_station(triaged).get(station_id, [])
        n = len(station_reports)
        places = _places_en(station_reports)
        station_label = _station_name_en(station_id)
        if places:
            return (
                f"Shared fault suspected at {station_label}: "
                f"{n} of {located_count} located {report_word} drain through it "
                f"({', '.join(places)}; confidence {pct}%)."
            )
        return (
            f"Shared fault suspected at {station_label}: "
            f"{n} of {located_count} located {report_word} drain through it "
            f"(confidence {pct}%)."
        )
    if hypothesis == "local_blockage":
        places = _places_en(located)
        if places:
            return (
                f"Local blockage suspected across {located_count} located {report_word} "
                f"({', '.join(places)}) with no single shared lift station (confidence {pct}%)."
            )
        return (
            f"Local blockage suspected across {located_count} located {report_word} "
            f"with no single shared lift station (confidence {pct}%)."
        )
    places = _places_en(located)
    if places:
        return (
            f"Insufficient evidence: {located_count} located {report_word} "
            f"({', '.join(places)}; confidence {pct}%)."
        )
    return f"Insufficient evidence: {located_count} located {report_word} (confidence {pct}%)."


def diagnose_rules(triaged: list) -> dict:
    """Deterministic root-cause rule over downstream chains (design revision 2026-12-09).

    Each located report drains through its catchment station and every lift
    station downstream of it. A station qualifies with n>=3, k>=2, share>=0.6;
    the most upstream qualifier wins. Always works, no network.
    """
    located = _located(triaged)
    located_count = len(located)
    by_station = _reports_by_station(triaged)

    qualified: dict[str, tuple] = {}
    for station_id, reports in by_station.items():
        n = len(reports)
        k = len({r.get("landmark_id") for r in reports if r.get("landmark_id")})
        share = (n / located_count) if located_count else 0.0
        if n >= 3 and k >= 2 and share >= 0.6:
            qualified[station_id] = (n, k, share)
    top_station = _most_upstream(sorted(qualified))
    top_reports = by_station.get(top_station, []) if top_station else []

    trace = []
    step = 0
    for i, report in enumerate(triaged):
        step += 1
        rid = _report_id(report, i)
        catchment_id = report.get("catchment_id")
        trace.append(
            {
                "step": step,
                "tool": "catchment_of",
                "args": {"report_id": rid},
                "result_summary": f"{rid} -> {catchment_id or 'no catchment'}",
                "t_ms": 0,
            }
        )
    if top_station:
        step += 1
        upstream = _tool_stations_upstream_of(top_station)["upstream_ids"]
        trace.append(
            {
                "step": step,
                "tool": "stations_upstream_of",
                "args": {"station_id": top_station},
                "result_summary": f"upstream of {top_station}: {upstream}",
                "t_ms": 0,
            }
        )
        step += 1
        trace.append(
            {
                "step": step,
                "tool": "station_status",
                "args": {"station_id": top_station},
                "result_summary": f"{top_station} drains {len(top_reports)} of {located_count} located reports",
                "t_ms": 0,
            }
        )

    affected = sorted({r.get("catchment_id") for r in located})
    evidence = [
        {
            "report_id": _report_id(r, i),
            "catchment_id": r.get("catchment_id"),
            "station_id": _station_of_catchment(r.get("catchment_id")),
        }
        for i, r in enumerate(triaged)
        if r.get("catchment_id")
    ]

    if top_station:
        n, k, share = qualified[top_station]
        confidence = min(0.95, 0.5 + 0.5 * share * min(1.0, k / 3.0))
        hypothesis, station_id = "station_fault", top_station
    elif located_count >= 2:
        hypothesis, station_id, confidence = "local_blockage", None, 0.4
    else:
        hypothesis, station_id, confidence = "insufficient_evidence", None, 0.2

    return {
        "hypothesis": hypothesis,
        "station_id": station_id,
        "confidence": confidence,
        "affected_catchments": affected,
        "evidence": evidence,
        "trace": trace,
        "method": "rules",
        "summary_en": _build_summary_en(hypothesis, station_id, confidence, triaged),
    }


def _tool_get_reports(triaged: list) -> dict:
    names = landmarks_by_id()
    return {
        "reports": [
            {
                "report_id": _report_id(r, i),
                "landmark_id": r.get("landmark_id"),
                "landmark_ar": (names.get(r.get("landmark_id")) or {}).get("name_ar"),
                "severity": r.get("severity"),
            }
            for i, r in enumerate(triaged)
        ]
    }


def _tool_catchment_of(triaged: list, report_id: str) -> dict:
    for i, r in enumerate(triaged):
        if _report_id(r, i) == report_id:
            catchment_id = r.get("catchment_id")
            station_id = _station_of_catchment(catchment_id)
            props = catchments_by_id().get(catchment_id) or {} if catchment_id else {}
            return {
                "report_id": report_id,
                "catchment_id": catchment_id,
                "station_id": station_id,
                "drainage_chain": drainage_chain(station_id),
                "provenance": props.get("provenance"),
            }
    return {"report_id": report_id, "error": "unknown report_id"}


def _tool_station_status(station_id: str) -> dict:
    props = stations_by_id().get(station_id)
    if props is None:
        return {"station_id": station_id, "error": "unknown station_id"}
    return {
        "station_id": station_id,
        "name": props.get("name_ar") or props.get("name_en"),
        "kind": props.get("kind"),
        "pumps": props.get("pumps"),
        "downstream_id": props.get("downstream_id"),
        "provenance": props.get("provenance"),
        "status": "unknown — no telemetry",
    }


def _tool_stations_upstream_of(station_id: str) -> dict:
    upstream = [sid for sid in stations_by_id() if sid != station_id and station_id in downstream_chain(sid)]
    return {"station_id": station_id, "upstream_ids": sorted(upstream)}


def _execute_tool(triaged: list, name: str, args: dict):
    if name == "get_reports":
        return _tool_get_reports(triaged), False
    if name == "catchment_of":
        return _tool_catchment_of(triaged, args.get("report_id")), False
    if name == "station_status":
        return _tool_station_status(args.get("station_id")), False
    if name == "stations_upstream_of":
        return _tool_stations_upstream_of(args.get("station_id")), False
    if name == "submit_diagnosis":
        return {"accepted": True}, True
    return {"error": f"unknown tool {name}"}, False


def _validate_candidate(candidate) -> dict | None:
    if not isinstance(candidate, dict):
        return None
    hypothesis = candidate.get("hypothesis")
    if hypothesis not in HYPOTHESES:
        return None
    station_id = candidate.get("station_id")
    if station_id is not None and (not isinstance(station_id, str) or station_id not in stations_by_id()):
        return None
    confidence = candidate.get("confidence")
    if isinstance(confidence, bool) or not isinstance(confidence, (int, float)):
        return None
    confidence = float(confidence)
    if not 0.0 <= confidence <= 1.0:
        return None
    if hypothesis == "station_fault" and not station_id:
        return None
    return {
        "hypothesis": hypothesis,
        "station_id": station_id,
        "confidence": confidence,
        "summary_ar": str(candidate.get("summary_ar") or "")[:600],
    }


def _user_message(triaged: list) -> str:
    names = landmarks_by_id()
    lines = []
    for i, r in enumerate(triaged):
        rid = _report_id(r, i)
        landmark = names.get(r.get("landmark_id") or "")
        label = (landmark or {}).get("name_ar") or r.get("landmark_id") or "unknown place"
        lines.append(f"- {rid}: {label} — severity {r.get('severity')}")
    return "Flood reports:\n" + "\n".join(lines)


def diagnose_agent(triaged: list) -> dict:
    """Tool-using diagnosis with the rules guardrail (design section 4).

    Returns ``method: agent`` only when the agent's answer agrees with
    ``diagnose_rules``; otherwise the rules result with a guardrail trace step.
    """
    rules = diagnose_rules(triaged)
    if not llm_configured():
        return rules
    try:
        timeout_s = float(os.getenv("LLM_TIMEOUT_S", "20"))
    except ValueError:
        timeout_s = 20.0
    deadline = time.monotonic() + timeout_s

    messages = [
        {"role": "system", "content": _SYSTEM_PROMPT},
        {"role": "user", "content": _user_message(triaged)},
    ]
    trace = []
    inspections = 0
    try:
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                print("[WARNING] diagnosis agent hit overall timeout — falling back to rules")
                return rules
            response = chat(messages, tools=_TOOLS, timeout_s=remaining)
            try:
                message = response["choices"][0]["message"]
            except (KeyError, IndexError, TypeError):
                message = None
            if not isinstance(message, dict):
                print("[WARNING] diagnosis agent got no tool calls — falling back to rules")
                return rules
            tool_calls = message.get("tool_calls") or []
            if not isinstance(tool_calls, list) or not tool_calls:
                print("[WARNING] diagnosis agent stopped without submit_diagnosis — falling back to rules")
                return rules
            messages.append(
                {
                    "role": "assistant",
                    "content": message.get("content"),
                    "tool_calls": [
                        {
                            "id": tc.get("id"),
                            "type": "function",
                            "function": {
                                "name": tc.get("function", {}).get("name"),
                                "arguments": tc.get("function", {}).get("arguments", "{}"),
                            },
                        }
                        for tc in tool_calls
                    ],
                }
            )
            candidate = None
            for tc in tool_calls:
                fn = tc.get("function") if isinstance(tc, dict) else None
                fn = fn if isinstance(fn, dict) else {}
                name = fn.get("name")
                raw_args = fn.get("arguments") or "{}"
                try:
                    args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
                except ValueError:
                    args = {}
                if not isinstance(args, dict):
                    args = {}
                if name != "submit_diagnosis":
                    inspections += 1
                    if inspections > MAX_INSPECTION_CALLS:
                        print(f"[WARNING] diagnosis agent exceeded {MAX_INSPECTION_CALLS} inspection tool calls — falling back to rules")
                        return rules
                started = time.monotonic()
                result, is_submit = _execute_tool(triaged, name, args)
                elapsed_ms = int((time.monotonic() - started) * 1000)
                trace.append(
                    {
                        "step": len(trace) + 1,
                        "tool": name,
                        "args": args,
                        "result_summary": json.dumps(result, ensure_ascii=False)[:300],
                        "t_ms": elapsed_ms,
                    }
                )
                tool_id = tc.get("id") if isinstance(tc, dict) else None
                messages.append({"role": "tool", "tool_call_id": tool_id, "content": json.dumps(result, ensure_ascii=False)})
                if is_submit:
                    candidate = args
            if candidate is not None:
                return _guardrail(triaged, rules, candidate, trace)
    except LLMUnavailable as exc:
        print(f"[WARNING] diagnosis agent unavailable ({exc}) — falling back to rules")
        return rules


def _guardrail(triaged: list, rules: dict, candidate: dict, trace: list) -> dict:
    valid = _validate_candidate(candidate)
    if valid is not None and valid["hypothesis"] == rules["hypothesis"] and valid["station_id"] == rules["station_id"]:
        confidence = min(valid["confidence"], rules["confidence"])
        return {
            "hypothesis": valid["hypothesis"],
            "station_id": valid["station_id"],
            "confidence": confidence,
            "affected_catchments": rules["affected_catchments"],
            "evidence": rules["evidence"],
            "trace": trace,
            "method": "agent",
            "summary_ar": valid["summary_ar"],
            "summary_en": _build_summary_en(valid["hypothesis"], valid["station_id"], confidence, triaged),
        }
    rejected = (candidate or {}).get("station_id") if isinstance(candidate, dict) else None
    guarded = dict(rules)
    guarded_trace = list(rules["trace"]) + [
        {
            "step": len(rules["trace"]) + 1,
            "tool": "guardrail",
            "args": {"rejected_station": rejected},
            "result_summary": f"rejected {rejected} because the agent contradicted the tool evidence",
            "t_ms": 0,
        }
    ]
    guarded["trace"] = guarded_trace
    return guarded
