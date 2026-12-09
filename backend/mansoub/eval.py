"""Triage evaluation harness: LLM path vs the rules baseline on human-labelled posts.

Reads ``data/eval/posts.csv`` (UTF-8, see ``data/eval/README.md``), runs
``triage_rules`` and the LLM ``triage`` on every scored row, and writes
``data/eval/results/<timestamp>.json`` plus ``data/eval/results/latest.json``.

Gold labels: a blank cell means "not labelled", the literal ``none`` place
means "no place". ``gold_*`` fills what it can and a blank gold field falls
back to the agreed A/B value for that field; rows that stay unresolvable are
excluded, never scored. No post text ever lands in the output files, only
post ids.
"""

import argparse
import csv
import json
import os
import re
import sys
import tempfile
from datetime import UTC, datetime

try:
    from .arabic import normalize
    from .data import landmarks_by_id
    from .geo import catchment_of
    from .llm import llm_configured
    from .triage import SEVERITIES, triage, triage_rules
except ImportError:  # running with backend/mansoub/ itself on sys.path
    from arabic import normalize
    from geo import catchment_of
    from llm import llm_configured
    from triage import SEVERITIES, triage, triage_rules

    from data import landmarks_by_id

_PACKAGE_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(_PACKAGE_DIR))
DEFAULT_POSTS_PATH = os.path.join(_REPO_ROOT, "data", "eval", "posts.csv")
DEFAULT_RESULTS_DIR = os.path.join(_REPO_ROOT, "data", "eval", "results")

_HANDLE_RE = re.compile(r"@[A-Za-z0-9_]{3,}")
_REQUIRED_COLUMNS = ("id", "text", "label_place_a", "label_severity_a", "label_place_b", "label_severity_b")

_LEADING_PREPOSITIONS = ("قدام", "عند", "جنب", "ورا", "في")
_DIGITS_RE = re.compile(r"\d{10,}")
_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "0123456789" * 2)


class EvalError(Exception):
    """The evaluation cannot run: bad input data or a personal-data guard hit."""


def _ascii_digits(text: str) -> str:
    """Fold Arabic-Indic and Extended Arabic-Indic digits to ASCII."""
    return text.translate(_ARABIC_DIGITS)


def check_personal_data(rows: list) -> None:
    """Reject any row whose text holds a handle or a phone-like digit run."""
    for row in rows:
        text = row.get("text") or ""
        if _HANDLE_RE.search(text) or _DIGITS_RE.search(_ascii_digits(text)):
            raise EvalError(
                f"refusing to score: row {row.get('id')} looks like it contains "
                "personal data (a handle or phone number); replace it with "
                "[اسم]/[رقم] and re-run"
            )


def load_rows(posts_path: str) -> list:
    """Read the labelled-posts CSV (BOM-tolerant). Raises EvalError on bad input."""
    if not os.path.isfile(posts_path):
        raise EvalError(f"posts file not found: {posts_path}")
    with open(posts_path, encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        missing = [c for c in _REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise EvalError(f"posts file {posts_path} is missing columns: {', '.join(missing)}")
        rows = list(reader)
    blank_lines, dupes, seen = [], [], {}
    for lineno, row in enumerate(rows, start=2):
        row_id = (row.get("id") or "").strip()
        if not row_id:
            blank_lines.append(str(lineno))
            continue
        row["id"] = row_id
        if row_id in seen:
            dupes.append(row_id)
        else:
            seen[row_id] = lineno
    problems = []
    if blank_lines:
        problems.append(f"blank id on lines {', '.join(blank_lines)}")
    if dupes:
        problems.append(f"duplicate ids: {', '.join(sorted(set(dupes)))}")
    if problems:
        raise EvalError(f"posts file {posts_path} has bad ids: {'; '.join(problems)}")
    return rows


def _parse_place(value) -> tuple:
    """Split a place cell into (present, place).

    A blank cell means the labeller said nothing (missing); the literal
    ``none`` means "no place". Any other text is a landmark id candidate.
    """
    text = (value or "").strip()
    if not text:
        return False, None
    if text.lower() == "none":
        return True, None
    return True, text


def _norm_severity(value) -> str | None:
    text = (value or "").strip()
    return text if text in SEVERITIES else None


def resolve_gold(row: dict) -> tuple:
    """Return (gold_place, gold_severity, exclusion_reason).

    Blank cells are missing; the literal ``none`` place means "no place".
    ``gold_*`` fills what it can and a blank gold field falls back to the
    agreed A/B value for that field. Unresolvable rows are excluded.
    """
    by_id = landmarks_by_id()
    gp_present, gold_place = _parse_place(row.get("gold_place"))
    gs_raw = (row.get("gold_severity") or "").strip()
    a_present, a_place = _parse_place(row.get("label_place_a"))
    b_present, b_place = _parse_place(row.get("label_place_b"))
    a_sev_raw = (row.get("label_severity_a") or "").strip()
    b_sev_raw = (row.get("label_severity_b") or "").strip()
    a_sev = _norm_severity(a_sev_raw)
    b_sev = _norm_severity(b_sev_raw)

    if gp_present or gs_raw:
        if gp_present:
            place = gold_place
        elif a_present and b_present and a_place == b_place:
            place = a_place
        elif not (a_present and b_present):
            return None, None, "missing_labels"
        else:
            return None, None, "labellers_disagree"
        if gs_raw:
            severity = _norm_severity(gs_raw)
            if severity is None:
                return None, None, "missing_labels"
        elif a_sev_raw and b_sev_raw and a_sev is not None and a_sev == b_sev:
            severity = a_sev
        elif not (a_sev_raw and b_sev_raw) or a_sev is None or b_sev is None:
            return None, None, "missing_labels"
        else:
            return None, None, "labellers_disagree"
        if place is not None and place not in by_id:
            return None, None, "unknown_place"
        return place, severity, None

    if not (a_present and b_present and a_sev_raw and b_sev_raw):
        return None, None, "missing_labels"
    if a_sev is None or b_sev is None:
        return None, None, "missing_labels"
    if a_place != b_place or a_sev != b_sev:
        return None, None, "labellers_disagree"
    if a_place is not None and a_place not in by_id:
        return None, None, "unknown_place"
    return a_place, a_sev, None


def _alias_core(alias: str) -> str:
    """Normalised alias minus any leading prepositional token."""
    tokens = normalize(alias).split()
    while tokens and tokens[0] in _LEADING_PREPOSITIONS:
        tokens.pop(0)
    return " ".join(tokens)


def find_leaked_aliases(landmarks: list, texts: list) -> list:
    """Return aliases that appear in the eval posts but not in their own names.

    Both sides go through :func:`arabic.normalize`. An alias is a leak when
    its normalised form is a substring of some normalised post text while its
    core (leading قدام/عند/جنب/ورا/في stripped) is a substring of neither the
    landmark's own normalised ``name_ar`` nor ``name_en``.
    """
    norm_texts = [normalize(text) for text in texts]
    leaked = set()
    for landmark in landmarks or []:
        names = [normalize(landmark.get("name_ar") or ""), normalize(landmark.get("name_en") or "")]
        for alias in landmark.get("aliases", []) or []:
            if not alias:
                continue
            norm_alias = normalize(alias)
            if not norm_alias or not any(norm_alias in text for text in norm_texts):
                continue
            core = _alias_core(alias)
            if core and not any(core in name for name in names):
                leaked.add(alias)
    return sorted(leaked)


def _atomic_write(path: str, body: str) -> None:
    """Write ``body`` to ``path`` atomically, cleaning the temp file on error."""
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path) or ".", prefix=".tmp-", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(body)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _catchment_of_landmark(landmark_id: str | None) -> str | None:
    if landmark_id is None:
        return None
    landmark = landmarks_by_id().get(landmark_id)
    if landmark is None:
        return None
    return catchment_of(landmark.get("lat"), landmark.get("lon"))


def cohens_kappa(a_labels: list, b_labels: list) -> float:
    """Cohen's kappa with pe from the marginal label frequencies."""
    n = len(a_labels)
    if n == 0 or len(b_labels) != n:
        return 0.0
    agree = sum(1 for a, b in zip(a_labels, b_labels) if a == b)
    observed = agree / n
    categories = set(a_labels) | set(b_labels)
    expected = sum(a_labels.count(c) / n * (b_labels.count(c) / n) for c in categories)
    if expected == 1.0:
        return 1.0
    return (observed - expected) / (1.0 - expected)


def _severity_f1(true_sevs: list, pred_sevs: list) -> tuple:
    """Macro-F1 over the 5 severity classes; empty classes drop out of the mean."""
    f1s = []
    predicted_counts = {sev: 0 for sev in SEVERITIES}
    for sev in pred_sevs:
        if sev in predicted_counts:
            predicted_counts[sev] += 1
    true_counts = {sev: 0 for sev in SEVERITIES}
    for sev in true_sevs:
        if sev in true_counts:
            true_counts[sev] += 1
    for sev in SEVERITIES:
        tp = sum(1 for t, p in zip(true_sevs, pred_sevs) if t == p == sev)
        fp = predicted_counts[sev] - tp
        fn = true_counts[sev] - tp
        if tp + fp + fn == 0:
            continue
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1s.append(2 * precision * recall / (precision + recall) if precision + recall else 0.0)
    return (sum(f1s) / len(f1s) if f1s else 0.0), true_counts, predicted_counts


def score_method(scored: list, predictions: list, fallbacks=()) -> dict:
    """Score one method's predictions against the gold labels.

    ``scored`` holds (row_id, text, gold_place, gold_severity) and
    ``fallbacks`` holds the scored-list indices whose LLM call fell back to
    rules. Fallback rows count as errors and contribute nothing to coverage,
    macro-F1 or the predicted per-class counts.
    """
    fallback_set = set(fallbacks)
    n = len(scored)
    exact = catchment = sev_ok = covered = 0
    true_sevs, pred_sevs, disagreements = [], [], []
    for i, (entry, pred) in enumerate(zip(scored, predictions)):
        row_id, _, gold_place, gold_sev = entry
        pred_place = pred.get("landmark_id")
        pred_sev = pred.get("severity")
        true_sevs.append(gold_sev)
        if i in fallback_set:
            pred_sevs.append(None)
            ok_exact = ok_catch = ok_sev = False
        else:
            pred_sevs.append(pred_sev)
            if pred_place is not None:
                covered += 1
            ok_exact = pred_place == gold_place
            ok_catch = ok_exact or (
                pred.get("catchment_id") is not None
                and pred.get("catchment_id") == _catchment_of_landmark(gold_place)
            )
            ok_sev = pred_sev == gold_sev
        exact += ok_exact
        catchment += ok_catch
        sev_ok += ok_sev
        if not (ok_exact and ok_catch and ok_sev):
            entry = {
                "id": row_id,
                "gold_place": gold_place,
                "gold_severity": gold_sev,
                "predicted_place": pred_place,
                "predicted_severity": pred_sev,
            }
            if i in fallback_set:
                entry["reason"] = "fallback"
            disagreements.append(entry)
    macro_f1, true_counts, predicted_counts = _severity_f1(true_sevs, pred_sevs)
    return {
        "status": "ok",
        "n": n,
        "location_exact_accuracy": round(exact / n, 3) if n else 0.0,
        "location_catchment_accuracy": round(catchment / n, 3) if n else 0.0,
        "severity_accuracy": round(sev_ok / n, 3) if n else 0.0,
        "severity_macro_f1": round(macro_f1, 3),
        "coverage": round(covered / n, 3) if n else 0.0,
        "per_class_counts": {"true": true_counts, "predicted": predicted_counts},
        "disagreements": disagreements,
    }


def run_eval(
    posts_path: str = DEFAULT_POSTS_PATH,
    results_dir: str = DEFAULT_RESULTS_DIR,
    labelled_by: str = "human",
) -> dict:
    """Run the full evaluation, write the result files atomically, return the payload."""
    rows = load_rows(posts_path)
    check_personal_data(rows)
    scored, excluded = [], []
    a_places, b_places, a_sevs, b_sevs = [], [], [], []
    for row in rows:
        a_place_raw = (row.get("label_place_a") or "").strip()
        b_place_raw = (row.get("label_place_b") or "").strip()
        if a_place_raw and b_place_raw:
            a_places.append("none" if a_place_raw.lower() == "none" else a_place_raw)
            b_places.append("none" if b_place_raw.lower() == "none" else b_place_raw)
        a_sev_raw = (row.get("label_severity_a") or "").strip()
        b_sev_raw = (row.get("label_severity_b") or "").strip()
        if a_sev_raw and b_sev_raw:
            a_sevs.append(a_sev_raw)
            b_sevs.append(b_sev_raw)
        gold_place, gold_sev, reason = resolve_gold(row)
        if reason is not None:
            excluded.append({"id": row.get("id"), "reason": reason})
        else:
            scored.append((row.get("id"), row.get("text") or "", gold_place, gold_sev))
    rules_predictions = [triage_rules(text, report_id=row_id) for row_id, text, _, _ in scored]
    try:
        posts_ref = os.path.relpath(posts_path, _REPO_ROOT)
    except ValueError:
        posts_ref = posts_path
    payload = {
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "posts_csv": posts_ref,
        "labelled_by": labelled_by,
        "n_rows": len(rows),
        "n_scored": len(scored),
        "excluded": excluded,
        "agreement": {
            "place_kappa": round(cohens_kappa(a_places, b_places), 3),
            "severity_kappa": round(cohens_kappa(a_sevs, b_sevs), 3),
        },
        "rules": score_method(scored, rules_predictions),
    }
    if llm_configured():
        os.environ.setdefault("LLM_CACHE_MODE", "record")
        llm_predictions, fallback_ids = [], set()
        print(f"[INFO] eval running LLM triage on {len(scored)} rows (rules first, cache record mode)")
        for i, (row_id, text, _, _) in enumerate(scored):
            result = triage(text, report_id=row_id)
            if result.get("method") != "llm":
                fallback_ids.add(i)
            llm_predictions.append(result)
        llm_section = score_method(scored, llm_predictions, fallback_ids)
        llm_section["fallbacks"] = len(fallback_ids)
        payload["llm"] = llm_section
    else:
        print("[INFO] eval no LLM configured — rules baseline only")
        payload["llm"] = {"status": "not_configured"}
    os.makedirs(results_dir, exist_ok=True)
    body = json.dumps(payload, ensure_ascii=False, indent=2)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    _atomic_write(os.path.join(results_dir, f"{stamp}.json"), body)
    _atomic_write(os.path.join(results_dir, "latest.json"), body)
    print(f"[INFO] eval scored {len(scored)}/{len(rows)} rows -> {os.path.join(results_dir, 'latest.json')}")
    return payload


def main(argv: list | None = None) -> int:
    """CLI entry: ``python -m mansoub.eval [--posts PATH] [--results-dir DIR] [--labelled-by human|AI]``."""
    parser = argparse.ArgumentParser(description="Score triage (rules + LLM) on human-labelled posts.")
    parser.add_argument("--posts", default=DEFAULT_POSTS_PATH)
    parser.add_argument("--results-dir", default=DEFAULT_RESULTS_DIR)
    parser.add_argument("--labelled-by", default="human")
    args = parser.parse_args(argv)
    try:
        run_eval(posts_path=args.posts, results_dir=args.results_dir, labelled_by=args.labelled_by)
    except EvalError as exc:
        print(f"[ERROR] eval {exc}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
