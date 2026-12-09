# Proposal: incident-diagnosis

## Why

This change is the project's thesis.

On 2 Dec 2026, four areas of New Cairo flooded at the same time. They were not four separate problems. They had one cause: a single blocked lift station (City Center), which was 1 of about 30 in the city.

Today the fork can simulate a failure that we already know about. It cannot work out *which* failure is happening from what residents report. This change adds the loop that does that: Egyptian-Arabic reports → triage → root-cause diagnosis → dispatch plan. It is the hero of the demo video and the core of the Agentic AI track entry.

## What Changes

- **Report triage.** One Arabic free-text report becomes:
  - a landmark,
  - a coordinate,
  - a severity class (`ankle` / `tire` / `knee` / `car_seat` / `unknown`),
  - and a confidence.

  There are two paths:
  - **LLM path:** an OpenAI-compatible model, configured by env.
  - **Deterministic path:** the gazetteer plus keyword rules. It always works, and it doubles as the regex baseline for evaluation.
- **Incident diagnosis.** An agent loop with tools works out whether the reports share a root cause:
  - `get_reports`
  - `catchment_of`
  - `station_status`
  - `stations_upstream_of`

  It returns a station hypothesis with confidence and evidence, plus a full tool-call trace. A deterministic rule gives the same answer when the LLM is unavailable. The LLM's answer is accepted only if it agrees with what the tools returned.
- **Response dispatch.** A deterministic plan:
  - one maintenance crew goes to the diagnosed station;
  - N suction trucks are spread across the flooded locations, by severity, report count and proximity to critical sites.

  The LLM may *explain* the plan. It never sets the numbers.
- **Replay of 2 Dec.** A recorded incident file and API endpoints that run the whole loop and return every step, with timestamps the UI can animate.
- **LLM gateway.** One small OpenAI-compatible client:
  - `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`;
  - a timeout;
  - a response cache on disk, so a recorded demo replays without network access.
- **Honesty.** Every response carries provenance (`sourced` / `derived` / `assumed` / `reconstructed`), so the UI can label it.

**Out of scope:**
- The map UI for this flow. That is change `ops-room-ui`.
- Generating the real New Cairo network. That is change `new-cairo-network`, and this change runs on its fixture until then.
- Road routing (we use straight-line distance with a stated detour factor).
- Photos, WhatsApp, and live social-media ingestion.
- The evaluation harness. That is change `report-eval`, which will reuse the deterministic triage as the baseline.
- Changing the existing cascade simulation or its Groq agents.

**Hackathon criteria served:**
- AI Methodology & Innovation: real tool-using diagnosis, not a scripted debate.
- Real-World Impact: it matches 2 Dec.
- Arabic AI: Egyptian-dialect input.

## Capabilities

### New Capabilities
- `report-triage`: turning one free-text citizen report into a located, severity-classed, confidence-scored observation, with an LLM path and a deterministic path.
- `incident-diagnosis`: inferring a shared root cause (a lift station) from a set of triaged reports, using tools over the drainage data, with a traceable reasoning record.
- `response-dispatch`: producing a deterministic crew and truck allocation for a diagnosis, plus an optional LLM explanation.

### Modified Capabilities
None.

## Impact

- **New package:** `backend/mansoub/`, containing `llm.py`, `geo.py`, `triage.py`, `diagnosis.py`, `dispatch.py` and `api.py`.
- **`backend/main.py`:** one `include_router` line.
- **New data:**
  - `data/incidents/2026-12-02.json` (reconstructed reports with sources);
  - `backend/tests/fixtures/new_cairo/` (a small network fixture following [docs/12-data-contract.md](../../../docs/12-data-contract.md));
  - `data/llm_cache/` (git-ignored except for `demo/`).
- **New env:**
  - `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`, `LLM_TIMEOUT_S`;
  - `MANSOUB_DATA_DIR` (default `data/new_cairo`, falls back to the fixture when that is missing);
  - `TRUCKS_AVAILABLE` (default 25, sourced: Youm7);
  - `LLM_CACHE_MODE` (`off` | `record` | `replay`).
- **New endpoints:**
  - `POST /api/v1/triage`
  - `POST /api/v1/incidents/replay`
  - `POST /api/v1/incidents/diagnose`
  - `GET /api/v1/network`
- **Dev dependency:** `pytest` (in `backend/requirements-dev.txt`). No new runtime dependency.
