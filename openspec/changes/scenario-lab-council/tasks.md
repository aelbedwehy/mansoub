# Tasks

Three work packages run in parallel on separate branches. Contracts between them are design sections 1.3 and 2.5; do not change them without updating the design.

## A. Backend: engine + council + API (branch `feat/lab-backend`)

- [x] A1 `backend/mansoub/scenario.py`: input models + validation (1.1), `simulate()`, `sensitivity()`, presets (1.4).
- [x] A2 `backend/tests/test_scenario.py`: every scenario in `specs/scenario-lab/spec.md` (engine parts), determinism, monotonicity, validation errors. Run against the fixture network and against `MANSOUB_DATA_DIR=data/new_cairo`.
- [x] A3 `backend/mansoub/llm.py`: add `chat_with(...)` (2.4). `chat()` and its cache keys unchanged; prove it with a test that the key of a fixed call is unchanged.
- [x] A4 `backend/mansoub/council.py`: agents, protocol, tools, number guard, scripted turns, llm turns with per-turn fallback; a generator that yields events.
- [x] A5 `backend/tests/test_council.py`: scripted session reaches consensus on `dec2-replay`; consensus equals engine; bounds; number guard; llm mode with a mocked `chat_with` (success, one HTTP 500, invalid JSON).
- [x] A6 `backend/mansoub/lab_api.py`: `/api/v1/lab/presets`, `/api/v1/lab/simulate`, `/api/v1/lab/council` (NDJSON `StreamingResponse`), shared `main.limiter`; register in `backend/main.py`. API tests.
- [x] A7 `.env.example`: `COUNCIL_API_KEY`, `COUNCIL_BASE_URL`, `COUNCIL_MODELS`, `COUNCIL_PACE_MS`, `COUNCIL_TIMEOUT_S` with comments; no values.

## B. Frontend: Scenario Lab (branch `feat/lab-frontend`)

- [x] B1 `GET /lab` route in `backend/main.py` serving `frontend/lab.html`.
- [x] B2 `frontend/lab.html|css|js`: layout, hazard builder with Leaflet.draw, hazard cards, presets, Simulate, results painting, legend, results drawer (3).
- [x] B3 Council group chat: stream reader, avatars, model chips, typing dots, message animation, tool chips, proposal cards, votes, unverified chip, phase stepper, consensus card, map pulses (3).
- [x] B4 Responsive (< 900 px tabs), keyboard, focus, reduced motion, WCAG AA contrast.
- [x] B5 Evidence: screenshots at 1440 and 390 px of a finished council session in `verification/evidence/2026-12-10-scenario-lab/`.

## C. English UI (branch `feat/english-ui`)

- [x] C1 `frontend/ops.*` → English LTR (4); severity and provenance labels; Arabic report spans; collapsed Arabic summary.
- [x] C2 `frontend/resilyx.*` → English LTR.
- [x] C3 Shared top nav on `/flood-ops`, `/resilyx` (and the lab uses the same markup and classes).
- [x] C4 `dispatch.explain_en`, diagnosis `summary_en`, `explanation_en` in replay/diagnose responses; tests. No prompt changes; the demo replay test must still hit the cache.
- [x] C5 Update `openspec/specs/ops-room` scenarios' wording where needed and `docs/14-demo-video-script.md` UI labels.

## D. Integration (Claude)

- [ ] D1 Merge A, then B and C; resolve `main.py` conflicts.
- [ ] D2 Full checks: pytest (fixture + real network), ruff, oxlint, openspec validate, gitleaks.
- [ ] D3 Live run with OpenCode Go models; record one council session for replay on `dec2-replay`.
- [ ] D4 Independent review (new Neon account), fix, decision-log entries, handoff doc update.
