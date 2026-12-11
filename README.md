<div align="center">

# RESILYX Flood Ops · عمليات السيول

**Agentic flood operations for New Cairo. Many reports, one cause.**

[**Live demo → resilyx.elbedwehy.tech**](https://resilyx.elbedwehy.tech) ·
[Showcase script](docs/18-showcase-script.md) ·
[Decision log](docs/16-decision-log.md) ·
[Team handoff](docs/17-team-handoff.md)

Formerly *Mansoub (منسوب)*. Built for the **AOU AI Summit 2026 Hackathon**, track *Agentic AI & Autonomous Intelligent Systems*.

![Ops Room: the agent traces eight resident reports to one failing lift station](docs/screenshots/02-ops-room.png)

</div>

> **Simulation and decision support only.** Nothing here connects to, controls, or dispatches
> real infrastructure or crews. Every recommendation is meant for human review.

## The story

On **2 December 2026** light rain fell on New Cairo, and four areas that look unrelated flooded:
the American University, South of the Academy, the Public Prosecutor area and El Mostathmerin.
Officials later named one cause: the **City Center lift station**, partly blocked and pumping at about 40%.

RESILYX Flood Ops shows how an operations room could reach that answer in minutes, from residents' own words,
with no sensors on the network: an agent reads Arabic reports, traces each one through the drainage
network, finds the shared station, and proposes a truck plan. A second page lets you draw any storm
and watch five agents on five different models argue their way to a prediction.

## Three pages, one site

| Page | What you do there |
| --- | --- |
| [**Cover**](https://resilyx.elbedwehy.tech/) | The story on one sheet, the four numbers that matter, and a way into each page. |
| [**Ops Room**](https://resilyx.elbedwehy.tech/flood-ops?autoplay=1) | Replay 2 Dec: 8 resident reports → agent trace (tool, input, result, rule check) → diagnosis stamp → **Problems found**, worst first, each one a click away on the map → truck plan. Copy, download or print the report. |
| [**Scenario Lab**](https://resilyx.elbedwehy.tech/lab?preset=dec2-replay) | Draw rain cells and areas, fail a station, cut the power, change 8 station capacities, trucks and calibrated engine parameters. The engine answers instantly with a **Problems** list and a Δ against 2 Dec. **Convene council** and five agents propose, challenge, vote and stamp one prediction, with every number checked against the engine. |
| [**Heat Recovery**](https://resilyx.elbedwehy.tech/resilyx) | A teammate's module: the same council method on a heat-stress recovery exercise over a fictional Greater Cairo network. |

**Demo mode** (Settings, or `?demo=1`) runs every page from recorded data with zero network requests, for a stage with bad Wi-Fi.

<table>
<tr>
<td width="50%"><img src="docs/screenshots/01-cover.png" alt="Cover sheet"><br><sub><b>Cover.</b> The 2 Dec story and the three pages.</sub></td>
<td width="50%"><img src="docs/screenshots/03-lab-council.png" alt="Scenario Lab council"><br><sub><b>Council.</b> Five agents on five models debate with engine evidence.</sub></td>
</tr>
<tr>
<td width="50%"><img src="docs/screenshots/04-lab-problems.png" alt="Scenario Lab quick scenarios and problems"><br><sub><b>Scenario Lab.</b> One-click storms, Δ vs 2 Dec, and a ranked problems list.</sub></td>
<td width="50%"><img src="docs/screenshots/05-resilyx.png" alt="Heat Recovery"><br><sub><b>Heat Recovery.</b> Same method, heat-stress hazard, fictional network.</sub></td>
</tr>
</table>

<p align="center"><img src="docs/screenshots/06-mobile-ops.png" alt="Ops Room on a phone" width="260"><br><sub>On a phone the map stays pinned while the margin scrolls.</sub></p>

## How it works

```
resident reports ─► triage ─► diagnosis agent ─► dispatch planner ─► rules guardrail
 (Arabic, free text)            tools: catchment_of, station_status, stations_upstream_of

drawn hazards ─► scenario engine (runoff → station cascade → depth) ─► council of 5 agents ─► consensus
                  deterministic, instant                                 propose · challenge · vote
```

- **The agent proposes, the rules decide.** A diagnosis is accepted only if it matches what the tools returned. If the agent claims more confidence than the rules allow, the page shows both.
- **Numbers come from the engine, not the model.** The council's statements pass a number guard: any figure not in the engine output is rejected.
- **Five agents, five models** (via OpenCode Go): Hydrologist, Network Engineer, Field Ops Lead, Risk Auditor, Incident Commander. With no key, a scripted council runs the same protocol.
- **Honesty labels everywhere.** Each fact carries `Sourced`, `Derived`, `Calibrated`, `Assumed` or `Reconstructed`. The drainage network is **modelled** from OpenStreetMap, Copernicus GLO-30 and Egyptian code rules, because the real sewer map is not public. See [`docs/12-data-contract.md`](docs/12-data-contract.md).

## Quick start

Requires Python 3.12. Node is only needed for lint and spec validation.

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r backend/requirements.txt -r backend/requirements-dev.txt
cd backend && ../.venv/bin/uvicorn main:app --port 8010
```

Open `http://127.0.0.1:8010/`. No database, Redis or LLM key is needed: the Ops agent can replay recorded runs and the council falls back to scripted mode.

| You want | Set (in a root `.env`, gitignored) |
| --- | --- |
| Rules only (always works) | nothing |
| Recorded Ops agent, no key | `LLM_CACHE_MODE=replay` and `LLM_MODEL='!!cliproxy:claude-sonnet-5-5'` |
| Live council on five models | `OPENCODE_GO_API_KEY` (or `COUNCIL_API_KEY`) |
| Live Ops agent | `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` (any OpenAI-compatible endpoint) |

Deploying: [`deploy/README.md`](deploy/README.md) and [`deploy/vps/docker-compose.yml`](deploy/vps/docker-compose.yml) (the live site runs this behind Caddy).

## Tests and checks

```bash
.venv/bin/python -m pytest -q backend tools/network
uvx ruff@0.17.6 check backend/mansoub backend/resilyx tools
npm run lint && npm run spec:validate
```

## Team

Abdullah Elbedwehy ([@aelbedwehy](https://github.com/aelbedwehy)) · AATROUSH (Heat Recovery backend) · Mariam M. Elelidy · and the rest of the team.
<!-- TODO(team): add every member's full name, university and role before the final. -->

## Repository map

| Path | Contents |
| --- | --- |
| `backend/mansoub/` | Flood ops: triage, diagnosis agent, dispatch, LLM client, evaluation harness |
| `backend/resilyx/` | Country pack, event simulation, recovery planner, CP-SAT generator, review, API |
| `frontend/` | `home.*` cover, `ops.*` Ops Room, `lab.*` Scenario Lab, `resilyx.*`, `shared/` shell + map workbench, `demo/` offline fixtures |
| `data/new_cairo/` | Generated drainage network and landmarks (`manifest.json` lists sources and calibration) |
| `data/eval/` | Resident-report evaluation set, labels, results |
| `tools/network*/` | Network generator and its independent checker |
| `openspec/` | Specs and change history |
| `docs/` | Research, decision log, data contract, team handoff, traceability |

## What is real, and what is not

| Claim | Status |
| --- | --- |
| City Center lift station blockage, ~1 hour, 12 pumps, 3 areas confirmed by both outlets | Sourced (Youm7, Masrawy); a 4th area is single-source and labelled |
| New Cairo drainage network | **Modeled** from engineering rules; calibrated to the official account. An uncalibrated run did not reproduce it, so the replay is not an independent prediction |
| RESILYX assets, dependencies, weights, backup durations | **Synthetic**; weights and perturbations are illustrative |
| Triage evaluation | A working harness on 27 public posts. The label set is currently dominated by `unknown`, so the reported accuracy does not show the LLM beating rules. See decision 27 in the decision log |
| Optimizer | OR-Tools CP-SAT optimizes a declared proxy; the simulator, not the solver, scores service loss |
| "Six agents" | Deterministic roles today; live LLM-backed roles are not implemented |
| Legacy WeatherFall code | Still contains Miami data and strings; isolated behind `/cascade` |

Requirement-by-requirement status is in [`docs/repository/TRACEABILITY.md`](docs/repository/TRACEABILITY.md).

## Roadmap

- LLM-backed roles with schema-validated proposals, evidence references, and the deterministic fallback.
- Replace the synthetic RESILYX pack with an audited public-data pilot (coverage and licensing review first).
- A second-region fixture to demonstrate configuration-only portability.
- A larger, human-labelled evaluation set.
- Remove the remaining Miami code.

## Documentation

[`docs/17-team-handoff.md`](docs/17-team-handoff.md) (start here to contribute) ·
[`docs/16-decision-log.md`](docs/16-decision-log.md) ·
[`docs/12-data-contract.md`](docs/12-data-contract.md) ·
[`docs/repository/BASELINE.md`](docs/repository/BASELINE.md) ·
[`AGENTS.md`](AGENTS.md)


## License and attribution

MIT. Built on [WeatherFall](https://github.com/roberto3554/WeatherFall) by roberto3554 (MIT); the upstream license and original README are preserved in [`LICENSE`](LICENSE) and [`docs/upstream-weatherfall-README.md`](docs/upstream-weatherfall-README.md). Map data © OpenStreetMap contributors (ODbL). Third-party data keeps its own terms.
