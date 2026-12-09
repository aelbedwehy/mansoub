# Design: clean-base

## Context

These facts come from the bootstrap run on 2026-12-08 (`verification/evidence/2026-12-08-verify-skill-bootstrap/`):

- **Database URL.** `backend/database.py` always rewrites the URL for asyncpg and passes `ssl=require` unless the URL has `sslmode`. The default URL points at Postgres on `localhost:5433`.
- **Startup.** The `lifespan` hook in `backend/main.py` runs Postgres-only `ALTER TABLE … ADD COLUMN IF NOT EXISTS` statements inside `try/except: pass`. `models.py` already declares those columns, and the JSON columns already have SQLite variants (`JSONB().with_variant(JSON(), "sqlite")`).
- **Missing LLM key.** `backend/agent.py` raises `ValueError` when `GROQ_API_KEY` is missing in three places. Two of them (`determine_epicenter`, `evaluate_batch_failures`) raise *before* the `try` that already falls back on HTTP errors. That is why a missing key returns 500 while an invalid key falls back cleanly.
- **Default admin.** `ensure_default_admin` creates `admin` / `weatherfall` when `ADMIN_PASSWORD` is unset.
- **Rate limit.** `POST /api/v1/simulate` is hard-coded to `3/minute`.
- **Conventions.** The codebase logs with `print("[WARNING] …")`-style lines. We keep that convention rather than introducing `logging`.

## Goals / Non-Goals

**Goals:**
- Run with zero external services.
- Never crash on LLM unavailability.
- Expose no known credentials.
- Ship the smallest diff that achieves this.

**Non-Goals:**
- Changing the Postgres SSL default for hosted databases.
- Changing Celery/Redis code paths. The in-process fallback already exists.
- Removing the admin console or the auth routes.

## Decisions

1. **SQLite through `aiosqlite`, selected by the URL scheme.**
   - The default `DATABASE_URL` is `sqlite+aiosqlite:///<repo>/data/mansoub.db`. The path is resolved from the backend directory, not from the current working directory.
   - The asyncpg URL rewrite and the pool sizing apply only to `postgresql` URLs. SQLite gets `connect_args={"timeout": 30}`, because the in-process simulation writes traces while the API reads.
   - *Alternative:* keep Postgres and ship a compose file. Rejected: it needs Docker locally and an extra service on the host, which works against the hackathon timeline.
   - *Alternative:* drop Postgres entirely. Rejected: we would lose hosted-DB flexibility for no gain, since the branch is a few lines.

2. **Delete the legacy `ALTER TABLE` block. Do not port it.**
   - `create_all` builds the full schema on an empty DB.
   - Databases created by older upstream versions are not a concern for this fork, which has no deployed data.
   - Exceptions from `init_db` and `ensure_default_admin` are printed with the step name instead of being passed silently.

3. **Treat a missing key as an LLM failure at the existing fallback seam.**
   - In `determine_epicenter` and `evaluate_batch_failures`, a missing key goes down the same fallback path that HTTP errors already take, and prints one `[WARNING] … no GROQ_API_KEY, using deterministic fallback` line.
   - `_call_groq_json` keeps raising. Its callers already catch and fall back, as the 401 run showed.
   - *Alternative:* fake a key. Rejected because it is dishonest in the logs.

4. **Rate limit from the environment at import:** `SIMULATE_RATE_LIMIT = os.getenv("SIMULATE_RATE_LIMIT", "20/minute")`, passed to the existing `@limiter.limit`.

5. **Admin only when configured.** `ensure_default_admin` returns early, printing an info line, when `ADMIN_PASSWORD` is unset. The `ADMIN_USERNAME` default stays `admin`.

6. **Hide the sign-in entry in markup only.**
   - Remove the `Sign In` anchor and the admin link from `frontend/index.html`.
   - `app.js` already returns early when those elements are absent (`if (!userEl || !adminLink || !loginLink || !logoutBtn) return;`), so no JS logic changes.
   - Check the browser console for new errors.

7. **The verification skill uses an SQLite file per run** (`$RUN_DIR/mansoub.db`). This keeps runs isolated without starting Postgres. The Postgres path is then verified once, manually, with `sslmode=disable` (task 2.3).

## Risks / Trade-offs

- **[SQLite "database is locked"** during a concurrent trace write] → 30 s busy timeout. The simulation writes are few and short.
- **[Postgres-only SQL elsewhere]** → It exists only in `seed_miami.py` (a standalone script, not on the runtime path). Grep confirms there are no other `text()` DDL calls on the runtime path except `seed_data.py`, which the seed change replaces. Task 1.4 re-checks this.
- **[Removing the default admin** breaks the admin console for local devs] → Set `ADMIN_PASSWORD` in `.env`. This is documented in `.env.example`.
- **[Hidden link removal** leaves an empty header slot] → Screenshot check in task 4.2.

## Migration Plan

- No data migration.
- Existing Postgres users keep working by setting `DATABASE_URL`.
- Rollback is reverting the change commit.
