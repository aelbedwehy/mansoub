# Spec Delta: response-dispatch

## Purpose
Turns a diagnosis into a concrete, reproducible allocation of a maintenance crew and suction trucks. Numbers come from rules, never from the LLM.

## ADDED Requirements

### Requirement: Deterministic allocation
Given a diagnosis and its located reports, the plan SHALL contain:
- **`station_crew`:** the station id when the hypothesis is `station_fault`, otherwise null.
- **`truck_assignments`:** a list of `{location_id, trucks, priority_score, reason_codes}` whose `trucks` sum to at most `TRUCKS_AVAILABLE`, which defaults to 25.
- **`assumptions`:** a list of the assumed parameters used, each with its value.

`priority_score` SHALL be computed by a documented formula from:
- severity rank,
- the report count at the location,
- whether a `critical` landmark is within 1 km.

The same inputs SHALL always produce the same plan.

#### Scenario: Station fault plan
- **WHEN** the diagnosis is `station_fault` at the City Center station, with reports at 3 locations
- **THEN** `station_crew` is the City Center station, every one of the 3 locations gets at least 1 truck, and the total trucks is at most 25

#### Scenario: Critical site first
- **WHEN** two locations have equal severity and report counts, and only one is within 1 km of a `critical` landmark
- **THEN** that location gets a higher `priority_score` and at least as many trucks

#### Scenario: Reproducible
- **WHEN** the same diagnosis is dispatched twice
- **THEN** both plans are identical

### Requirement: Plan explanation is optional and non-authoritative
When an LLM is configured, the system MAY add an Arabic `explanation_ar` of at most 600 characters, generated from the computed plan. If the explanation contains a number that is not present in the plan, the system SHALL drop the explanation and replace it with the rules template.

#### Scenario: Explanation invents a number
- **WHEN** the LLM explanation says "40 عربية" but the plan allocates 25
- **THEN** the response uses the template explanation instead
