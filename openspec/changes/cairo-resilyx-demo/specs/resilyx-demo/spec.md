## ADDED Requirements

### Requirement: Versioned synthetic scenario
The API SHALL expose the bounded fictional pilot, its provenance, a separate service and access graph, and valid run parameters. It SHALL reject invalid input.

#### Scenario: Inspect and validate the pack
- **WHEN** the demo requests the scenario
- **THEN** the response reports its version, checksum, synthetic data class, facilities and typed links

#### Scenario: Reject an invalid run
- **WHEN** a run request violates the scenario or parameter schema
- **THEN** the API returns an explicit validation error

### Requirement: Causally reproducible simulation
The simulator SHALL produce timed transitions with state, triggering event and data class under a fixed seed.

#### Scenario: Replay the same request
- **WHEN** the same request is executed twice
- **THEN** the run ID, event sequence and objective scores match

### Requirement: Validated recovery and role review
The demo SHALL compare B1–B4 on common assumptions, validate schedules, record the six role reviews, and report explicit reasons when recovery is infeasible.

#### Scenario: Resources unavailable
- **WHEN** the pilot runs with zero crews for a scenario requiring repairs
- **THEN** the run produces its causal trace and reports `NO_FEASIBLE_PLAN_FOUND`

### Requirement: Inspect and export a complete run
The Arabic UI SHALL show the schematic, provenance, timeline, strategy comparison, role records, and the JSON export under one run ID.

#### Scenario: Finish the demo without an API key
- **WHEN** the user runs the default scenario without a model key
- **THEN** the UI displays the result and can export the run record
