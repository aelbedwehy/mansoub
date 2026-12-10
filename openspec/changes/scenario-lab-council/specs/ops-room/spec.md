## MODIFIED Requirements

### Requirement: Arabic RTL operations room at the root URL
The operations room SHALL be served at `/flood-ops` (and at `/?autoplay=1`) as an English page with `lang="en"` and `dir="ltr"`. It SHALL show:
- a map of New Cairo with catchments, stations and landmarks from `GET /api/v1/network`;
- a reports panel;
- a trace panel;
- a plan panel;
- a shared top nav linking Ops Room, Scenario Lab and RESILYX.

All visible UI text SHALL be English. Arabic SHALL appear only as data: residents' report text (marked `lang="ar" dir="rtl"`) and the agent's original Arabic summary inside a collapsed disclosure. The previous command center SHALL remain reachable at `/cascade`.

#### Scenario: First load
- **WHEN** a browser opens `/flood-ops`
- **THEN** the map is centred on New Cairo, catchments and stations are drawn, and all UI text is English
- **AND** the browser console shows no errors

#### Scenario: Old page kept
- **WHEN** a browser opens `/cascade`
- **THEN** the previous command center loads as before

#### Scenario: Replay still uses the recorded agent
- **WHEN** the API runs with `LLM_CACHE_MODE=replay` and the demo model, and the operator runs the 2 Dec replay
- **THEN** the mode badge reads "Agent", the City Center station is faulty, and the plan panel shows `explanation_en`

### Requirement: Replay the 2 Dec incident
A "Run 2 Dec replay" control SHALL call `POST /api/v1/incidents/replay` and animate the result in this order:
1. Each report appears in the feed and as a map pin, at `t_offset_min` scaled to the replay timing.
2. Then the affected catchments highlight.
3. Then the diagnosed station is marked as faulty, with its confidence.
4. Then the plan panel lists the truck allocation, `summary_en`, and `explanation_en`, and the map shows truck counts at the locations.

The whole replay SHALL finish in under 20 seconds and SHALL be restartable.

#### Scenario: Replay with no LLM
- **WHEN** the API runs without an LLM key and the operator clicks the replay control
- **THEN** within 20 seconds the City Center station is shown as faulty, the trace panel lists the tool steps, and the mode badge reads "Rules"

#### Scenario: Unlocated report
- **WHEN** a replayed report has no location
- **THEN** it appears in the feed with a "No location" tag and no map pin

### Requirement: Live report entry
The operator SHALL be able to type a report (1–1000 characters) and submit it. The page SHALL:
- show its triage result;
- pin it if it was located;
- re-run diagnosis over all reports currently on screen through `POST /api/v1/incidents/diagnose`.

#### Scenario: Typing a report
- **WHEN** the operator submits `المية لحد الكاوتش قدام الأمريكية`
- **THEN** a pin appears at the AUC landmark with severity "Tire-deep", and the diagnosis panel updates

#### Scenario: API error
- **WHEN** the triage request fails or returns 429
- **THEN** the page shows an English error message in the panel, and keeps the existing state

### Requirement: Provenance is visible
Every station, catchment and landmark popup, and every number in the plan panel, SHALL show a provenance chip: `Sourced` (with a link to the source), `Derived`, `Assumed`, `Calibrated`, or `Reconstructed`.

A legend SHALL explain the provenance chips. Reconstructed reports SHALL be labelled "Reconstructed from news".

#### Scenario: Inspect the faulty station
- **WHEN** the operator clicks the City Center station after a replay
- **THEN** the popup shows its English name, its pump count (12) with a `Sourced` chip linking to the source, and its location with an `Assumed`, `Derived`, or `Sourced` chip
