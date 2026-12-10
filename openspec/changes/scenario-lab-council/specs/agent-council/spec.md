## ADDED Requirements

### Requirement: Streamed council session
`POST /api/v1/lab/council` SHALL run the five-agent protocol in design section 2.2 over a scenario and stream NDJSON events (design section 2.5): `session` first, `done` last, and exactly one `consensus` or `error` before `done`.

#### Scenario: Scripted council reaches consensus
- **WHEN** no council key is configured and the `dec2-replay` preset is posted
- **THEN** the stream contains a `session` with mode `scripted`, messages from all five agents, at least one `tool` event per proposer, four `vote` events, and a `consensus` whose root cause is `LS-CITY-CENTER`

#### Scenario: Bounded
- **WHEN** any valid scenario runs
- **THEN** the session emits at most 24 `message` events and at most 4 sensitivity runs

### Requirement: The engine owns the numbers
The consensus prediction's flooded catchments, depth classes, root cause and truck counts SHALL equal the baseline engine run for the same scenario. Agents SHALL only mark catchments robust or fragile from sensitivity runs and set confidence and narrative.

#### Scenario: Consensus equals engine
- **WHEN** a council session and `/api/v1/lab/simulate` run on the same scenario
- **THEN** the consensus `prediction.flooded` ids and classes equal the engine's non-dry catchments

### Requirement: Number guard on agent messages
Every number in an agent message SHALL appear in a tool result of the session or in the scenario input; otherwise the message SHALL carry `verified: false`.

#### Scenario: Invented number
- **WHEN** a model's message says "92 trucks" and no tool result contains 92
- **THEN** the event has `verified: false`

### Requirement: OpenCode Go models with fallback
In `llm` mode each agent SHALL call its own model through the OpenAI-compatible endpoint with the `x-opencode-session` header. A failed, timed-out or schema-invalid turn SHALL fall back to the scripted turn with `source: "fallback"`, and the session SHALL still finish. The key SHALL never be logged or returned.

#### Scenario: One model fails
- **WHEN** the Network Engineer's model returns HTTP 500
- **THEN** its turn is shown with `source: "fallback"` and the session still reaches `consensus`

#### Scenario: Replay without a key
- **WHEN** `LLM_CACHE_MODE=replay` and a recorded council session exists for the scenario
- **THEN** the session runs in `llm` mode from the cache with no network call

### Requirement: Group-chat view
The Scenario Lab SHALL render the stream as a live group chat: avatars, model chips, typing indicator, animated message entry, tool chips, proposal cards, vote badges, a phase stepper and a final consensus card. Messages that reference catchments or stations SHALL highlight them on the map.

#### Scenario: Watch a session
- **WHEN** the operator clicks Convene council on a preset
- **THEN** messages appear one by one with the speaking agent's typing indicator first, the phase stepper advances, and the consensus card shows the agreement count
