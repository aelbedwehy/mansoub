# Proposal: clean-base

## Why

Today the fork only runs locally with a hand-made Postgres, an explicit `sslmode=disable`, and an LLM key that is set but invalid. Every New Cairo change after this one, the demo video, and the hosted demo link need an app that starts with zero external services and never crashes when the LLM is unavailable. We verified this on 2026-12-08: a missing `GROQ_API_KEY` returns HTTP 500, and local Postgres fails unless SSL is disabled.

## What Changes

- **Default database becomes a local SQLite file.** Postgres still works when `DATABASE_URL` is set, and SSL is forced only when the URL asks for it.
- **Startup stops silently swallowing errors.** The legacy `ALTER TABLE … ADD COLUMN IF NOT EXISTS` statements are removed: the models already define those columns, and SQLite rejects the syntax. Startup failures are logged.
- **A missing LLM key takes the same deterministic fallback as a failing key.** It no longer crashes the simulation.
- **The simulation rate limit is configurable.** The default allows demo recording (`SIMULATE_RATE_LIMIT`, default `20/minute`).
- **No default admin with a known password.** An admin account is only created when `ADMIN_PASSWORD` is set. **BREAKING** for anyone relying on `admin`/`weatherfall`.
- **The Command Center no longer shows the Sign In entry.** The routes remain, and the admin APIs stay protected.
- **Python is pinned to 3.12** (`.python-version`). The unused `scikit-learn` dependency is dropped, and `aiosqlite` is added.
- **`verify-mansoub` launches with SQLite** and drops its Postgres bootstrap.

**Out of scope:**
- The Miami seed and its geo dependencies (osmnx, geopandas, scipy). The New Cairo seed change handles them.
- Arabic RTL.
- Switching the LLM to Gemini.
- Docker, compose, and deployment.
- Removing the admin console code.

**Hackathon criterion served:** Technical Excellence (20%). It gives a reliable, reproducible demo with no external services and an honest fallback, and it is the base for every later criterion.

## Capabilities

### New Capabilities
- `runtime-environment`: how the app starts and stores data locally, and which external services are optional.
- `cascade-simulation`: running a cascade simulation through the public API, including behavior when the LLM is unavailable and the request rate limit.
- `operator-access`: who can see and use operator and admin functions, and how admin accounts come to exist.

### Modified Capabilities
None. There are no existing specs.

## Impact

- **Code:** `backend/database.py`, `backend/main.py` (lifespan, default admin, rate limit), `backend/agent.py` (key handling in three places), `backend/requirements.txt`, `frontend/index.html` and `frontend/app.js` (sign-in entry).
- **Also:** `.gitignore` (`data/*.db`), `.python-version`, and the `verify-mansoub` scripts, SKILL.md and feature docs.
- **Environment variables:** `DATABASE_URL` (now optional), `SIMULATE_RATE_LIMIT` (new), `ADMIN_PASSWORD` (now required for an admin to exist).
- **No API shape changes.**
