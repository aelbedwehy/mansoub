# Scenario Lab, agent council and an English UI

## Why

The ops room only replays one past event (2 Dec 2026). Judges and operators want to ask "what if": what if a 40 mm/h cell sits over the Police Academy for an hour while City Center runs at half capacity? Today nothing answers that.

The team also wants the agentic part to be visible. A single hidden tool loop is hard to show. A council of role agents that propose, challenge each other and vote, in a live group chat, shows the reasoning on screen.

Finally, the audience of the final round is mixed, so the whole site moves to English.

## What changes

1. **Scenario Lab (`/lab`).** The operator draws hazards on the map, each with its own parameters:
   - rain cells (circle or polygon) with an intensity in mm/h and a duration;
   - a station fault (capacity %);
   - a power outage zone (lift stations inside run on a backup %).
   Several hazards can run at the same time. A deterministic engine turns them into station loads, overflow volumes and a predicted flood depth class per catchment and landmark.
2. **Agent council.** Five role agents (Hydrologist, Network Engineer, Field Ops Lead, Risk Auditor, Incident Commander) discuss the scenario in a streamed group chat. They call engine tools, propose, challenge with sensitivity runs and vote until they reach a consensus prediction. Every number they state must come from a tool result.
3. **Models.** The council runs on OpenCode Go models (a different model per agent) when a key is set. With no key it runs a scripted, deterministic council built from the same engine numbers, so the demo always works offline.
4. **English UI.** The ops room, the RESILYX page and the new lab are English and LTR. Arabic stays only where it is data: the residents' reports and the agent's original Arabic summary.

## Impact

- New: `backend/mansoub/scenario.py`, `backend/mansoub/council.py`, `backend/mansoub/lab_api.py`, `frontend/lab.{html,css,js}`, tests.
- Changed: `backend/mansoub/llm.py` (a second, explicit-config entry point; the existing `chat()` and its cache keys stay byte-identical), `backend/main.py` (route + router), `frontend/ops.*`, `frontend/resilyx.*`, small English templates in `dispatch.py` and `diagnosis.py`.
- The recorded demo cache (`data/llm_cache/demo/`) must keep working: no diagnosis or triage prompt changes.
