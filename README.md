# RESILYX

**An Arabic-first, agentic decision-support prototype for infrastructure resilience in Egypt.**
Built for the AOU AI Summit 2026 Hackathon, track *Agentic AI & Autonomous Intelligent Systems*.

> **Simulation and decision support only.** Nothing here connects to, controls, or
> dispatches real infrastructure or crews. Every recommendation is meant for human review.

Two modules share one codebase:

| Module | What it shows | Data |
| --- | --- | --- |
| **Mansoub** (`/flood-ops`) | Replay of the 2 Dec 2026 New Cairo flood: Arabic resident reports are triaged, an agent traces them to one root-cause lift station, and a dispatch plan is proposed. | Real incident facts from Youm7 and Masrawy, plus a **modeled** drainage network. |
| **RESILYX** (`/`) | A cross-sector cascade for a Greater Cairo heat-stress exercise: events propagate through service dependencies, and recovery strategies are compared under the same crews, budget, and time windows. | A **synthetic, fictional** country pack (6 assets, 4 dependencies). It demonstrates the method, not a real Cairo twin. |

## Why this exists

On 2 Dec 2026 several New Cairo areas flooded in light rain. Officials attributed it to a partial
blockage at one lift station, not to four separate problems. Infrastructure services are coupled
in the same way across sectors: a power loss can stop water pumping and then reach a hospital.
Decision-makers need to see *what fails next, when, and what to restore first with limited resources.*

## How it works

```
reports / scenario ─► triage ─► diagnosis agent ─► dispatch / recovery planner ─► validator ─► simulator score
   (Arabic text)      rules+LLM   tools + rules guardrail   rules + OR-Tools CP-SAT   independent    shared model
```

- **Deterministic core.** Simulation, feasibility checking, and scoring are plain code. Same inputs and seed give the same trace.
- **LLM is optional and bounded.** Triage and diagnosis can use an LLM, but a rules guardrail checks the output. With no key, the rule-based path runs. A recorded run cache lets the agent demo work offline.
- **Optimizer proposes, validator decides.** The RESILYX planner compares four strategies (B1 greedy, B2 nominal-optimal, B3 robust, B4 bounded single-agent) on one schedule grid. B2 and B3 draw candidates from exhaustive search *and* an OR-Tools CP-SAT model. Every schedule is re-checked by `validate_plan` (crew skills and availability, no overlap, prerequisites, access windows, budget, materials). If nothing is feasible, it returns `NO_FEASIBLE_PLAN_FOUND` with reasons.
- **Six-role review.** Infrastructure, hazard, public impact, logistics, finance, and commander roles produce typed, evidence-linked records. This review is currently **deterministic templates**, not live LLM debate.
- **Honesty labels everywhere.** Each fact carries a data class (sourced, single-source, assumed, synthetic) and a source. Unknown values stay unknown. See [`docs/12-data-contract.md`](docs/12-data-contract.md).

## Quick start

Requires Python 3.12. Node is only needed for lint and spec validation.

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r backend/requirements.txt -r backend/requirements-dev.txt
cd backend && ../.venv/bin/uvicorn main:app --port 8010
```

| URL | Page |
| --- | --- |
| `http://127.0.0.1:8010/` | RESILYX demo (Arabic) |
| `http://127.0.0.1:8010/flood-ops` or `/?autoplay=1` | Mansoub flood replay |
| `http://127.0.0.1:8010/cascade` | Legacy WeatherFall cascade (separate model) |

No database, Redis, or LLM key is required. Data goes to a local SQLite file and simulations run in-process.

### LLM modes

| You want | Set |
| --- | --- |
| Rules only (always works) | nothing |
| Recorded agent demo, no key or internet | `LLM_CACHE_MODE=replay` and `LLM_MODEL='!!cliproxy:claude-sonnet-5-5'` |
| Live LLM | `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` (any OpenAI-compatible endpoint); add `LLM_CACHE_MODE=record` to save runs |

Put settings in a root `.env` (gitignored). Never commit keys. Replay only hits when `LLM_MODEL` matches the recorded name exactly.

## Tests and checks

```bash
.venv/bin/python -m pytest -q backend tools/network
MANSOUB_DATA_DIR=data/new_cairo .venv/bin/python -m pytest -q backend
.venv/bin/python tools/network_review/check_network.py
uvx ruff@0.17.6 check backend/mansoub backend/resilyx tools
npm run lint && npm run spec:validate
```

## Repository map

| Path | Contents |
| --- | --- |
| `backend/mansoub/` | Flood ops: triage, diagnosis agent, dispatch, LLM client, evaluation harness |
| `backend/resilyx/` | Country pack, event simulation, recovery planner, CP-SAT generator, review, API |
| `frontend/` | `resilyx.*` (default demo), `ops.*` (flood ops room), legacy WeatherFall pages |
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
