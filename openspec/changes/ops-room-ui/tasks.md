# Tasks: ops-room-ui

## 1. Page skeleton

- [x] 1.1 Routing: `GET /` serves `frontend/ops.html`, and new `GET /cascade` serves `index.html`. Fix the old page's self-links (design §2).
  - Verify: `curl -s :8020/ | rg 'dir="rtl"'` matches, and `curl -s :8020/cascade | rg WeatherFall` matches.
- [x] 1.2 `ops.html` and `ops.css`: tokens, font, grid layout, header, three panel sections, and legend (design §3). No JS behaviour yet.
  - Verify: a screenshot at 1440×900 shows the layout in RTL with no overflow, and `npm run lint` passes.

## 2. Map and network

- [x] 2.1 `ops.js`: fetch `/api/v1/network` and draw the catchments, pipes (if present), stations and landmarks, with popups and provenance chips. Build all text with `textContent` only.
  - Verify: a screenshot shows the layers, and clicking a station opens a popup with chips (check in headless Chrome via `?debug=station` or manually, and record which in NOTES).

## 3. Replay

- [x] 3.1 Replay button and clock (design §4): feed items, pins by severity colour, catchment highlight, station fault state, trace reveal, and the plan panel with truck badges. Restartable. `?autoplay=1` sets `body.dataset.replayDone`.
  - Verify: `screenshot.sh '/?autoplay=1'` shows the City Center station in the fault state and the plan panel filled. Two replays in a row leave no duplicate pins.
- [x] 3.2 Reduced motion and keyboard: no transitions under `prefers-reduced-motion`, visible focus rings, and every control reachable by Tab.
  - Verify: Chrome run with `--force-prefers-reduced-motion` has the same end state. List the Tab order in NOTES.

## 4. Live entry

- [x] 4.1 Input → triage → pin → re-diagnose (design §5), with an inline Arabic error on failure.
  - Verify: submitting the AUC text via the UI (headless: a small `ops.js` test hook `window.__mansoub.submit(text)` is OK) adds a pin and updates the diagnosis. Stopping the API leads to the error message.

## 5. Integration check (verify-mansoub)

- [x] 5.1 Run the verify-mansoub flow with no LLM env vars. Evidence goes in `verification/evidence/<date>-ops-room-ui/`:
  - `ops-initial-1440.png`
  - `ops-replay-1440.png` (the end state)
  - `ops-replay-768.png`
  - `cascade.png` (the old page still loads)
  - a console log showing 0 errors
  - `NOTES.md`
- [x] 5.2 Quality gates: `npm run lint` passes; `uvx ruff@0.17.6 check` on `backend/main.py` adds no new findings; `.venv/bin/python -m compileall -q backend` passes.

## Workflow follow-up

- Run `better-interface` on the screenshots, then the Neon review, the fixes, and Claude's final review before the commit.
