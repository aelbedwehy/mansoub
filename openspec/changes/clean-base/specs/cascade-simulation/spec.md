# Spec Delta: cascade-simulation

## Purpose
Defines how an operator runs a cascade simulation through the public API and what they get back, including when the LLM is unavailable and how requests are rate limited.

## ADDED Requirements

### Requirement: Simulation completes without a working LLM
A simulation started through `POST /api/v1/simulate` SHALL complete with a full event sequence using deterministic fallback reasoning when the LLM key is missing, invalid, or the LLM call fails.

#### Scenario: No LLM key configured
- **WHEN** `GROQ_API_KEY` is not set and an operator posts a valid simulation request
- **THEN** polling `GET /api/v1/simulate/{task_id}` ends with `status: completed`
- **AND** the result contains at least one `EPICENTER_IMPACT` event and at least one event with an agent debate log

#### Scenario: Invalid LLM key
- **WHEN** `GROQ_API_KEY` is set to a rejected key
- **THEN** the simulation completes as in the missing-key scenario, and the server log records that the fallback was used

### Requirement: Configurable simulation rate limit
`POST /api/v1/simulate` SHALL be rate limited per client to the value of `SIMULATE_RATE_LIMIT`, defaulting to 20 requests per minute, and SHALL respond 429 when the limit is exceeded.

#### Scenario: Demo recording pace
- **WHEN** a client posts 5 simulation requests within one minute with default settings
- **THEN** none of them is rejected with 429

#### Scenario: Limit exceeded
- **WHEN** `SIMULATE_RATE_LIMIT` is `2/minute` and a client posts 3 requests within one minute
- **THEN** the third request receives 429
