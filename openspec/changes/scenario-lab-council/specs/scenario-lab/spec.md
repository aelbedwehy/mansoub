## ADDED Requirements

### Requirement: Multi-hazard scenario input
`POST /api/v1/lab/simulate` SHALL accept 1–12 hazards of types `rain` (circle or polygon, intensity mm/h, duration min), `station_fault` (station id, capacity %) and `power_outage` (circle or polygon, duration, backup %), plus optional model params, as defined in design section 1.1. Invalid input SHALL be rejected with 422 and a field-level message.

#### Scenario: Several rain cells at once
- **WHEN** the request has three rain cells with 15, 30 and 60 mm/h over different parts of the box
- **THEN** the response reports a rain intensity per catchment that reflects each cell's overlap, and the catchment under the 60 mm/h cell has the highest runoff

#### Scenario: Reject a shape outside the network
- **WHEN** a rain circle is centred 50 km from New Cairo
- **THEN** the API returns 422 naming the hazard id

#### Scenario: Reject an unknown station
- **WHEN** a `station_fault` names `LS-NOPE`
- **THEN** the API returns 422

### Requirement: Deterministic flood prediction
The engine SHALL compute station loads, overflow volumes, depth classes per catchment and landmark, time to flooding and truck needs with the model in design section 1.2. The same input SHALL give byte-identical output. Every coefficient SHALL be listed in `assumptions` with provenance `assumed`.

#### Scenario: No hazard effect
- **WHEN** the only hazard is a rain cell of 0.5 mm/h for 5 minutes over one catchment
- **THEN** every station is `ok` and every catchment is `dry`

#### Scenario: City Center fault floods its upstream districts
- **WHEN** the `dec2-replay` preset runs (light rain + `LS-CITY-CENTER` at 40%)
- **THEN** `LS-CITY-CENTER` is `overloaded`, `root_cause_station` is `LS-CITY-CENTER`, and at least one catchment of a station whose `downstream_id` is `LS-CITY-CENTER` is not `dry`

#### Scenario: Power outage
- **WHEN** a power outage with backup 0% covers a lift station
- **THEN** that station is `failed` and lists the outage id in `causes`

#### Scenario: More rain never means less water
- **WHEN** the same scenario runs with every intensity doubled
- **THEN** no catchment's `overflow_m3` decreases

### Requirement: Presets
`GET /api/v1/lab/presets` SHALL return the four presets in design section 1.4, each a valid hazard list.

#### Scenario: Presets validate
- **WHEN** each preset is posted to `/api/v1/lab/simulate`
- **THEN** each returns 200

### Requirement: Scenario Lab page
`GET /lab` SHALL serve an English page where the operator draws hazards on the New Cairo map, edits each hazard's parameters, loads presets, runs the engine, convenes the council and sees the prediction painted on the map (design section 3).

#### Scenario: Draw two rain cells and simulate
- **WHEN** the operator draws two rain circles, sets 20 and 50 mm/h, and clicks Simulate
- **THEN** both cells show their labels, flooded catchments are filled by depth class with a legend, and the results drawer lists station load ratios

#### Scenario: Keyboard and reduced motion
- **WHEN** the operator uses only the keyboard with reduced motion on
- **THEN** presets, hazard cards, sliders, Simulate and Convene council are reachable with visible focus, and nothing animates
