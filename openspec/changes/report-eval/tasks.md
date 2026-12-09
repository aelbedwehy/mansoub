# Tasks: report-eval

## 1. Harness

- [ ] 1.1 `backend/mansoub/eval.py`: the CSV loader, the gold-label rule, the personal-data guard, and the metrics (design §1 and §3). Write `backend/tests/test_eval.py` with a 4-row fixture whose metrics are computed by hand in comments.
  - Verify: `pytest backend/tests/test_eval.py -q` passes.
- [ ] 1.2 The CLI entry and the atomic write of `results/<ts>.json` and `latest.json`. The LLM section follows design §2.
  - Verify: running it on the 4-row fixture with no LLM writes `latest.json` with `llm.status = not_configured`, and the file contains no post text.
- [ ] 1.3 An alias-leak check: a test asserting that no alias in `landmarks.json` is an exact substring that appears only in `posts.csv` and in no landmark name. Skip it when `posts.csv` is absent.
  - Verify: the test passes or skips.

## 2. Endpoint and card

- [ ] 2.1 `GET /api/v1/eval/latest` in `api.py`, at 60/minute, with a 404 when the file is missing. Add a `TestClient` test.
  - Verify: the test passes.
- [ ] 2.2 The ops-room card (design §4), with the empty, insufficient and normal states.
  - Verify: one screenshot of each state, made by swapping a temporary `latest.json`. Restore it afterwards.

## 3. Docs and integration

- [ ] 3.1 `docs/13-eval-method.md`: one page covering the data, the labelling, the metrics and the limitations.
- [ ] 3.2 verify-mansoub run. Evidence goes in `verification/evidence/<date>-report-eval/`: `latest.json` (fixture or real), a screenshot of the card, and `NOTES.md`.
- [ ] 3.3 Quality gates: pytest, ruff on `backend/mansoub`, compileall, and `npm run lint`.
