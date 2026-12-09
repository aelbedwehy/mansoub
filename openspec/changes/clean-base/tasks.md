# Tasks: clean-base

## 1. Runtime: SQLite default and honest startup

- [x] 1.1 Pin Python with `.python-version` (`3.12`); in `backend/requirements.txt` add `aiosqlite` and remove unused `scikit-learn`. Verify: `uv pip install -r backend/requirements.txt` succeeds and `rg -n "sklearn" backend` finds nothing.
- [x] 1.2 In `backend/database.py`, select the driver by URL scheme. The default is `sqlite+aiosqlite` at `<repo>/data/mansoub.db` with a 30 s timeout. Postgres keeps the asyncpg rewrite and pool settings. Add `data/*.db` to `.gitignore`. Verify: the API starts with no env vars, and `git status` does not list the db file.
- [x] 1.3 In `backend/main.py` `lifespan`, delete the `ALTER TABLE` block and print step-named errors instead of `pass`. Verify: start on an empty data dir and see no swallowed errors; a deliberately unwritable data path prints an error naming the step.
- [x] 1.4 Re-grep runtime code for Postgres-only SQL (`ADD COLUMN IF NOT EXISTS`, `JSONB` DDL, `TRUNCATE`) outside `seed_miami.py` and `seed_data.py`. Verify: an empty grep result is recorded in the change notes.

## 2. Simulation never crashes on the LLM

- [x] 2.1 In `backend/agent.py`, route a missing `GROQ_API_KEY` in `determine_epicenter` and `evaluate_batch_failures` to their existing fallback with one warning line. Verify: a simulation with the key unset completes (`status: completed`, events present, debate logs present).
- [x] 2.2 Make the simulate rate limit come from `SIMULATE_RATE_LIMIT` (default `20/minute`). Verify: 5 posts within a minute are accepted with defaults; with `2/minute`, the 3rd post gets 429.
- [x] 2.3 Verify Postgres still works: run with a local Postgres `DATABASE_URL=…?sslmode=disable`, complete one simulation, and see no `rejected SSL upgrade` in the log.

## 3. Operator access

- [x] 3.1 `ensure_default_admin` creates an admin only when `ADMIN_PASSWORD` is set; add `ADMIN_PASSWORD=` with a comment to `.env.example`. Verify: on an empty DB without the var, `POST /api/v1/auth/login` with `admin`/`weatherfall` returns 401; with the var set, login succeeds.
- [x] 3.2 Verify anonymous `POST /api/v1/nodes` returns 401 or 403 and creates no node (count unchanged via `GET /api/v1/topology`).

## 4. UI: no sign-in entry

- [x] 4.1 Remove the Sign In anchor and the admin link from `frontend/index.html`. Verify: `rg -n 'href="/login"|href="/admin"' frontend/index.html` returns nothing; `npm run lint` passes.
- [x] 4.2 Open `/` in a browser. Verify: no sign-in or admin link is visible, the header has no broken gap, and the console has no new errors (screenshot saved as evidence).

## 5. Verification skill and docs

- [x] 5.1 Update `verify-mansoub` (launch.sh and SKILL.md) to use a per-run SQLite file instead of Postgres and to drop the invalid-key workaround. Update the `features/simulation.md` and `features/admin-auth.md` expectations. Verify: launch → doctor → cleanup runs clean twice in a row.
- [x] 5.2 Update `docs/09-fork-plan.md` "Bugs found" to mark them fixed by `clean-base`. Update `README.md` with a 3-line local run section (`uv venv`, install, `uvicorn`). Verify: following the README on a fresh shell starts the app.

## 6. Integration check

- [x] 6.1 Run the full `verify-mansoub` flow with **no** env vars: launch, doctor, `simulate.sh`, `screenshot.sh /`, anonymous `POST /api/v1/nodes`, then cleanup. Expected evidence in `verification/evidence/<date>-clean-base/`:
  - `simulate-result.json` with `status: completed`
  - `home.png` with no sign-in link
  - `api.log` with the fallback warning and no tracebacks
  - `NOTES.md` listing every command and its result
- [x] 6.2 Quality gates: `npm run lint` passes; `uvx ruff@0.17.6 check` on touched `.py` files adds no findings over the baseline; `.venv/bin/python -m compileall -q backend` passes.

## Workflow follow-up

- `deslop` on the change diff, then `/thermo-nuclear-code-quality-review` in a fresh subagent with this change's artifacts and the diff.
- `openspec-verify-change clean-base`, then `openspec-archive-change clean-base` after evidence is complete.
