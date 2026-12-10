"""Response dispatch: deterministic crew and truck allocation (design section 5)."""

import json
import os
import re

try:
    from .data import get_landmarks, stations_by_id
    from .geo import haversine_m
    from .llm import LLMUnavailable, chat, llm_configured
except ImportError:  # running with backend/mansoub/ itself on sys.path
    from geo import haversine_m
    from llm import LLMUnavailable, chat, llm_configured

    from data import get_landmarks, stations_by_id

SEVERITY_RANK = {"ankle": 1, "tire": 2, "knee": 3, "car_seat": 4, "unknown": 1}

SEVERITY_WEIGHT = 2
REPORT_WEIGHT = 1
CRITICAL_BONUS = 3
CRITICAL_RADIUS_M = 1000.0

_DIGITS_RE = re.compile(r"\d+")
_ARABIC_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F]")
_ARABIC_INDIC_DIGITS = {chr(0x0660 + i): str(i) for i in range(10)}


def trucks_available_default() -> int:
    """Truck fleet size from ``TRUCKS_AVAILABLE`` (default 25), never negative."""
    try:
        return max(0, int(os.getenv("TRUCKS_AVAILABLE", "25")))
    except ValueError:
        return 25


def _critical_nearby(lat: float, lon: float) -> bool:
    for landmark in get_landmarks():
        if not landmark.get("critical"):
            continue
        if haversine_m(lat, lon, landmark.get("lat"), landmark.get("lon")) <= CRITICAL_RADIUS_M:
            return True
    return False


def plan(diagnosis: dict, triaged: list, trucks_available: int | None = None) -> dict:
    """Deterministic allocation. Same inputs always give the same plan."""
    if trucks_available is None:
        total = trucks_available_default()
    else:
        total = max(0, trucks_available)
    located = [r for r in triaged if r.get("catchment_id") and r.get("landmark_id")]

    locations: dict[str, dict] = {}
    for report in located:
        lid = report.get("landmark_id")
        entry = locations.setdefault(
            lid,
            {"location_id": lid, "lat": report.get("lat"), "lon": report.get("lon"), "reports": 0, "max_rank": 0,
             "max_severity": "unknown"},
        )
        entry["reports"] += 1
        rank = SEVERITY_RANK.get(report.get("severity"), 1)
        severity = report.get("severity") or "unknown"
        if rank > entry["max_rank"] or (
            rank == entry["max_rank"] and entry["max_severity"] == "unknown" and severity != "unknown"
        ):
            entry["max_rank"] = rank
            entry["max_severity"] = severity

    names = {lm.get("id"): lm for lm in get_landmarks()}
    ordered = []
    for lid in sorted(locations):
        entry = locations[lid]
        bonus = CRITICAL_BONUS if _critical_nearby(entry["lat"], entry["lon"]) else 0
        entry["priority_score"] = SEVERITY_WEIGHT * entry["max_rank"] + REPORT_WEIGHT * entry["reports"] + bonus
        entry["critical_nearby"] = bonus > 0
        entry["name_ar"] = (names.get(lid) or {}).get("name_ar")
        ordered.append(entry)
    ordered.sort(key=lambda e: (-e["priority_score"], e["location_id"]))

    assignments = []
    remaining = total
    for entry in ordered:
        if remaining <= 0:
            break
        entry["trucks"] = 1
        remaining -= 1
        assignments.append(entry)
    served = list(assignments)
    if remaining > 0 and served:
        score_sum = sum(e["priority_score"] for e in served)
        if score_sum > 0:
            # Largest remainder with integer arithmetic: sort by (-remainder, location_id).
            allocs = []
            for entry in served:
                whole, rem = divmod(remaining * entry["priority_score"], score_sum)
                entry["trucks"] += whole
                allocs.append((rem, entry["location_id"], whole, entry))
            leftover = remaining - sum(w for _, _, w, _ in allocs)
            allocs.sort(key=lambda item: (-item[0], item[1]))
            for _, _, _, entry in allocs[:leftover]:
                entry["trucks"] += 1

    for entry in served:
        reasons = [f"max_severity:{entry['max_severity']}", f"reports:{entry['reports']}"]
        if entry["critical_nearby"]:
            reasons.append("critical_within_1km")
        entry["reason_codes"] = reasons

    hypothesis = diagnosis.get("hypothesis")
    station_id = diagnosis.get("station_id")
    return {
        "station_crew": station_id if hypothesis == "station_fault" else None,
        "truck_assignments": [
            {
                "location_id": e["location_id"],
                "name_ar": e["name_ar"],
                "lat": e["lat"],
                "lon": e["lon"],
                "trucks": e["trucks"],
                "priority_score": e["priority_score"],
                "reports": e["reports"],
                "reason_codes": e["reason_codes"],
            }
            for e in served
        ],
        "assumptions": [
            {"parameter": "severity_ranks", "value": dict(SEVERITY_RANK), "source": "assumed"},
            {"parameter": "severity_weight", "value": SEVERITY_WEIGHT, "source": "assumed"},
            {"parameter": "report_weight", "value": REPORT_WEIGHT, "source": "assumed"},
            {"parameter": "critical_bonus", "value": CRITICAL_BONUS, "source": "assumed"},
            {"parameter": "critical_radius_m", "value": CRITICAL_RADIUS_M, "source": "assumed"},
            {"parameter": "TRUCKS_AVAILABLE", "value": total,
             "source": "sourced: Youm7" if total == 25 else "assumed"},
        ],
        "trucks_available": total,
    }


def _plan_numbers(plan_data: dict) -> set:
    """Operational integers only: fleet, totals, and per-assignment trucks/scores/counts.

    Coordinates, radii and assumption weights are deliberately excluded so they
    cannot whitelist hallucinated numbers.
    """
    allowed = {str(plan_data.get("trucks_available"))}
    assignments = plan_data.get("truck_assignments") or []
    allowed.add(str(sum(a.get("trucks", 0) for a in assignments)))
    allowed.add(str(len(assignments)))
    for assignment in assignments:
        allowed.add(str(assignment.get("trucks")))
        allowed.add(str(assignment.get("priority_score")))
        allowed.add(str(assignment.get("reports")))
    return allowed


def _station_label_en(station_id: str) -> str:
    props = stations_by_id().get(station_id) or {}
    name = props.get("name_en")
    if isinstance(name, str) and name.strip() and not _ARABIC_RE.search(name):
        return name.strip()
    return str(station_id)


def explain_en(plan_data: dict) -> str:
    """Deterministic English explanation of a computed plan."""
    assignments = plan_data.get("truck_assignments") or []
    total = sum(a["trucks"] for a in assignments)
    places = len(assignments)
    truck_word = "suction truck" if total == 1 else "suction trucks"
    place_word = "location" if places == 1 else "locations"
    crew = plan_data.get("station_crew")
    if crew:
        station_label = _station_label_en(crew)
        return (
            f"Plan: dispatch a maintenance crew to {station_label} "
            f"and allocate {total} {truck_word} across {places} {place_word}."
        )
    return (
        f"Plan: allocate {total} {truck_word} across {places} {place_word} "
        "with no fixed station crew."
    )


def _template(plan_data: dict) -> str:
    total = sum(a["trucks"] for a in plan_data["truck_assignments"])
    places = len(plan_data["truck_assignments"])
    crew = plan_data.get("station_crew")
    if crew:
        return f"الخطة: إرسال طاقم الصيانة إلى {crew} وتوزيع {total} سيارة شفط على {places} مواقع."
    return f"الخطة: توزيع {total} سيارة شفط على {places} مواقع بدون طاقم صيانة ثابت."


def explain(plan_data: dict) -> str:
    """Arabic explanation of a computed plan. The LLM never sets numbers.

    Any digit in the explanation that is not already a plan number discards
    the LLM text in favour of the rules template.
    """
    if not llm_configured():
        return _template(plan_data)
    try:
        response = chat(
            [
                {"role": "system", "content": "اشرح خطة توزيع سيارات الشفط التالية في 600 حرف عربي على الأكثر، بدون أي أرقام جديدة."},
                {"role": "user", "content": json.dumps(plan_data, ensure_ascii=False, sort_keys=True, default=str)},
            ]
        )
        text = response["choices"][0]["message"]["content"]
    except (LLMUnavailable, KeyError, IndexError, TypeError):
        return _template(plan_data)
    if not isinstance(text, str) or not text.strip():
        return _template(plan_data)
    text = text.strip()
    if len(text) > 600:
        print("[WARNING] dispatch explanation too long — using template")
        return _template(plan_data)
    normalised = "".join(_ARABIC_INDIC_DIGITS.get(ch, ch) for ch in text)
    allowed = _plan_numbers(plan_data)
    if any(number not in allowed for number in _DIGITS_RE.findall(normalised)):
        print("[WARNING] dispatch explanation invented a number — using template")
        return _template(plan_data)
    return text
