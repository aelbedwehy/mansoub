---
name: verify-mansoub
description: Launch an isolated local instance of Mansoub (the WeatherFall fork, FastAPI + static Leaflet UI) and prove behavior the way a user does — load the map, validate the topology, run a cascade simulation, screenshot pages — with saved evidence. Use after any backend, frontend, seed, agent, or simulation change, and before completing an OpenSpec change.
---

# Verify Mansoub

Surface: a web UI served by FastAPI (`/`, `/admin`, `/login`) and its JSON API (`/api/v1/*`). The primary user path is the Command Center: map, then hazard settings, then **Start Simulation**, then the timeline. Everything below runs from the repo root. Scripts live in `.agents/skills/verify-mansoub/scripts/` (also reachable via `.claude/skills/verify-mansoub/`).

## Launch

```bash
RUN_DIR=$(.agents/skills/verify-mansoub/scripts/launch.sh | tail -1)
```

- Creates `/tmp/verify-mansoub.XXXX` with its own SQLite file (`$RUN_DIR/mansoub.db`) and starts uvicorn on `API_PORT` (default 8020). The port is refused if it is busy, so an instance the user is running stays untouched.
- **Ready means usable:** `/api/v1/topology` returns at least one node. The startup lifespan creates the tables; the Command Center falls back to the static graph on an empty database.
- **First run** creates `.venv` with Python 3.12 via `uv` if it is missing. The machine default is Python 3.15, which lacks wheels for some dependencies.
- **LLM:** `GROQ_API_KEY` is unset on purpose, so every agent takes its deterministic fallback and runs are reproducible. Set `LIVE_LLM=1` (with `GROQ_API_KEY` exported) before `launch.sh` to exercise the live LLM path.
- **Redis:** `REDIS_URL` points at a closed port, so simulations run in the in-process fallback worker. No Redis or Celery is needed.
- **Postgres:** set `DATABASE_URL` to a Postgres URL to exercise the hosted-DB path (an empty `DATABASE_URL` still falls back to the per-run SQLite file); local Postgres needs `?sslmode=disable`.

## Doctor (read-only, run first when anything looks off)

```bash
.agents/skills/verify-mansoub/scripts/doctor.sh "$RUN_DIR"
```

This checks that the API pid is alive, that the pid owns the port, the topology node and edge counts, and that the validator has 0 critical issues. It also warns when the DB logs SSL errors.

## Drive

| Action | Command |
| --- | --- |
| Run a simulation (real public API, polls until done) | `scripts/simulate.sh "$RUN_DIR" "$EVID" ['<payload json>']` |
| Screenshot a page | `scripts/screenshot.sh "$RUN_DIR" "$EVID" / home` (also `/admin`, `/login`; optional size `390,844` for mobile) |
| Raw API | `source "$RUN_DIR/env"; curl -s "$API/api/v1/topology"`, `/api/v1/topology/validate`, `/api/v1/nodes`, `/api/v1/edges`, `/api/v1/config/map` |

- **Simulate payload fields:** `disaster_type`, `magnitude` (`L1`–`L5`), `disaster_direction`, `emergency_budget`, `active_repair_crews`.
- **Rate limit:** `/api/v1/simulate` allows 20 requests per minute per IP by default (`SIMULATE_RATE_LIMIT`), so repeated runs in one session are fine.
- **Browser actions** (clicking Start Simulation, watching the timeline): use headless Chrome through a CDP script, or Obscura with `OBSCURA_ALLOW_PRIVATE_NETWORK=1`. Obscura refuses localhost by default.
- **Stable handles:** element ids in `frontend/index.html`. Prefer ids over coordinates.
- **Feature map:** see `features/README.md`. Cover every entry the change touches.

## Evidence

Write proofs to `verification/evidence/<YYYY-MM-DD>-<change-or-topic>/` in the repo. The folder is git-ignored and survives cleanup.

- Keep the request, the response JSON, the screenshots, and the relevant `api.log` excerpt.
- Prove the user path through the public API or UI, not internal setters.
- For a simulation, a proof shows the event sequence and the end state: `status: completed`, the event types, and debate logs present.
- Never claim a check that was not run. If a step is blocked, write the blocker into the evidence folder's `NOTES.md`.

```bash
EVID=verification/evidence/$(date +%F)-<topic>; mkdir -p "$EVID"
cp "$RUN_DIR/api.log" "$EVID/api.log"   # before cleanup
```

## Cleanup

```bash
.agents/skills/verify-mansoub/scripts/cleanup.sh "$RUN_DIR"
```

This kills only the pid launch.sh recorded and deletes the run dir. It refuses any path that is not `/tmp/verify-mansoub.*`. Evidence in `verification/evidence/` is kept.

## Gotchas

- **Seed:** the seed is still Miami (`backend/seed_data.py`). After the New Cairo seed lands, update the expected counts in `features/`.

## Maintenance

When routes, seed, or startup change, update this skill and `features/`. Use the `maintain-verification-skill` skill.
