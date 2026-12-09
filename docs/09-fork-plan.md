# Fork plan: build Mansoub on top of WeatherFall

PM decision memo, 2026-12-08. It is based on reading the WeatherFall code (clone at `/tmp/weatherfall.WZqw/repo`). **WeatherFall has not been run yet.**

## Decision

**Hard-fork WeatherFall, then cut it down.** Keep the map, timeline, simulation engine and agent pattern. Delete the heavy infrastructure. Add the New Cairo drainage graph, Arabic RTL, and the report-triage and diagnosis agents.

Why fork instead of starting from scratch:
- About 40 hours remain. The fork already has a polished map, an event timeline, debate cards, a guided tour, PDF export, and an agent loop with a deterministic fallback. Building those from zero would eat about half the time.
- The license is MIT, so we may fork it as long as we keep the license and credit.

Originality risk and how we handle it:
- **Fork publicly on GitHub.** The repo will show "forked from".
- **Credit it openly** in both the README and the proposal: "Built on WeatherFall (MIT)".
- **Make the changes themselves the contribution:**
  - a real event
  - the drainage dependency graph
  - diagnosis of the root cause from Arabic reports
  - an evaluation on real resident reports

Hiding the source would be the real risk. Being open about it is safe.

**Confirmed 2026-12-08:** Abdullah checked with the organizers. Forking open-source code and AI-assisted (vibe) coding are both allowed.

## What we keep, change, or delete (from reading the code)

| Part | File | Decision | Note |
| --- | --- | --- | --- |
| Discrete-event simulation (heapq) | `backend/worker.py` | **Keep, re-skin** | "Battery deadline" becomes "minutes until a road is impassable or a basement floods". "Repair crew" becomes "suction truck / maintenance crew". |
| Run without Redis/Celery | `worker.py` `dispatch_simulation_task` | **Keep** | It already falls back to an in-process asyncio task when Redis is missing, so we drop Redis and Celery. |
| Node/Edge model | `backend/models.py` | **Keep** | `type` is a free string, not an enum, so we can add `lift_station`, `catchment`, `road` and `hospital` with no migration. |
| Agent committee + Groq | `backend/agent.py` | **Change** | It already calls an OpenAI-compatible `chat/completions` endpoint. Switch to Gemini by changing only the base URL and model ([Gemini OpenAI compat](https://ai.google.dev/gemini-api/docs/openai)). Keep Groq as a fallback. Reframe the agents as Triage, Diagnosis and Dispatch. |
| Knapsack fallback | `agent.py` | **Keep** | Use it as the deterministic dispatch optimizer for trucks. |
| Topology validator | `backend/validator.py` | **Change** | Its rules are hard-coded (health needs energy + water + comms). Replace them with drainage rules: every catchment needs a station, and every station needs an outfall. |
| Postgres (asyncpg) | `backend/database.py` | **Replace with SQLite** | The models already have `with_variant(JSON(), "sqlite")`, so only the URL helper needs a small change. |
| Miami seed | `seed_miami.py`, `seed_data.py` | **Delete** | Replace with a small New Cairo seed file in JSON. This also removes osmnx, geopandas and scipy. |
| Map and timeline UI | `frontend/app.js` (150 KB), `index.html`, `style.css` | **Keep, localize** | About 18 places hard-code Miami (`25.778, -80.205`). Re-center on New Cairo (~30.03, 31.47), set `dir="rtl"`, use an Arabic font, and write Arabic copy. |
| Admin console + JWT auth | `admin.*`, `login.*`, `auth.py` | **Delete for 10 Dec** | Judges don't need a login. Fewer screens means less risk. |
| Traefik prod compose | `docker-compose.prod.yml` | **Delete** | Replace it with one Dockerfile. |
| `scikit-learn` dependency | `requirements.txt` | **Delete** | It is never imported. |

## New things we add (our contribution)

1. **New Cairo drainage graph.** The City Center lift station and the 3 areas both news outlets confirm (AUC, south of the Academy, Public Prosecutor), plus the area each outlet names differently (المستثمرين in Masrawy, Air Force Hospital in Youm7). Add roads and a hospital as critical nodes. Every node is labelled **sourced** or **assumed**.
2. **Triage agent.** It turns an Egyptian Arabic report into a location (landmark → coordinates), a severity (tyre / door / seat) and a confidence score.
3. **Diagnosis agent.** It maps reports onto the graph and returns the hypothesis that one station explains them, with a confidence and its tool calls shown in the trace panel.
4. **Evaluation.** 40–80 real resident posts from 2 Dec, comparing the LLM with a regex baseline, plus a replay showing how fast the right station is found.
5. **Arabic RTL UI** and a 5-minute demo script.

## Stack

| Layer | Choice | Why |
| --- | --- | --- |
| Backend | FastAPI (from the fork) + SQLite + in-process asyncio | Already written; no infrastructure to run |
| LLM | Gemini Flash through the OpenAI-compatible endpoint, Groq as fallback, responses cached | Good Arabic, free tier, and a one-line switch in the existing code. Check the quota in hour 1. |
| Frontend | The fork's vanilla JS + Leaflet + CARTO tiles, with RTL | Rewriting it in React would cost a day for no gain |
| Hosting (demo link) | **1st:** a Docker container on Abdullah's personal VPS under `/opt/etc`, behind the existing Caddy (needs the `vps-access` approval gate). **2nd:** Render free tier (sleeps, slow cold start). | Hugging Face Docker Spaces now need a paid plan ([HF Spaces overview](https://huggingface.co/docs/hub/en/spaces-overview)) |
| Python | 3.12 via `uv` | The machine default is 3.15, and the dependencies may not have wheels for it |

## Two-day plan (build with AI coding agents)

**Day 1 (8–9 Dec): make it run and make it ours**
1. Fork, run it locally with SQLite and no Redis, and confirm the existing Miami demo works. **This is the go/no-go gate.** If it isn't running within 3 hours, start from scratch with a small FastAPI + Leaflet app and reuse only the ideas.
2. Strip auth, admin, Postgres, Traefik and the Miami seed.
3. Add the New Cairo seed, re-center the map, switch the UI to RTL Arabic, and switch the LLM to Gemini.
4. Deploy and get the demo link.

**Day 2 (9–10 Dec): build the hero, then submit**
1. Build the triage and diagnosis agents, and show the trace in the timeline.
2. Teammates collect and label the real reports (people work, not code). Then run the evaluation.
3. Record the video (5 minutes), write the proposal, and submit.

## What AI coding can and cannot do here

**Can do (~80% of the code):** stripping, re-skinning, the SQLite swap, the agents, the RTL UI, deployment scripts, and the evaluation harness.

**Cannot do (people):**
- The team, mentor and dean's letter
- Collecting and labelling the real Arabic reports
- Recording the video and making the presentation
- **Understanding the code well enough to answer the judges' questions at the 28 Dec final**
- Final review of every claim

## Risks

- **The fork doesn't run.** The 3-hour go/no-go gate handles this.
- **The originality question.** Handled with public credit and a clear list of what we changed; also ask the organizers.
- **The 150 KB `app.js` is hard to edit safely.** Make small, targeted changes and check the UI in a browser after each one.
- **LLM quota or outage during the demo.** Cache the responses and keep the deterministic fallback.

## Go/no-go result (2026-12-08): **GO**

We ran the fork locally (Python 3.12 venv via `uv`, a throwaway Postgres on :5433, no Redis) in under an hour.

**What worked:**
- `/`, `/api/v1/topology` and `/api/v1/topology/validate` all respond.
- The UI renders: Miami map, control panel, timeline and Intro.js tour.
- A simulation runs end-to-end through the in-process fallback worker: 7 events (1 `EPICENTER_IMPACT`, 3 `CRITICAL_BATTERY`, 3 `RECOVERY_COMPLETED`), and 6 of them carry an agent debate log.

**Bugs found, to fix first (all fixed by `clean-base`, verified 2026-12-09):**
1. ~~If `GROQ_API_KEY` is **missing**, the simulation fails with a 500 error.~~ Fixed: a missing key now takes the same deterministic fallback as a rejected key.
2. ~~Saving the trace to Postgres fails locally with "rejected SSL upgrade", because `prepare_asyncpg_url` forces SSL.~~ Fixed: SQLite is the default (no server, no SSL); Postgres honours the URL's `sslmode`.
3. ~~Rate limit: `/api/v1/simulate` allows 3 requests per minute.~~ Fixed: raised to 20/minute via `SIMULATE_RATE_LIMIT` for demo recording.

**Local run:**
```
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -r backend/requirements.txt
cd backend && GROQ_API_KEY=… ../.venv/bin/uvicorn main:app --port 8010
```
