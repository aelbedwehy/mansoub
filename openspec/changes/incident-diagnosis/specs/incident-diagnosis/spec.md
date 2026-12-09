# Spec Delta: incident-diagnosis

## Purpose
Infers whether a set of flood reports share a single root cause on the drainage network, and records how that conclusion was reached.

## ADDED Requirements

### Requirement: Root-cause hypothesis from reports
`POST /api/v1/incidents/diagnose` with a list of report texts, or with already-triaged reports, SHALL return:
- `hypothesis`: one of `station_fault`, `local_blockage`, or `insufficient_evidence`
- `station_id`: a string, or null
- `confidence`: between 0 and 1
- `affected_catchments`: a list of catchment ids
- `evidence`: a list of `{report_id, catchment_id, station_id}`
- `trace`: an ordered list of steps

A located report *drains through* a lift station when that station is its catchment's station, or appears on that station's `downstream_id` chain. Treatment plants never count.

The system SHALL return `station_fault` only when **both** of these hold for some lift station:
- at least 3 located reports from at least 2 distinct landmarks drain through it;
- at least 60% of the located reports drain through it.

When several stations qualify, the system SHALL choose the **most upstream** one, meaning the one no other qualifying station lies upstream of. A blocked station backs up everything upstream of it.

#### Scenario: The 2 Dec pattern
- **WHEN** reports name AUC, south of the Police Academy, and the Public Prosecutor area, and all three landmarks drain through the City Center station (directly or via upstream stations)
- **THEN** the hypothesis is `station_fault` with `station_id` equal to the City Center station, and confidence is at least 0.7

#### Scenario: Scattered reports
- **WHEN** 3 reports map to 3 catchments whose stations share no common lift station downstream (only the treatment plant)
- **THEN** the hypothesis is not `station_fault`

#### Scenario: Too few located reports
- **WHEN** only 1 report can be located
- **THEN** the hypothesis is `insufficient_evidence`

### Requirement: Tool-using agent with a verifiable trace
When an LLM is configured, diagnosis SHALL run as a bounded tool-calling loop:
- **Tools:** `get_reports`, `catchment_of`, `station_status`, `stations_upstream_of`, and `submit_diagnosis`.
- **Bounds:** at most 12 inspection tool calls (`submit_diagnosis` is not counted), and one overall timeout of `LLM_TIMEOUT_S` shared by all LLM requests.

Every tool call and its result SHALL be appended to `trace` as `{step, tool, args, result_summary, t_ms}`.

The final answer SHALL be accepted only if both checks pass:
- its `station_id` exists;
- the deterministic rule over the same tool results does not contradict it, meaning it does not return a different station or `insufficient_evidence`.

Otherwise the deterministic result is returned, with a trace step explaining why.

#### Scenario: LLM agrees with the tools
- **WHEN** the LLM submits the City Center station for the 2 Dec reports
- **THEN** the response has `method: agent`, and the trace contains at least one `catchment_of` call per located report

#### Scenario: LLM contradicts the evidence
- **WHEN** the LLM submits a station that drains none of the reported catchments
- **THEN** the response has `method: rules`, and the trace contains a step whose `tool` is `guardrail` and names the rejected station

#### Scenario: No LLM
- **WHEN** `LLM_API_KEY` is unset
- **THEN** diagnosis completes with `method: rules`, and the trace still lists the tool steps the rule used

### Requirement: Replay of the 2 Dec incident
`POST /api/v1/incidents/replay` with `{"incident": "2026-12-02"}` SHALL return, in one response:
- every report, with its `t_offset_min`, its triage result and its provenance;
- the diagnosis;
- the dispatch plan.

The response SHALL be produced within 30 seconds, or within 2 seconds in `rules` or `replay` cache mode.

#### Scenario: Offline demo
- **WHEN** `LLM_CACHE_MODE=replay` and the cache holds a recorded run
- **THEN** the replay returns the recorded agent trace without any network call

#### Scenario: Unknown incident
- **WHEN** the incident id is not a file in `data/incidents/`
- **THEN** the endpoint returns 404, and path characters such as `../` are rejected with 422

### Requirement: Network data access
`GET /api/v1/network` SHALL return the stations, catchments and landmarks as GeoJSON, with provenance on each feature. It SHALL read from `MANSOUB_DATA_DIR`, falling back to the test fixture with a logged warning when that directory is missing.

#### Scenario: Generator not run yet
- **WHEN** `data/new_cairo/` does not exist
- **THEN** `GET /api/v1/network` returns the fixture, and the server log has one warning naming the fixture path
