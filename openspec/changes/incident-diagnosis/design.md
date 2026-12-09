# Design: incident-diagnosis

## Context

- **Shared data shape:** [docs/12-data-contract.md](../../../docs/12-data-contract.md) is the shape shared with `new-cairo-network`. This change must work on the small fixture before the real generator output exists.
- **Demo data:** `data/incidents/2026-12-02.json` already exists. It holds 8 reconstructed reports with sources. Do not edit its texts. If a test needs other texts, put them in a test fixture.
- **Backend conventions:**
  - Imports use the dual pattern (`try: from .x import …` / `except ImportError: from x import …`), because the app runs both as the `backend.main` package and from inside `backend/`.
  - Logging uses `print("[WARNING] …")` / `print("[INFO] …")` lines.
  - Rate limits use the existing `limiter` in `main.py`.
  - `httpx` is already a dependency. There is no OpenAI SDK, and we will not add one.
- **Existing Groq agents:** `agent.py` stays untouched. This change does not reuse it, because its prompts are built for Miami and the cascade debate.

## Goals / Non-Goals

**Goals:**
- Run the 2 Dec loop end to end: reports → triage → diagnosis → dispatch, with a trace that makes sense to a judge.
- The loop works with no LLM, with a live LLM, and from a recorded cache.
- An LLM output is accepted only when it agrees with what the tools returned. The deterministic rules always decide what goes into the output.

**Non-Goals:**
- UI. This change only provides the API.
- Road routing.
- Multi-incident clustering in time. One incident equals one batch of reports.
- Streaming responses. The UI animates the replay using `t_offset_min` and the `t_ms` value of each trace step.

## Decisions

### 1. Package layout
New package `backend/mansoub/`:

| Module | Responsibility |
| --- | --- |
| `data.py` | Load `stations`, `catchments`, `landmarks` and incidents once (`functools.lru_cache`). Pick `MANSOUB_DATA_DIR`, else the fixture with one warning. Validate the contract invariants 1–3 at load time and log violations. |
| `geo.py` | `haversine_m`, `point_in_polygon` (ray casting, with holes ignored), `catchment_of(lat, lon)`, `downstream_chain(station_id)`. Pure Python, with no shapely or geopandas, so this code does not depend on the Miami geo stack that is due to be removed. |
| `arabic.py` | `normalize(text)`: alef/taa/yaa folding, tatweel and diacritics stripped, lowercased Latin, collapsed spaces. |
| `triage.py` | `triage_rules(text)` and `triage(text)`, where `triage` tries the LLM and then falls back to the rules. |
| `llm.py` | `chat(messages, tools=None, json_mode=False)`. Uses `httpx` against `{LLM_BASE_URL}/chat/completions`, with a timeout and the cache. |
| `diagnosis.py` | `diagnose_rules(triaged)`, `diagnose_agent(triaged)`, and the guardrail. |
| `dispatch.py` | `plan(diagnosis, triaged)` and `explain(plan)`. |
| `api.py` | `APIRouter` for the four endpoints, plus pydantic models. |

`main.py` gets one `app.include_router(mansoub_router)`, placed next to the other routes, plus the limiter decorators inside `api.py`, which imports `limiter` from `main`. **Avoid circular imports:** `api.py` defines the router without importing `main`. Rate limits are applied in `main.py` by wrapping the router routes, or, simpler, `api.py` creates its own `Limiter` with the same `get_real_client_ip` key function, moved to a tiny shared module only if needed. Choose the simplest option that works, and record which one in the task notes.

### 2. LLM gateway (`llm.py`)
- **Configuration:**
  - The LLM is configured only when both `LLM_API_KEY` and `LLM_MODEL` are set.
  - `LLM_BASE_URL` defaults to `https://generativelanguage.googleapis.com/v1beta/openai`, Gemini's OpenAI-compatible endpoint.
  - `LLM_TIMEOUT_S` defaults to 20.
- **Request:** `POST {base}/chat/completions` with `model`, `messages`, and optionally `tools` with `tool_choice: "auto"`, or `response_format: {"type":"json_object"}`.
- **Errors:** any non-200 response, timeout, or invalid JSON raises `LLMUnavailable`. Callers catch it and fall back.
- **Cache:**
  - The key is `sha256(json.dumps({model, messages, tools}, sort_keys=True, ensure_ascii=False))`.
  - `LLM_CACHE_MODE=record` writes `data/llm_cache/<key>.json`.
  - `replay` reads from the cache and never calls the network. A cache miss in `replay` raises `LLMUnavailable`.
  - `off` is the default.
  - `data/llm_cache/` is git-ignored except `data/llm_cache/demo/`. The recorded demo run is copied there deliberately.
- **Secrets:** the API key is never logged. Log only the model, latency and status code.

### 3. Triage
- **Rules:**
  1. Normalise the text.
  2. Find the **longest** normalised alias from `landmarks.json` that appears in it.
  3. Match severity keywords in this order, highest first:

     | Severity | Keywords |
     | --- | --- |
     | `car_seat` | `الكراسي`, `الكرسي`, `جوه العربيه`, `داخله العربيات`, `seats` |
     | `knee` | `الركبه`, `ركبه`, `knee` |
     | `tire` | `الكاوتش`, `العجل`, `الكوتش`, `tire`, `tires`, `wheels` |
     | `ankle` | `الكعب`, `الشبشب`, `ankle` |

     Anything else is `unknown`.
  4. Set confidence:
     - landmark and severity: 0.8
     - landmark only: 0.6
     - severity only: 0.3
     - neither: 0.1
- **LLM path:**
  - One JSON-mode call.
  - The system prompt lists the landmark ids, their Arabic names and the severity enum, and asks for `{landmark_id, severity, confidence, rationale}`.
  - The answer is validated: `landmark_id` must be in the gazetteer or null, `severity` must be in the enum, and `confidence` must be a float in [0, 1].
  - If validation fails, the rules result is used.
- **Coordinates:** `lat`/`lon` come from the landmark, never from the LLM. `catchment_id = catchment_of(lat, lon)`.

### 4. Diagnosis
- **Rules (`diagnose_rules`):**
  - Group the located reports by `station_id` of their catchment.
  - Let the top station have `n` reports from `k` distinct landmarks, and let `share = n / located_count`.
  - Decide the hypothesis:
    - `station_fault` if `n >= 3`, `k >= 2` and `share >= 0.6`;
    - otherwise `local_blockage` if `located_count >= 2`;
    - otherwise `insufficient_evidence`.
  - Confidence for `station_fault` is `min(0.95, 0.5 + 0.5 * share * min(1, k / 3))`. Other hypotheses use 0.4 / 0.2.
  - The trace lists synthetic steps: `catchment_of` for each report, then `station_status` for the top station.
- **Agent (`diagnose_agent`):**
  - The system prompt is in English and asks for an Arabic `summary_ar`.
  - Tools as OpenAI function schemas:

    | Tool | Arguments | Returns |
    | --- | --- | --- |
    | `get_reports` | none | The triaged list, with ids, landmarks and severity. **No coordinates are given to the model.** |
    | `catchment_of` | `report_id` | Catchment id, station id, provenance |
    | `station_status` | `station_id` | Name, kind, pumps, downstream id, provenance. Status is always `unknown — no telemetry`. We do not fake SCADA. |
    | `stations_upstream_of` | `station_id` | Upstream station ids |
    | `submit_diagnosis` | `{hypothesis, station_id, confidence, summary_ar}` | — |

  - The loop is capped at 12 inspection tool calls (`submit_diagnosis` does not count) and `LLM_TIMEOUT_S` overall; the reports are given in the first user message, so `get_reports` is optional.
- **Guardrail:**
  - Compute `diagnose_rules` on the same triaged input.
  - Accept the agent's answer if its hypothesis and station match the rules.
  - Also accept it if the agent says `local_blockage` and the rules say `local_blockage`.
  - Otherwise return the rules result, with `method: rules` and a trace step `{tool: "guardrail", result_summary: "rejected <station> because …"}`.
  - Confidence returned is `min(agent, rules)`, so the agent can never inflate it.

### 5. Dispatch
- **Severity rank:** `ankle` 1, `tire` 2, `knee` 3, `car_seat` 4, `unknown` 1.
- **Location:** one location per distinct landmark among the located reports.
- **Priority score:** `priority_score = 2 * max_severity_rank + report_count + (3 if any critical landmark within 1000 m else 0)`.
- **Truck allocation:**
  - Every location first gets 1 truck, in descending priority order, until trucks run out.
  - Remaining trucks are split in proportion to `priority_score`, using the largest-remainder method.
  - Ties are broken by `location_id`.
  - With the default 25 trucks there are no ties to worry about, but the code handles them.
- **`assumptions`:** lists the severity ranks, the formula weights, the 1000 m radius and `TRUCKS_AVAILABLE`, with the source of each (`assumed`, or `sourced: Youm7` for 25).
- **`explain`:**
  - If the LLM is configured, ask for at most 600 Arabic characters explaining the plan, with the plan JSON as input.
  - Extract every digit sequence from the explanation, after converting Arabic-Indic digits.
  - If any number is not in the plan's numbers, use the template instead. The template is an f-string in Arabic.

### 6. API

| Endpoint | Limit | Request | Response |
| --- | --- | --- | --- |
| `POST /api/v1/triage` | 30/minute | `{text}`, 1–1000 chars | The triage object |
| `POST /api/v1/incidents/diagnose` | 10/minute | `{reports: [{id?, text}]}`, 1–50 items | `{triaged, diagnosis, plan}` |
| `POST /api/v1/incidents/replay` | 10/minute | `{incident}` matching `^\d{4}-\d{2}-\d{2}$` | `{incident, reports: [...with triage], diagnosis, plan}` |
| `GET /api/v1/network` | 60/minute | — | `{stations, catchments, landmarks}` as GeoJSON/JSON with provenance |

For `replay`, a nonexistent file returns 404.

No auth is required. These are public demo endpoints with no writes.

### 7. Fixture
`backend/tests/fixtures/new_cairo/` contains:
- 3 lift stations (`LS-CITY-CENTER`, `LS-NORTH`, `LS-EAST`) and 1 treatment plant;
- 4 rectangular catchments, two of which drain to City Center;
- 6 landmarks: AUC, south of the Police Academy, Public Prosecutor, El-Mostathmerin, Air Force Hospital (`critical: true`), and one far landmark in an `LS-EAST` catchment.

Coordinates are approximate and **fixture-only**. Every record carries `provenance: assumed` and `source: "test fixture"`. Approximate anchors to use:

| Landmark | Lat, Lon |
| --- | --- |
| AUC | 30.0197, 31.5000 |
| Police Academy south | 30.0060, 31.4300 |
| Public Prosecutor | 30.0130, 31.4370 |
| Air Force Hospital | 30.0300, 31.4650 |
| El-Mostathmerin | 30.0230, 31.4300 |

Draw the rectangles so that AUC, Police Academy south and Public Prosecutor fall in City Center catchments. That is the calibration rule in the contract.

### 8. Tests
- **Location and runner:** `backend/tests/`, with `pytest` from `backend/requirements-dev.txt`.
- **No network:** tests never call the network. LLM tests use `monkeypatch` on `llm.chat` to return a canned tool-call sequence.
- **Required tests:**
  - Arabic normalisation.
  - Every report in the 2 Dec file triages to the expected landmark and severity with the rules. **The expected values in the test are written by hand, not computed.**
  - The diagnosis rule: the 2 Dec pattern, scattered reports, and the insufficient case.
  - The guardrail rejects a contradicting agent answer.
  - Dispatch is reproducible, respects the truck cap, and puts critical sites first.
  - API: 422 for empty text, 422 for `../x`, 404 for an unknown date.

## Risks / Trade-offs

- **[Gemini's OpenAI-compatible tool calling differs in small ways]:** the gateway sends standard `tools`. If tool calls fail, the agent path returns `LLMUnavailable` and rules take over. This is logged once per request.
- **[Circular import from the limiter]:** handled as described in Decision 1.
- **[The fixture shapes the results]:** the fixture only stands in for the real network. Results on the real network are re-checked in `new-cairo-network`'s integration task.
- **[A judge asks "is the agent just echoing the rule?"]:** the trace shows the agent's own tool calls, and the guardrail is a feature to present: "the LLM proposes, the evidence disposes."

## Migration Plan

Additive only. Rollback is removing the `include_router` line.

## Revision (2026-12-09): diagnosis over downstream chains, which overrides §4 "Rules"

The research shows the confirmed flood areas span 9–10 km, and each neighbourhood likely has its own station. The rule therefore attributes each located report to **every lift station on its drainage chain**: its catchment's station, followed by that station's `downstream_id` chain, excluding treatment plants.

- **Choosing the station:** a station qualifies when `n >= 3`, `k >= 2` and `share >= 0.6`, computed over the reports that drain through it. Among the qualifying stations, pick the **most upstream** one: no other qualifying station is upstream of it. Ties are broken by station id.
- **Confidence:** the formula stays the same, using that station's `n`, `k` and `share`.
- **Trace:** for each report, show `catchment_of`, then `stations_upstream_of` / the chain walk for the chosen station.
- **The agent guardrail:** it compares the agent's answer with this rule.
- **Tests:**
  - a fixture variant where the three landmarks sit in 2 catchments, `LS-A` and `LS-CITY-CENTER`, with `LS-A.downstream_id = LS-CITY-CENTER`, gives a `LS-CITY-CENTER` fault;
  - the scattered case, where all stations drain straight to `TP-MAIN`, gives no fault;
  - with a chain `LS-A → LS-B → TP` and all reports in `LS-A`, the result is `LS-A`, not `LS-B`.
