# Tasks: incident-diagnosis

## 1. Foundations

- [x] 1.1 Add `backend/requirements-dev.txt` containing `pytest`, and install it into `.venv`. Create `backend/tests/` with a `conftest.py` that puts `backend/` on `sys.path`.
  - Verify: `.venv/bin/python -m pytest backend/tests -q` runs and collects 0 or more tests without errors.
- [x] 1.2 Create the fixture `backend/tests/fixtures/new_cairo/`, following design §7 and `docs/12-data-contract.md`: `stations.geojson`, `catchments.geojson`, `landmarks.json` and `manifest.json`.
  - Verify: a test loads all four files and asserts contract invariants 1–4.
- [x] 1.3 `backend/mansoub/data.py` and `geo.py`, as in design §1. Add tests for `point_in_polygon` (inside, outside, on a vertex) and `catchment_of` on each fixture landmark.
  - Verify: the tests pass.
- [x] 1.4 `backend/mansoub/arabic.py`, with tests from the report-triage normalisation scenario.
  - Verify: the tests pass.

## 2. Triage

- [x] 2.1 `triage_rules`, as in design §3. Write a hand-written table test over all 8 reports in `data/incidents/2026-12-02.json`, giving the expected `landmark_id` and `severity` for each.
  - Verify: the tests pass. R-004 gives null location and `unknown` severity, and R-006 (English) gives AUC and `tire`.
- [x] 2.2 `llm.py` gateway, as in design §2: env config, timeout, cache modes, and `LLMUnavailable`. Tests use `httpx.MockTransport` or monkeypatching, with no network.
  - Verify: `off`/`record`/`replay` behave as specified, a `replay` miss raises, and no test output contains the key.
- [x] 2.3 `triage()` with the LLM path, validation and fallback.
  - Verify: tests for valid LLM output, an unknown `landmark_id` (falls back to rules), and `LLMUnavailable` (falls back to rules).

## 3. Diagnosis

- [x] 3.1 `diagnose_rules`, as in design §4, with tests for the 3 incident-diagnosis scenarios: the 2 Dec pattern, scattered reports, and the insufficient case.
  - Verify: the tests pass.
- [x] 3.2 `diagnose_agent` tool loop: tool schemas, the 8-call cap, the timeout, and trace entries `{step, tool, args, result_summary, t_ms}`.
  - Verify: a test with a canned sequence (`get_reports` → `catchment_of`×3 → `station_status` → `submit_diagnosis`) gives `method: agent` and a 6-step trace.
- [x] 3.3 Guardrail, as in design §4.
  - Verify: a test where the agent submits `LS-EAST` for the 2 Dec reports gives `method: rules`, the City Center station, and a `guardrail` trace step.

## 4. Dispatch

- [x] 4.1 `plan()`, as in design §5.
  - Verify: tests for the 3 response-dispatch allocation scenarios (station fault plan, critical site first, reproducible), plus the truck cap when there are more locations than trucks (`TRUCKS_AVAILABLE=2` with 3 locations).
- [x] 4.2 `explain()` with the number check, and the Arabic template.
  - Verify: an LLM explanation containing "40" is replaced by the template, and one that uses only plan numbers is kept.

## 5. API

- [x] 5.1 `backend/mansoub/api.py` router with the 4 endpoints and their rate limits (design §6), wired into `main.py` with one `include_router` line. Limiter approach: `api.py` reuses the shared `main.limiter` (same `get_real_client_ip` key function); no second `Limiter` instance. The router import sits after the limiter definition in `main.py` so the circular reference always resolves.
  - Verify: tests using FastAPI `TestClient` cover:
    - `POST /api/v1/triage` with the AUC text;
    - 422 for empty text;
    - 422 for `{"incident": "../x"}`;
    - 404 for `2020-01-01`;
    - a replay of `2026-12-02` giving `station_fault` at the City Center station, with no LLM key.
- [x] 5.2 `.env.example` gains `LLM_BASE_URL`, `LLM_API_KEY=`, `LLM_MODEL=`, `LLM_TIMEOUT_S=20`, `LLM_CACHE_MODE=off`, `TRUCKS_AVAILABLE=25` and `MANSOUB_DATA_DIR=`, each with a one-line comment. `.gitignore` gains `data/llm_cache/*` and `!data/llm_cache/demo/`.
  - Verify: `git check-ignore data/llm_cache/x.json` matches, and `git check-ignore data/llm_cache/demo/x.json` does not.

## 6. Integration check (verify-mansoub)

- [x] 6.1 Launch the app with the verify-mansoub flow, with no LLM env vars, and run:
  - `curl -s -X POST :8020/api/v1/incidents/replay -d '{"incident":"2026-12-02"}' -H 'content-type: application/json'`
  - `curl` triage with the text `المية لحد الكاوتش قدام الأمريكية`
  - `GET /api/v1/network`
  - then cleanup.

  Evidence goes in `verification/evidence/<date>-incident-diagnosis/`:
  - `replay.json`, showing `station_fault`, the City Center station, and `method: rules`
  - `triage.json`
  - `network.json`
  - `api.log`, containing the fixture warning and no tracebacks
  - `NOTES.md`, listing each command and its result
- [x] 6.2 Quality gates:
  - `.venv/bin/python -m pytest backend/tests -q` passes;
  - `uvx ruff@0.17.6 check backend/mansoub backend/tests` gives 0 findings;
  - `.venv/bin/python -m compileall -q backend` passes;
  - `npm run lint` passes.

## Workflow follow-up

- Review by Gemini 4 Neon (separate T3 thread), fixes by the implementer, then a final review by Claude and a local commit.
- Recording a live-LLM demo cache (`LLM_CACHE_MODE=record`) waits for the API key. That is a separate step, after this change.
