"""Evaluation harness tests (report-eval tasks 1.1-1.3).

The 4-row fixture lives in ``fixtures/eval/posts-4row.csv``. Expected values
below are computed by hand from the fixture and the rules triage outputs
(probed with MANSOUB_DATA_DIR=fixtures/new_cairo):

- F-001 "المية لحد الكاوتش قدام الأمريكية" -> rules (LM-AUC, tire).
  A=B=(LM-AUC, tire), so gold=(LM-AUC, tire). Exact/catchment/severity all hit.
- F-002 "الميه لحد الركبه عند النائب العام" -> rules (LM-PROS, knee).
  A=(LM-PROS, knee) vs B=(LM-PROS, tire) disagree, gold=(LM-PROS, knee).
  All three hit via the gold override.
- F-003 "المية لحد الكاوتش عند النائب العام وجنوب الأكاديمية"
  -> rules (LM-PROS, tire) on the longer alias. A=B=(LM-POLICE-SOUTH, tire),
  so gold=(LM-POLICE-SOUTH, tire). Exact misses, but both landmarks sit in
  C-CITY-2 so the catchment hits, and severity hits.
- F-004: A=(LM-AUC, tire) vs B=(LM-POLICE-SOUTH, tire), no gold -> excluded.

Scored hand computation (n=3):
- location exact: 2/3 = 0.667; catchment: 3/3 = 1.0; severity: 3/3 = 1.0.
- coverage: 3/3 predictions carry a landmark = 1.0.
- severity macro-F1: true {tire: 2, knee: 1}, predicted identical, so
  F1(tire) = F1(knee) = 1.0; ankle/car_seat/unknown have neither true nor
  predicted members and drop out -> macro = 1.0.

Kappa hand computation (every row labels both fields, so all 4 rows count):
- place: A=[AUC, PROS, PS, AUC], B=[AUC, PROS, PS, PS]; po=3/4=0.75;
  pe=(2/4)(1/4)+(1/4)(1/4)+(1/4)(2/4)=0.3125;
  kappa=(0.75-0.3125)/(1-0.3125)=0.4375/0.6875=0.63636.. -> 0.636.
- severity: A=[tire, knee, tire, tire], B=[tire, tire, tire, tire];
  po=3/4=0.75, pe=(3/4)(4/4)=0.75 -> kappa=0.0.
"""

import csv
import os

import mansoub.eval as eval_mod
import pytest
from mansoub.eval import EvalError, cohens_kappa, find_leaked_aliases, run_eval

FIXTURE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "new_cairo")
POSTS_4ROW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "eval", "posts-4row.csv")
HEADER = "id,text,source_kind,source_url,posted_at,label_place_a,label_severity_a,label_place_b,label_severity_b,notes\n"


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("MANSOUB_DATA_DIR", FIXTURE_DIR)
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.delenv("LLM_MODEL", raising=False)
    monkeypatch.setenv("LLM_CACHE_MODE", "off")


def test_known_four_rows_match_hand_computed_values(tmp_path):
    payload = run_eval(posts_path=POSTS_4ROW, results_dir=str(tmp_path))
    assert payload["n_rows"] == 4
    assert payload["n_scored"] == 3
    assert payload["excluded"] == [{"id": "F-004", "reason": "labellers_disagree"}]
    assert payload["agreement"] == {"place_kappa": 0.636, "severity_kappa": 0.0}
    rules = payload["rules"]
    assert rules["status"] == "ok"
    assert rules["n"] == 3
    assert rules["location_exact_accuracy"] == 0.667
    assert rules["location_catchment_accuracy"] == 1.0
    assert rules["severity_accuracy"] == 1.0
    assert rules["severity_macro_f1"] == 1.0
    assert rules["coverage"] == 1.0
    assert rules["per_class_counts"]["true"] == {"ankle": 0, "tire": 2, "knee": 1, "car_seat": 0, "unknown": 0}
    assert rules["per_class_counts"]["predicted"] == {"ankle": 0, "tire": 2, "knee": 1, "car_seat": 0, "unknown": 0}
    assert len(rules["disagreements"]) == 1
    only = rules["disagreements"][0]
    assert only["id"] == "F-003"
    assert only["gold_place"] == "LM-POLICE-SOUTH" and only["predicted_place"] == "LM-PROS"
    assert payload["llm"] == {"status": "not_configured"}


def test_empty_csv_scores_nothing_but_still_writes_latest(tmp_path):
    posts = tmp_path / "posts.csv"
    posts.write_text(HEADER, encoding="utf-8")
    payload = run_eval(posts_path=str(posts), results_dir=str(tmp_path / "results"))
    assert payload["n_rows"] == 0
    assert payload["n_scored"] == 0
    assert payload["excluded"] == []
    assert payload["agreement"] == {"place_kappa": 0.0, "severity_kappa": 0.0}
    assert payload["rules"]["location_exact_accuracy"] == 0.0
    assert payload["rules"]["severity_macro_f1"] == 0.0
    assert payload["rules"]["coverage"] == 0.0
    assert payload["llm"] == {"status": "not_configured"}
    assert os.path.isfile(os.path.join(str(tmp_path / "results"), "latest.json"))


def test_no_llm_writes_not_configured_and_no_post_text(tmp_path):
    payload = run_eval(posts_path=POSTS_4ROW, results_dir=str(tmp_path))
    assert payload["llm"] == {"status": "not_configured"}
    assert payload["rules"]["status"] == "ok"
    with open(os.path.join(str(tmp_path), "latest.json"), encoding="utf-8") as fh:
        body = fh.read()
    assert "F-003" in body and "F-004" in body
    for snippet in ("الكاوتش", "الأمريكية", "الأكاديمية", "الركبه", "النائب العام"):
        assert snippet not in body


@pytest.mark.parametrize(
    "text",
    [
        "المية لحد الكاوتش قدام الأمريكية @someone123",
        "كلمني على 01234567890 المية لحد الركبة",
        "كلمني على ٠١٢٣٤٥٦٧٨٩ المية لحد الركبة",
    ],
)
def test_personal_data_guard_names_row_before_scoring(tmp_path, text):
    posts = tmp_path / "posts.csv"
    posts.write_text(
        HEADER + f'P-9,"{text}",facebook_public,,2026-12-02 18:40,LM-AUC,tire,LM-AUC,tire,\n',
        encoding="utf-8",
    )
    with pytest.raises(EvalError, match="P-9"):
        run_eval(posts_path=str(posts), results_dir=str(tmp_path / "results"))
    assert not os.path.exists(os.path.join(str(tmp_path / "results"), "latest.json"))


def test_kappa_unit_cases():
    assert cohens_kappa([], []) == 0.0
    assert cohens_kappa(["a", "a"], ["a", "a"]) == 1.0
    assert cohens_kappa(["a", "b"], ["a", "b"]) == 1.0


def test_labelled_by_defaults_to_human_and_is_overridable(tmp_path):
    assert run_eval(posts_path=POSTS_4ROW, results_dir=str(tmp_path))["labelled_by"] == "human"
    assert (
        run_eval(posts_path=POSTS_4ROW, results_dir=str(tmp_path), labelled_by="AI")["labelled_by"]
        == "AI"
    )


def test_no_alias_comes_only_from_eval_posts(monkeypatch):
    """No gazetteer alias may be a leak against the collected posts.

    Skips until people collect data/eval/posts.csv.
    """
    import mansoub.data as data_mod

    posts_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "eval", "posts.csv"
    )
    if not os.path.isfile(posts_path):
        pytest.skip("no posts.csv collected yet")
    monkeypatch.delenv("MANSOUB_DATA_DIR", raising=False)
    with open(posts_path, encoding="utf-8-sig") as fh:
        texts = [row.get("text") or "" for row in csv.DictReader(fh)]
    assert find_leaked_aliases(data_mod.get_landmarks(), texts) == []


def test_find_leaked_aliases_flags_only_underived_aliases():
    """Normalised leak ("دوار اللوتس الغرقانة" vs post "…الغرقانه") is caught;
    prepositional aliases ("قدام …", "ورا …") whose core sits in the
    landmark's own name are not flagged."""
    landmarks = [
        {
            "id": "LM-LOTUS",
            "name_ar": "دوار اللوتس",
            "name_en": "Lotus Roundabout",
            "aliases": ["دوار اللوتس الغرقانة", "قدام دوار اللوتس"],
        },
        {
            "id": "LM-AUC",
            "name_ar": "الجامعة الأمريكية",
            "name_en": "AUC",
            "aliases": ["قدام الأمريكية"],
        },
        {
            "id": "LM-PROS",
            "name_ar": "النائب العام",
            "name_en": "",
            "aliases": ["ورا النائب العام"],
        },
    ]
    texts = [
        "الميه واصله لحد دوار اللوتس الغرقانه",
        "المية لحد الكاوتش قدام الأمريكية",
        "زحمة ورا النائب العام",
    ]
    assert find_leaked_aliases(landmarks, texts) == ["دوار اللوتس الغرقانة"]


def test_bom_file_matches_plain_fixture(tmp_path):
    """A UTF-8 BOM must not change the numbers (utf-8-sig)."""
    with open(POSTS_4ROW, "rb") as fh:
        raw = fh.read()
    bom_posts = tmp_path / "posts.csv"
    bom_posts.write_bytes(b"\xef\xbb\xbf" + raw)
    bom = run_eval(posts_path=str(bom_posts), results_dir=str(tmp_path / "bom"))
    ref = run_eval(posts_path=POSTS_4ROW, results_dir=str(tmp_path / "ref"))
    assert bom["n_rows"] == ref["n_rows"] == 4
    assert bom["n_scored"] == ref["n_scored"] == 3
    assert bom["rules"] == ref["rules"]
    assert bom["agreement"] == ref["agreement"]


def test_duplicate_and_blank_ids_rejected(tmp_path):
    dup = tmp_path / "dup.csv"
    dup.write_text(
        HEADER + "D-1,نص,facebook_public,,2026-12-02 18:40,LM-AUC,tire,LM-AUC,tire,\n" * 2,
        encoding="utf-8",
    )
    with pytest.raises(EvalError, match="D-1"):
        run_eval(posts_path=str(dup), results_dir=str(tmp_path / "dup-out"))
    blank = tmp_path / "blank.csv"
    blank.write_text(
        HEADER + ",نص,facebook_public,,2026-12-02 18:40,LM-AUC,tire,LM-AUC,tire,\n",
        encoding="utf-8",
    )
    with pytest.raises(EvalError, match="blank id"):
        run_eval(posts_path=str(blank), results_dir=str(tmp_path / "blank-out"))


def test_missing_columns_rejected(tmp_path):
    posts = tmp_path / "posts.csv"
    posts.write_text("id,text,label_place_a\nX-1,نص,LM-AUC\n", encoding="utf-8")
    with pytest.raises(EvalError, match="label_severity_a"):
        run_eval(posts_path=str(posts), results_dir=str(tmp_path / "out"))


HEADER_GOLD = HEADER.rstrip("\n") + ",gold_place,gold_severity\n"


def test_partial_gold_falls_back_to_agreed_ab(tmp_path):
    """G-1 fills its blank gold severity from the agreed A/B value and scores;
    G-2 disagrees on that field, so it stays excluded; G-3 fills a blank gold
    place the same way."""
    posts = tmp_path / "posts.csv"
    posts.write_text(
        HEADER_GOLD
        + "G-1,المية لحد الكاوتش قدام الأمريكية,x,,2026-12-02 18:00,LM-AUC,tire,LM-AUC,tire,,LM-AUC,\n"
        + "G-2,المية لحد الكاوتش قدام الأمريكية,x,,2026-12-02 18:05,LM-AUC,tire,LM-AUC,knee,,LM-AUC,\n"
        + "G-3,الميه لحد الركبه عند النائب العام,x,,2026-12-02 18:10,LM-PROS,knee,LM-PROS,knee,,,knee\n",
        encoding="utf-8",
    )
    payload = run_eval(posts_path=str(posts), results_dir=str(tmp_path / "out"))
    assert payload["n_scored"] == 2
    assert payload["excluded"] == [{"id": "G-2", "reason": "labellers_disagree"}]
    assert payload["rules"]["disagreements"] == []


def test_unknown_place_excluded(tmp_path):
    """A==B on an id outside the gazetteer excludes the row as unknown_place."""
    posts = tmp_path / "posts.csv"
    posts.write_text(
        HEADER + "U-1,نص,x,,2026-12-02 18:00,LM-NOWHERE,tire,LM-NOWHERE,tire,\n",
        encoding="utf-8",
    )
    payload = run_eval(posts_path=str(posts), results_dir=str(tmp_path / "out"))
    assert payload["n_scored"] == 0
    assert payload["excluded"] == [{"id": "U-1", "reason": "unknown_place"}]


def test_kappa_ignores_blank_cells(tmp_path):
    """Only the 1 doubly-labelled pair counts: po=1 on 1 pair gives pe=1,
    so kappa=1.0 for both fields; the 2 half-labelled rows are excluded."""
    posts = tmp_path / "posts.csv"
    posts.write_text(
        HEADER
        + "K-1,نص,x,,2026-12-02 18:00,LM-AUC,tire,LM-AUC,tire,\n"
        + "K-2,نص,x,,2026-12-02 18:05,,,LM-AUC,tire,\n"
        + "K-3,نص,x,,2026-12-02 18:10,LM-AUC,tire,,,\n",
        encoding="utf-8",
    )
    payload = run_eval(posts_path=str(posts), results_dir=str(tmp_path / "out"))
    assert payload["n_scored"] == 1
    assert payload["excluded"] == [
        {"id": "K-2", "reason": "missing_labels"},
        {"id": "K-3", "reason": "missing_labels"},
    ]
    assert payload["agreement"] == {"place_kappa": 1.0, "severity_kappa": 1.0}


def _fake_llm_result(method):
    def _fake(text, report_id=None):
        return {
            "report_id": report_id,
            "landmark_id": "LM-AUC",
            "lat": 30.0197,
            "lon": 31.5,
            "catchment_id": "C-CITY-1",
            "severity": "tire",
            "confidence": 0.9,
            "method": method,
            "evidence": "test",
        }

    return _fake


def _llm_env(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    monkeypatch.setenv("LLM_MODEL", "test-model")


def test_llm_success_rows_count_as_llm(monkeypatch, tmp_path):
    """A method=llm answer scores normally: hand computation on the 4-row
    fixture (scored F-001/F-002/F-003, always predicting AUC/tire/C-CITY-1):
    exact 1/3=0.333, catchment 1/3=0.333, severity 2/3=0.667, coverage 1.0;
    macro-F1: tire F1=0.8 (tp=2, fp=1), knee F1=0, others empty -> 0.4."""
    _llm_env(monkeypatch)
    monkeypatch.setattr(eval_mod, "triage", _fake_llm_result("llm"))
    payload = run_eval(posts_path=POSTS_4ROW, results_dir=str(tmp_path))
    llm = payload["llm"]
    assert llm["status"] == "ok"
    assert llm["fallbacks"] == 0
    assert llm["location_exact_accuracy"] == 0.333
    assert llm["location_catchment_accuracy"] == 0.333
    assert llm["severity_accuracy"] == 0.667
    assert llm["severity_macro_f1"] == 0.4
    assert llm["coverage"] == 1.0
    assert [d["id"] for d in llm["disagreements"]] == ["F-002", "F-003"]
    assert all("reason" not in d for d in llm["disagreements"])


def test_llm_all_fallback_counts_as_error(monkeypatch, tmp_path):
    """Every row falling back to rules is an error contributing nothing to
    coverage, macro-F1 or predicted counts."""
    _llm_env(monkeypatch)
    monkeypatch.setattr(eval_mod, "triage", _fake_llm_result("rules"))
    payload = run_eval(posts_path=POSTS_4ROW, results_dir=str(tmp_path))
    llm = payload["llm"]
    assert llm["status"] == "ok"
    assert llm["fallbacks"] == 3
    assert llm["location_exact_accuracy"] == 0.0
    assert llm["location_catchment_accuracy"] == 0.0
    assert llm["severity_accuracy"] == 0.0
    assert llm["severity_macro_f1"] == 0.0
    assert llm["coverage"] == 0.0
    assert llm["per_class_counts"]["predicted"] == {"ankle": 0, "tire": 0, "knee": 0, "car_seat": 0, "unknown": 0}
    assert llm["per_class_counts"]["true"] == {"ankle": 0, "tire": 2, "knee": 1, "car_seat": 0, "unknown": 0}
    assert [d["id"] for d in llm["disagreements"]] == ["F-001", "F-002", "F-003"]
    assert all(d.get("reason") == "fallback" for d in llm["disagreements"])
