"""Report triage: free-text Arabic report to located observation (design section 3)."""

import json
import re

try:
    from .arabic import normalize
    from .data import get_landmarks, landmarks_by_id
    from .geo import catchment_of
    from .llm import LLMUnavailable, chat
except ImportError:  # running with backend/mansoub/ itself on sys.path
    from arabic import normalize
    from geo import catchment_of
    from llm import LLMUnavailable, chat

    from data import get_landmarks, landmarks_by_id

SEVERITIES = ("ankle", "tire", "knee", "car_seat", "unknown")

_SEVERITY_KEYWORDS = [
    ("car_seat", ["الكراسي", "الكرسي", "جوه العربيه", "داخله العربيات", "seats"]),
    ("knee", ["الركبه", "ركبه", "knee"]),
    ("tire", ["الكاوتش", "العجل", "الكوتش", "tire", "tires", "wheels"]),
    ("ankle", ["الكعب", "الشبشب", "ankle"]),
]

_NORMALISED_KEYWORDS = [(sev, [normalize(k) for k in words]) for sev, words in _SEVERITY_KEYWORDS]


def _is_ascii(s: str) -> bool:
    return bool(s) and all(ord(ch) < 128 for ch in s)


def _contains(normalised: str, needle: str) -> bool:
    """Substring match for Arabic; word-boundary match for ASCII tokens.

    Stops ``tire`` matching ``entire`` and ``AUC`` matching ``sauce``.
    """
    if not needle:
        return False
    if _is_ascii(needle):
        return re.search(r"\b" + re.escape(needle) + r"\b", normalised) is not None
    return needle in normalised


def _match_landmark(normalised: str):
    best = None
    best_len = 0
    for landmark in get_landmarks():
        candidates = list(landmark.get("aliases", []))
        if landmark.get("name_ar"):
            candidates.append(landmark.get("name_ar"))
        for alias in candidates:
            norm_alias = normalize(alias)
            if _contains(normalised, norm_alias) and len(norm_alias) > best_len:
                best = landmark
                best_len = len(norm_alias)
    return best


def _match_severity(normalised: str):
    for severity, keywords in _NORMALISED_KEYWORDS:
        for keyword in keywords:
            if _contains(normalised, keyword):
                return severity, keyword
    return "unknown", None


def triage_rules(text: str, report_id: str | None = None) -> dict:
    """Deterministic gazetteer + keyword triage. Always works, no network."""
    normalised = normalize(text)
    landmark = _match_landmark(normalised)
    severity, keyword = _match_severity(normalised)
    if landmark is not None and severity != "unknown":
        confidence = 0.8
    elif landmark is not None:
        confidence = 0.6
    elif severity != "unknown":
        confidence = 0.3
    else:
        confidence = 0.1
    evidence_parts = []
    if landmark is not None:
        evidence_parts.append(landmark.get("name_ar") or landmark.get("id"))
        lat, lon = landmark.get("lat"), landmark.get("lon")
        catchment_id = catchment_of(lat, lon)
    else:
        lat, lon, catchment_id = None, None, None
    if keyword is not None:
        evidence_parts.append(keyword)
    return {
        "report_id": report_id,
        "landmark_id": landmark.get("id") if landmark else None,
        "lat": lat,
        "lon": lon,
        "catchment_id": catchment_id,
        "severity": severity,
        "confidence": confidence,
        "method": "rules",
        "evidence": " + ".join(evidence_parts)[:200],
    }


def _triage_system_prompt() -> str:
    lines = ["Landmarks (id: arabic name):"]
    for landmark in get_landmarks():
        lines.append(f"- {landmark.get('id')}: {landmark.get('name_ar')}")
    lines.append("Severities: ankle, tire, knee, car_seat, unknown.")
    lines.append('Reply with JSON only: {"landmark_id": <id or null>, "severity": <enum>, "confidence": <0-1>, "rationale": <short>}.')
    return "\n".join(lines)


def _validate_llm_answer(answer) -> dict | None:
    if not isinstance(answer, dict):
        return None
    landmark_id = answer.get("landmark_id")
    if landmark_id is not None and (not isinstance(landmark_id, str) or landmark_id not in landmarks_by_id()):
        return None
    severity = answer.get("severity")
    if severity not in SEVERITIES:
        return None
    confidence = answer.get("confidence")
    if isinstance(confidence, bool) or not isinstance(confidence, (int, float)):
        return None
    confidence = float(confidence)
    if not 0.0 <= confidence <= 1.0:
        return None
    return {"landmark_id": landmark_id, "severity": severity, "confidence": confidence,
            "rationale": str(answer.get("rationale") or "")[:200]}


def triage(text: str, report_id: str | None = None) -> dict:
    """Triage with the LLM when configured, otherwise the rules. LLM output is validated."""
    try:
        answer = _triage_llm(text)
    except LLMUnavailable:
        answer = None
    if answer is None:
        return triage_rules(text, report_id=report_id)
    landmark = landmarks_by_id().get(answer["landmark_id"]) if answer["landmark_id"] else None
    if landmark is not None:
        lat, lon = landmark.get("lat"), landmark.get("lon")
        catchment_id = catchment_of(lat, lon)
    else:
        lat, lon, catchment_id = None, None, None
    return {
        "report_id": report_id,
        "landmark_id": answer["landmark_id"],
        "lat": lat,
        "lon": lon,
        "catchment_id": catchment_id,
        "severity": answer["severity"],
        "confidence": answer["confidence"],
        "method": "llm",
        "evidence": answer["rationale"],
    }


def _triage_llm(text: str) -> dict | None:
    response = chat(
        [
            {"role": "system", "content": _triage_system_prompt()},
            {"role": "user", "content": text},
        ],
        json_mode=True,
    )
    try:
        content = response["choices"][0]["message"]["content"]
        answer = json.loads(content)
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        print(f"[WARNING] triage llm output unreadable: {type(exc).__name__}")
        return None
    valid = _validate_llm_answer(answer)
    if valid is None:
        print("[WARNING] triage llm output failed validation — falling back to rules")
    return valid
