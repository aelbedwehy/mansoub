# Cascade simulation

## Sub-features
- Epicenter selection, then CRITICAL_BATTERY deadlines, then RECOVERY_COMPLETED or BATTERY_DEPLETED
- Crisis committee debate (Engineering, Social, Finance, Supervisor) attached to events
- Deterministic fallback when the LLM fails
- In-process worker when Redis is unreachable

## How to get to it (user POV)
On `/`, set the hazard and resources, click **Start Simulation**, and watch the timeline fill.

## Driving it with simulate.sh
`scripts/simulate.sh "$RUN_DIR" "$EVID"`. This uses the public `POST /api/v1/simulate` plus polling, the same calls the UI makes.
Proof (verified 2026-12-09 with no key): `status completed`, 7 events (1 EPICENTER_IMPACT, 3 CRITICAL_BATTERY, 3 RECOVERY_COMPLETED), 6 events carry `agent_debate_log`. `api.log` shows the `no GROQ_API_KEY, using deterministic fallback` warnings.

## Gotchas
- A missing or rejected `GROQ_API_KEY` takes the deterministic fallback; the simulation still completes.
- The rate limit is 20 per minute by default (`SIMULATE_RATE_LIMIT`).
