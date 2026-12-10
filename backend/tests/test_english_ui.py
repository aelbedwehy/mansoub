"""English UI invariants, backend English completeness, replay cache hit, and contrast checks."""

import glob
import math
import os
import random
import re

import httpx
import mansoub.diagnosis as diagnosis_mod
import mansoub.dispatch as dispatch_mod
import mansoub.llm as llm_mod
import mansoub.triage as triage_mod
import pytest
from fastapi.testclient import TestClient
from mansoub.data import get_landmarks, load_incident
from mansoub.diagnosis import (
    _landmark_name_en,
    _reports_by_station,
    _station_name_en,
    diagnose_rules,
)
from mansoub.dispatch import _plan_numbers, _station_label_en, explain_en, plan
from mansoub.triage import triage_rules

REPO_ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
FRONTEND_DIR = os.path.join(REPO_ROOT, "frontend")
NEW_CAIRO_DIR = os.path.join(REPO_ROOT, "data", "new_cairo")
INCIDENTS_DIR = os.path.join(REPO_ROOT, "data", "incidents")

ARABIC_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F]")
DIGITS_RE = re.compile(r"\d+")
DEMO_MODEL = "!!cliproxy:claude-sonnet-5-5"

# Explicit allowlist of (relative_path, stripped_line) -> one-line reason.
# Only lookups that must match Arabic data from the API are allowed here.
ALLOWED_ARABIC_HITS: dict[tuple[str, str], str] = {}

UI_FILES = (
    "frontend/ops.html",
    "frontend/ops.js",
    "frontend/resilyx.html",
    "frontend/resilyx.js",
)


def test_zero_arabic_ui_strings():
    """No Arabic characters appear in ops/resilyx HTML or JS outside the explicit allowlist."""
    unexpected = []
    for rel_path in UI_FILES:
        abs_path = os.path.join(REPO_ROOT, rel_path)
        with open(abs_path, encoding="utf-8") as fh:
            for line_no, raw_line in enumerate(fh, start=1):
                if not ARABIC_RE.search(raw_line):
                    continue
                key = (rel_path, raw_line.strip())
                if key not in ALLOWED_ARABIC_HITS:
                    unexpected.append(f"{rel_path}:{line_no}: {raw_line.strip()}")
    assert not unexpected, "Unexpected Arabic UI strings:\n" + "\n".join(unexpected)


def test_english_ltr_and_shared_top_nav():
    """ops.html (Survey Sheet shell) and resilyx.html declare English LTR and share one top nav.

    Ops Room links the shared shell (mountShell injects the nav at runtime);
    RESILYX keeps the static site-nav markup until its Part 6 remake.
    """
    with open(os.path.join(FRONTEND_DIR, "ops.html"), encoding="utf-8") as fh:
        ops_html = fh.read()
    assert 'lang="en" dir="ltr"' in ops_html
    assert 'href="/static/shared/tokens.css"' in ops_html
    assert 'href="/static/shared/shell.css"' in ops_html
    with open(os.path.join(FRONTEND_DIR, "ops.js"), encoding="utf-8") as fh:
        ops_js = fh.read()
    assert 'mountShell({ page: "ops" })' in ops_js
    with open(os.path.join(FRONTEND_DIR, "shared", "shell.js"), encoding="utf-8") as fh:
        shell_js = fh.read()
    for href in ('"/flood-ops"', '"/lab"', '"/resilyx"'):
        assert href in shell_js, f"shared shell nav is missing {href}"
    with open(os.path.join(FRONTEND_DIR, "resilyx.html"), encoding="utf-8") as fh:
        html = fh.read()
    assert 'lang="en" dir="ltr"' in html
    assert 'href="/static/site-nav.css"' in html
    assert '<nav class="site-nav" aria-label="Main">' in html
    assert 'href="/flood-ops"' in html
    assert 'href="/lab"' in html
    assert 'href="/resilyx"' in html
    assert 'class="site-nav__link is-current" href="/resilyx" aria-current="page"' in html


def _assert_grounded_explanation_en(plan_data: dict, text: str) -> None:
    assert isinstance(text, str) and text.strip(), "explanation_en must be non-empty"
    assert not ARABIC_RE.search(text), f"explanation_en contains Arabic: {text!r}"
    remainder = text
    crew = plan_data.get("station_crew")
    if crew:
        label = _station_label_en(crew)
        # Digits inside a station name must come from its station_id.
        assert set(DIGITS_RE.findall(label)) <= set(DIGITS_RE.findall(str(crew)))
        remainder = remainder.replace(label, "")
    allowed = _plan_numbers(plan_data)
    found = DIGITS_RE.findall(remainder)
    assert all(num in allowed for num in found), (
        f"Ungrounded numbers {found} in explanation_en {text!r}; allowed={sorted(allowed)}"
    )


def _assert_grounded_summary_en(diagnosis: dict, triaged: list, text: str) -> None:
    assert isinstance(text, str) and text.strip(), "summary_en must be non-empty"
    assert not ARABIC_RE.search(text), f"summary_en contains Arabic: {text!r}"
    remainder = text
    station_id = diagnosis.get("station_id")
    if station_id:
        station_label = _station_name_en(station_id)
        assert set(DIGITS_RE.findall(station_label)) <= set(DIGITS_RE.findall(str(station_id)))
        remainder = remainder.replace(station_label, "")
    for report in triaged:
        lid = report.get("landmark_id")
        if lid:
            remainder = remainder.replace(_landmark_name_en(lid), "")
    allowed = {
        str(round(diagnosis["confidence"] * 100)),
        str(len(diagnosis["evidence"])),
    }
    if station_id:
        allowed.add(str(len(_reports_by_station(triaged).get(station_id, []))))
    found = DIGITS_RE.findall(remainder)
    assert all(num in allowed for num in found), (
        f"Ungrounded numbers {found} in summary_en {text!r}; allowed={sorted(allowed)}"
    )


def test_backend_english_strings_for_all_incidents():
    """Every incident in data/incidents/ produces non-empty, Arabic-free, grounded English text."""
    incident_files = sorted(glob.glob(os.path.join(INCIDENTS_DIR, "*.json")))
    assert incident_files, "expected at least one incident file"
    for path in incident_files:
        incident_id = os.path.splitext(os.path.basename(path))[0]
        incident = load_incident(incident_id)
        triaged = [triage_rules(r["text"], report_id=r["id"]) for r in incident["reports"]]
        diagnosis = diagnose_rules(triaged)
        plan_data = plan(diagnosis, triaged)
        _assert_grounded_summary_en(diagnosis, triaged, diagnosis["summary_en"])
        _assert_grounded_explanation_en(plan_data, explain_en(plan_data))


def test_backend_english_strings_for_50_random_alias_sets():
    """50 random report sets built from landmark aliases produce complete, grounded English text."""
    landmarks = get_landmarks()
    assert landmarks
    aliases = [
        (lm["id"], alias)
        for lm in landmarks
        for alias in (lm.get("aliases") or [lm.get("name_ar") or lm["id"]])
        if isinstance(alias, str) and alias.strip()
    ]
    severities = ("", "water ankle deep", "لحد الكاوتش", "لحد الركبة", "لحد الكراسي")
    rng = random.Random(20261210)
    for case_idx in range(50):
        count = rng.randint(1, 10)
        triaged = []
        for rep_idx in range(count):
            if rng.random() < 0.15:
                text = "heavy rain and traffic stopped"
            else:
                _, alias = rng.choice(aliases)
                sev = rng.choice(severities)
                text = f"{alias} {sev}".strip()
            triaged.append(triage_rules(text, report_id=f"S-{case_idx}-{rep_idx}"))
        diagnosis = diagnose_rules(triaged)
        trucks = rng.choice([0, 1, 5, 25])
        plan_data = plan(diagnosis, triaged, trucks_available=trucks)
        _assert_grounded_summary_en(diagnosis, triaged, diagnosis["summary_en"])
        _assert_grounded_explanation_en(plan_data, explain_en(plan_data))


@pytest.mark.skipif(
    not os.path.isfile(os.path.join(NEW_CAIRO_DIR, "stations.geojson")),
    reason="data/new_cairo network is absent",
)
def test_replay_cache_hits_without_network(monkeypatch):
    """Recorded 2 Dec replay hits the offline cache with zero network calls and no fallback."""
    monkeypatch.setenv("MANSOUB_DATA_DIR", NEW_CAIRO_DIR)
    monkeypatch.setenv("LLM_CACHE_MODE", "replay")
    monkeypatch.setenv("LLM_MODEL", DEMO_MODEL)
    monkeypatch.delenv("LLM_API_KEY", raising=False)

    def _forbid_network(*args, **kwargs):
        raise AssertionError("network must not be called in replay mode")

    monkeypatch.setattr(httpx, "post", _forbid_network)

    chat_calls = []
    real_chat = llm_mod.chat

    def _spy_chat(*args, **kwargs):
        chat_calls.append(True)
        try:
            return real_chat(*args, **kwargs)
        except llm_mod.LLMUnavailable as exc:
            raise AssertionError(f"unexpected LLMUnavailable fallback: {exc}") from exc

    monkeypatch.setattr(llm_mod, "chat", _spy_chat)
    monkeypatch.setattr(triage_mod, "chat", _spy_chat)
    monkeypatch.setattr(diagnosis_mod, "chat", _spy_chat)
    monkeypatch.setattr(dispatch_mod, "chat", _spy_chat)

    from main import app

    response = TestClient(app).post("/api/v1/incidents/replay", json={"incident": "2026-12-02"})
    assert response.status_code == 200, response.text
    body = response.json()
    diagnosis = body["diagnosis"]
    plan_data = body["plan"]

    assert chat_calls, "expected recorded LLM replay calls"
    assert diagnosis["method"] == "agent"
    assert diagnosis["station_id"] == "LS-CITY-CENTER"
    assert not any(step["tool"] == "guardrail" for step in diagnosis["trace"])
    assert "City Center lift station" in diagnosis["summary_en"]
    assert not ARABIC_RE.search(diagnosis["summary_en"])
    assert "City Center lift station" in plan_data["explanation_en"]
    assert not ARABIC_RE.search(plan_data["explanation_en"])
    assert diagnosis.get("summary_ar")
    assert plan_data.get("explanation_ar")


def _oklch_to_linear_srgb(lightness: float, chroma: float, hue_deg: float) -> tuple[float, float, float]:
    hue = math.radians(hue_deg)
    a = chroma * math.cos(hue)
    b = chroma * math.sin(hue)
    l_ = lightness + 0.3963377774 * a + 0.2158037573 * b
    m_ = lightness - 0.1055613458 * a - 0.0638541728 * b
    s_ = lightness - 0.0894841775 * a - 1.2914855480 * b
    l_cubed, m_cubed, s_cubed = l_**3, m_**3, s_**3
    r = +4.0767416621 * l_cubed - 3.3077115913 * m_cubed + 0.2309699292 * s_cubed
    g = -1.2684380046 * l_cubed + 2.6097574011 * m_cubed - 0.3413193965 * s_cubed
    bl = -0.0041960863 * l_cubed - 0.7034186147 * m_cubed + 1.7076147010 * s_cubed
    return tuple(max(0.0, min(1.0, c)) for c in (r, g, bl))


def _hex_to_linear_srgb(hex_color: str) -> tuple[float, float, float]:
    h = hex_color.lstrip("#")
    vals = [int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in vals)


def _parse_css_color(value: str) -> tuple[float, float, float]:
    value = value.strip()
    if value.startswith("#"):
        return _hex_to_linear_srgb(value)
    match = re.fullmatch(r"oklch\(\s*([\d.]+)%\s+([\d.]+)\s+([\d.]+)\s*\)", value)
    if match:
        return _oklch_to_linear_srgb(float(match.group(1)) / 100.0, float(match.group(2)), float(match.group(3)))
    raise ValueError(f"Unsupported CSS color token: {value!r}")


def _contrast_ratio(fg: tuple[float, float, float], bg: tuple[float, float, float]) -> float:
    lum_fg = 0.2126 * fg[0] + 0.7152 * fg[1] + 0.0722 * fg[2]
    lum_bg = 0.2126 * bg[0] + 0.7152 * bg[1] + 0.0722 * bg[2]
    hi, lo = max(lum_fg, lum_bg), min(lum_fg, lum_bg)
    return (hi + 0.05) / (lo + 0.05)


def _extract_css_vars(path: str) -> dict[str, str]:
    with open(path, encoding="utf-8") as fh:
        css = fh.read()
    return dict(re.findall(r"(--[a-z0-9-]+)\s*:\s*([^;]+);", css))


def test_wcag_aa_contrast_in_css_tokens():
    """Every text/background token pair in the Survey Sheet tokens (ops),
    resilyx.css, and site-nav.css meets WCAG AA (4.5:1)."""
    sheet_vars = _extract_css_vars(os.path.join(FRONTEND_DIR, "shared", "tokens.css"))
    res_vars = _extract_css_vars(os.path.join(FRONTEND_DIR, "resilyx.css"))
    ink = sheet_vars["--color-ink"]
    ground = sheet_vars["--color-ground"]
    paper = sheet_vars["--color-paper"]

    pairs = [
        # Survey Sheet world (ops page roles)
        ("sheet ink/ground", ink, ground),
        ("sheet ink/paper", ink, paper),
        ("sheet ink-muted/ground", sheet_vars["--color-ink-muted"], ground),
        ("sheet ink-muted/paper", sheet_vars["--color-ink-muted"], paper),
        ("sheet ink-subtle/ground", sheet_vars["--color-ink-subtle"], ground),
        ("sheet fault-ink/fault-bg", sheet_vars["--color-fault-ink"], sheet_vars["--color-fault-bg"]),
        ("sheet fault-ink/paper", sheet_vars["--color-fault-ink"], paper),
        ("sheet ok-ink/ok-bg", sheet_vars["--color-ok-ink"], sheet_vars["--color-ok-bg"]),
        ("sheet warn-ink/warn-bg", sheet_vars["--color-warn-ink"], sheet_vars["--color-warn-bg"]),
        ("sheet info-ink/info-bg", sheet_vars["--color-info-ink"], sheet_vars["--color-info-bg"]),
        ("sheet water-ink/paper", sheet_vars["--color-water-ink"], paper),
        ("sheet prov-sourced", sheet_vars["--color-prov-sourced-ink"], sheet_vars["--color-prov-sourced-bg"]),
        ("sheet prov-derived", sheet_vars["--color-prov-derived-ink"], sheet_vars["--color-prov-derived-bg"]),
        ("sheet prov-assumed", sheet_vars["--color-prov-assumed-ink"], sheet_vars["--color-prov-assumed-bg"]),
        ("sheet prov-calibrated", sheet_vars["--color-prov-calibrated-ink"], sheet_vars["--color-prov-calibrated-bg"]),
        ("sheet prov-reconstructed", sheet_vars["--color-prov-reconstructed-ink"], sheet_vars["--color-prov-reconstructed-bg"]),
        ("sheet ink-inverse/ink", sheet_vars["--color-ink-inverse"], ink),
        # resilyx.css
        ("resilyx text/bg", res_vars["--text"], res_vars["--bg"]),
        ("resilyx text/panel", res_vars["--text"], res_vars["--panel"]),
        ("resilyx text/field", res_vars["--text"], res_vars["--field"]),
        ("resilyx text/table-head", res_vars["--text"], res_vars["--table-head"]),
        ("resilyx muted/bg", res_vars["--muted"], res_vars["--bg"]),
        ("resilyx muted/panel", res_vars["--muted"], res_vars["--panel"]),
        ("resilyx muted/table-head", res_vars["--muted"], res_vars["--table-head"]),
        ("resilyx accent-ink/accent", res_vars["--accent-ink"], res_vars["--accent"]),
        ("resilyx blue/bg", res_vars["--blue"], res_vars["--bg"]),
        ("resilyx blue/panel", res_vars["--blue"], res_vars["--panel"]),
        ("resilyx blue/field", res_vars["--blue"], res_vars["--field"]),
        ("resilyx green/panel", res_vars["--green"], res_vars["--panel"]),
        ("resilyx green/table-head", res_vars["--green"], res_vars["--table-head"]),
        ("resilyx green/marker-bg", res_vars["--green"], "#1c293b"),
        ("resilyx green/marker-hover", res_vars["--green"], "#25344a"),
        ("resilyx red/panel", res_vars["--red"], res_vars["--panel"]),
        ("resilyx red/marker-bg", res_vars["--red"], "#1c293b"),
        ("resilyx red/marker-hover", res_vars["--red"], "#25344a"),
        ("resilyx accent/marker-bg", res_vars["--accent"], "#1c293b"),
        ("resilyx accent/marker-hover", res_vars["--accent"], "#25344a"),
        ("resilyx lavender/panel", res_vars["--lavender"], res_vars["--panel"]),
        ("resilyx lavender/marker-bg", res_vars["--lavender"], "#1c293b"),
        ("resilyx lavender/marker-hover", res_vars["--lavender"], "#25344a"),
        ("resilyx pilot-strong/pilot-bg", "#f8d592", "#30291f"),
        ("resilyx pilot-p/pilot-bg", "#e5d5bb", "#30291f"),
        ("resilyx selection/bg", "#d6eadd", "#23322f"),
        ("resilyx infeasible/bg", "#f0d6d3", "#382b2b"),
        # site-nav.css on the RESILYX page header (ops uses the shared shell)
        ("site-nav link/resilyx-bg", "#c7d3e3", res_vars["--bg"]),
        ("site-nav current", "#171a21", "#e8c474"),
        ("site-nav current-hover", "#171a21", "#f2d48e"),
    ]
    for name, fg_tok, bg_tok in pairs:
        ratio = _contrast_ratio(_parse_css_color(fg_tok), _parse_css_color(bg_tok))
        assert ratio >= 4.5, f"{name} contrast {ratio:.2f}:1 is below WCAG AA (4.5:1)"
