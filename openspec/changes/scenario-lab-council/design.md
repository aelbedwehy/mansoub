# Design: Scenario Lab, agent council, English UI

## 1. Scenario engine (`backend/mansoub/scenario.py`)

Pure, deterministic, no I/O beyond the cached network loaders in `data.py`. Uses `shapely` (already installed through geopandas).

### 1.1 Input

```json
{
  "name": "optional string ≤ 80",
  "hazards": [
    {"id": "R1", "type": "rain",
     "shape": {"kind": "circle", "lat": 30.03, "lon": 31.47, "radius_m": 1500},
     "intensity_mm_h": 35, "duration_min": 60},
    {"id": "R2", "type": "rain",
     "shape": {"kind": "polygon", "ring": [[31.46, 30.02], [31.48, 30.02], [31.48, 30.04]]},
     "intensity_mm_h": 12, "duration_min": 90},
    {"id": "F1", "type": "station_fault", "station_id": "LS-CITY-CENTER", "capacity_pct": 40},
    {"id": "P1", "type": "power_outage",
     "shape": {"kind": "circle", "lat": 30.0, "lon": 31.5, "radius_m": 2000},
     "duration_min": 120, "backup_pct": 0}
  ],
  "params": {"runoff_c": 0.5, "base_flow_fraction": 0.4, "ponding_fraction": 0.03}
}
```

Validation (pydantic, reject with 422):
- 1–12 hazards; ids unique, `^[A-Za-z0-9_-]{1,16}$`.
- Circle radius 50–10000 m. Polygon ring 3–200 points, `[lon, lat]`, not self-intersecting (`shapely.is_valid`).
- Every coordinate inside the network bbox expanded by 0.05°.
- `intensity_mm_h` 0.5–200, `duration_min` 5–720, `capacity_pct` 0–100, `backup_pct` 0–100, `station_id` must exist.
- `params` optional; `runoff_c` 0.1–0.95, `base_flow_fraction` 0–1, `ponding_fraction` 0.005–0.2.

### 1.2 Model (all coefficients are `assumed` and reported back)

Project lon/lat to local metres with an equirectangular projection around the network centre.

1. **Rain per catchment.** For each catchment polygon (honour holes), for each rain hazard: `frac = area(catchment ∩ shape) / area(catchment)`. Event duration `D` = the longest rain or outage duration in the scenario (minutes; 60 if there are only station faults). Effective intensity, averaged over `D` so rain volume is conserved: `i_c = Σ frac · intensity · duration / D`.
2. **Runoff.** `Q_c (L/s) = C · i_c (mm/h) · A_c (m²) / 3600`.
3. **Stations, upstream first** (topological order on `downstream_id`; `TP-MAIN` is the sink):
   - `capacity` = `manifest.station_capacity_lps[id]`.
   - `effective = capacity × fault_pct/100 × power_factor`, where `power_factor = backup_pct/100` if the station point lies inside a power-outage shape, else 1. Several faults on one station: take the lowest pct.
   - `base = base_flow_fraction × capacity` (dry-weather sanitary flow, combined system).
   - `inflow = base + Σ local Q_c + Σ pumped_out of stations whose downstream is this one`.
   - `pumped_out = min(inflow, effective)`, `excess = inflow − pumped_out` (L/s).
   - `overflow_m3 = excess × D × 60 / 1000`.
   - `load_ratio = inflow / effective` (∞ → report `null` and status `failed` when effective is 0).
   - Status: `ok` (< 0.8), `stressed` (0.8–1.0), `overloaded` (> 1.0), `failed` (effective = 0).
4. **Where overflow surfaces.** A station's overflow backs up into the catchments that feed it: its local catchments and the catchments of every station upstream of it. Split it by each catchment's contribution to that station's inflow (local Q_c + its share of base). This is what makes a City Center fault flood South of the Academy.
5. **Depth.** `ponding_area_c = ponding_fraction × A_c`; `depth_cm = overflow_c / ponding_area_c × 100`, capped at 120.
   Classes: `dry` < 3, `ankle` 3–10, `tire` 10–25, `knee` 25–45, `car_seat` ≥ 45 (cm).
6. **Time to flood.** `t_c = (0.03 m × ponding_area_c) / (excess_share_c m³/min)`, minutes, rounded, `null` when dry.
7. **Trucks.** `trucks_c = ceil(overflow_c / 30)` (one suction truck ≈ 30 m³ per shift, assumed); total capped by `TRUCKS_AVAILABLE`, allocated by depth class then overflow (largest first).

### 1.3 Output

```json
{
  "scenario_hash": "sha256 of canonical input",
  "assumptions": [{"name": "runoff_c", "value": 0.5, "provenance": "assumed", "note": "..."}],
  "event_duration_min": 60,
  "stations": [{"id", "name_en", "capacity_lps", "effective_capacity_lps", "inflow_lps",
                "pumped_out_lps", "load_ratio", "overflow_m3", "status", "causes": ["R1", "F1"]}],
  "catchments": [{"id", "station_id", "area_km2", "rain_mm_h", "runoff_lps", "overflow_m3",
                  "depth_cm", "depth_class", "time_to_flood_min"}],
  "landmarks": [{"id", "name_en", "catchment_id", "depth_class", "critical"}],
  "dispatch": [{"catchment_id", "trucks"}],
  "totals": {"overflow_m3", "flooded_catchments", "critical_sites_at_risk", "trucks_needed", "trucks_assigned"},
  "root_cause_station": "the most upstream overloaded/failed station whose overflow is largest, or null"
}
```

All floats rounded (1 decimal for L/s, m³, cm; 3 for ratios, km²). Same input → byte-identical JSON.

`sensitivity(scenario, param, value)` = `simulate` with one param overridden; returns the same shape.

### 1.4 Presets (`GET /api/v1/lab/presets`)

1. `dec2-replay`: whole-box light rain 6 mm/h for 90 min + `LS-CITY-CENTER` at 40%.
2. `east-cell`: a 45 mm/h, 60 min cell over the east of the box.
3. `south-blackout`: a power outage over the south half, backup 25%, plus 10 mm/h for 120 min.
4. `multi-cell`: three rain cells of 15, 30 and 60 mm/h.

Presets are hazard lists only; they go through the same validation.

## 2. Agent council (`backend/mansoub/council.py`)

### 2.1 Agents

| id | name | role | tools | default model (OpenCode Go) | colour token |
| --- | --- | --- | --- | --- | --- |
| `hydro` | Hydrologist | rain and runoff per catchment | `run_simulation`, `catchment_detail` | `qwen3.8-flash` | `--agent-hydro` |
| `network` | Network Engineer | station loads, cascade, root cause | `station_detail`, `upstream_of` | `deepseek-v4.1-flash` | `--agent-network` |
| `field` | Field Ops Lead | critical sites, trucks, timing | `critical_sites`, `dispatch_plan` | `minimax-m3.1-flash` | `--agent-field` |
| `auditor` | Risk Auditor | challenges with sensitivity runs | `sensitivity` | `glm-5.3-flash` | `--agent-auditor` |
| `commander` | Incident Commander | moderates, drafts and finalises the prediction | all read tools | `kimi-k3` | `--agent-commander` |

Tools are thin read-only wrappers over the engine result of this session (the baseline run is computed once at session start; `sensitivity` runs extra engine calls, at most 4 per session).

### 2.2 Protocol (bounded, deterministic order)

1. **Brief.** Commander states the scenario (hazard list) and asks for proposals.
2. **Propose.** Hydro, Network, Field each call their tools and post a proposal: `{flooded: [catchment ids], worst: {catchment_id, depth_class}, root_cause_station, first_flood_min, confidence 0–1}`.
3. **Challenge.** Auditor runs `sensitivity` low and high (`runoff_c` ×0.7 and ×1.3, clamped) and posts which flooded catchments are robust (flooded in both) and which are fragile.
4. **Respond.** Each proposer replies once: keep or revise.
5. **Draft.** Commander drafts the prediction.
6. **Vote.** Hydro, Network, Field, Auditor vote `agree` / `object` with a one-line reason.
7. If fewer than 3 of 4 agree and fewer than 2 revise rounds have run, go back to step 4 with the objections. Otherwise **consensus**.

At most 2 revise rounds, at most 24 agent messages.

### 2.3 Guardrails

- **The prediction is the engine's, not the model's.** The final prediction's flooded set, depth classes and numbers come from the baseline engine run. The agents' contribution is which catchments they call robust vs fragile (from the sensitivity runs), the confidence, and the narrative.
- **Number guard.** Every number in an agent message must appear in a tool result of this session (after normalising digits and rounding to the shown precision) or in the scenario input. If not, the message is still shown with `verified: false` and the UI marks it "unverified number".
- **Votes and proposals are schema-checked.** Invalid JSON from a model → that turn falls back to the scripted turn, marked `source: "fallback"`.

### 2.4 Modes

- `scripted` (default when no key): template messages built from engine numbers. Deterministic. Paced by `COUNCIL_PACE_MS` (default 700, tests use 0).
- `llm`: env `COUNCIL_API_KEY` (falls back to `OPENCODE_GO_API_KEY`), `COUNCIL_BASE_URL` (default `https://opencode.ai/inference/go/openai/v1`), optional `COUNCIL_MODELS` as `hydro=qwen3.8-flash,network=...`. Each request sends header `x-opencode-session: mansoub-council-<session_id>`. Per-turn timeout `COUNCIL_TIMEOUT_S` (default 25). Each agent returns JSON `{"text": "...", "proposal": {...} | null, "vote": {...} | null}` via `response_format: json_object`.
- The cache modes of `llm.py` (`off` / `record` / `replay`) apply: add `llm.chat_with(base_url, api_key, model, messages, tools=None, json_mode=False, timeout_s=None, headers=None)`. Its cache key uses the same `_cache_key(model, messages, tools, json_mode)`. Headers never enter the key. The existing `chat()` keeps its exact behaviour and keys.
- The API key is never logged or returned.

### 2.5 Stream (`POST /api/v1/lab/council`)

Body: the scenario input above. Response: `application/x-ndjson`, one JSON object per line:

```
{"type":"session","session_id":"c-<12 hex>","mode":"scripted|llm","agents":[{"id","name","role","model","color"}],"scenario_hash"}
{"type":"phase","phase":"brief|propose|challenge|respond|draft|vote|consensus","round":1}
{"type":"typing","agent":"hydro"}
{"type":"tool","agent":"hydro","name":"run_simulation","args":{},"summary":"7 catchments flooded, worst C-D05 knee"}
{"type":"message","id":"m-3","agent":"hydro","phase":"propose","round":1,"text":"...","refs":{"catchments":["C-D05"],"stations":["LS-D05"]},"proposal":{...}|null,"vote":null,"verified":true,"source":"scripted|llm|fallback"}
{"type":"vote","agent":"auditor","decision":"agree|object","reason":"..."}
{"type":"consensus","agreement":"4/4","rounds":1,"prediction":{"flooded":[{"catchment_id","depth_class","depth_cm","robust":true}],"root_cause_station","first_flood_min","critical_sites":[...],"trucks_assigned","confidence"},"engine":{...full engine result...}}
{"type":"error","message":"..."}
{"type":"done"}
```

A client disconnect stops the session. Rate limit 6/minute per IP. `POST /api/v1/lab/simulate` (30/minute) returns the engine result only.

## 3. Frontend: Scenario Lab (`/lab`)

`frontend/lab.html`, `lab.css`, `lab.js`; route `GET /lab` in `main.py`. Vanilla JS + Leaflet 1.9.4 + Leaflet.draw 1.0.4 (unpkg, same CDN as Leaflet).

Layout (desktop): left rail = hazard builder; centre = map; right = council chat. Mobile (< 900 px): map on top, tabs for Hazards / Council / Results.

- **Hazard builder.** Buttons: Rain cell (circle), Rain area (polygon), Station fault (click a station), Power outage (circle). Each hazard becomes a card with sliders: intensity (mm/h, 0.5–200, log-ish steps), duration (min), capacity % or backup %. Cards can be deleted. Rain shapes are filled with a blue ramp by intensity and labelled "35 mm/h · 60 min". Presets dropdown loads `GET /api/v1/lab/presets`.
- **Run.** "Simulate" calls `/lab/simulate` and paints results only. "Convene council" streams `/lab/council` and paints results at consensus.
- **Council chat.** A group-chat panel:
  - each agent has an avatar (initials on its colour), name, role and a model chip;
  - typing indicator (three dots) while an agent is "thinking";
  - messages enter with a short translate + opacity animation;
  - tool calls render as compact chips ("ran sensitivity · runoff_c 0.35");
  - proposals render as small cards, votes as ✓ / ✗ badges, `verified:false` as an amber "unverified number" chip;
  - a phase stepper on top: Brief → Propose → Challenge → Vote → Consensus;
  - a final consensus card with agreement (e.g. 4/4), root cause, first flooding time, trucks and confidence.
- **Map reacts to the chat.** When a message `refs` a catchment or station, it pulses on the map for 1.5 s. At consensus the catchments are filled by depth class with a legend, stations get a status ring, and critical landmarks at risk get a warning marker.
- **Results drawer.** Tables of stations (load ratio bars) and flooded catchments; the assumption list with `assumed` chips.
- `prefers-reduced-motion`: no movement; messages appear instantly; the pulse becomes an outline.
- Read the stream with `fetch` + `ReadableStream` and split on `\n`. Escape all text (`textContent`, never `innerHTML` with data).

## 4. English UI

- `ops.html` and `resilyx.html` → `lang="en" dir="ltr"`; every visible string English. Fonts: IBM Plex Sans for UI plus IBM Plex Sans Arabic for Arabic data spans (`lang="ar" dir="rtl"` on report text).
- Severity labels: Ankle-deep / Tire-deep / Knee-deep / Car-seat-deep / Unknown. Provenance chips: Sourced / Derived / Assumed / Calibrated / Reconstructed.
- Backend adds English, deterministic text next to the Arabic (no prompt changes, so the replay cache still hits):
  - `dispatch.explain_en(plan)` → template sentence(s) in English; the replay and diagnose responses gain `explanation_en`.
  - diagnosis responses gain `summary_en` built from rule fields (station name_en, report count, places, confidence).
  - The UI shows English; the agent's Arabic summary is available under a collapsed "Agent's original (Arabic)" disclosure.
- A shared top nav on all three pages: **Ops Room** (`/flood-ops`), **Scenario Lab** (`/lab`), **RESILYX** (`/resilyx`).
