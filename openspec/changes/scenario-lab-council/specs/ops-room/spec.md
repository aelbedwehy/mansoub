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
