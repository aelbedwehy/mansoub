# Mansoub (منسوب)

## RESILYX research demo

Open `/` or `/resilyx` and run the Greater Cairo heat-stress exercise. The Arabic demo shows a schematic service network, simulated cascades, four independently checked recovery strategies and a six-role review. The scenario controls and report export work without an LLM key. Each run reports the fixture version, checksum, seed, assumptions and actual model outputs.

The pilot's services, positions, dependencies, outage assumptions and budgets are fictional. Unknown operational values stay unknown. The results support a research exercise and human review. The [baseline verification](docs/repository/BASELINE.md) and [requirements and progress](docs/repository/TRACEABILITY.md) describe the evidence and open work.

The original Mansoub flood demo remains available at `/flood-ops` and `/?autoplay=1`.

## Mansoub flood operations room

An agentic flood operations room for New Cairo (التجمع الخامس), built for the AOU **AI Summit 2026 Hackathon** (track: Agentic AI & Autonomous Intelligent Systems).

On 2 Dec 2026, light rain flooded the Fifth Settlement because one lift station (City Center) was partially blocked. Residents reported flooding from three or four different places, and the reports looked like separate problems. Mansoub works out what the reports have in common:

1. It reads Arabic reports and extracts the place and the water depth.
2. A tool-using agent traces each report through a drainage network to the station it drains through.
3. It names the shared fault and plans where to send the suction trucks.

The agent proposes and deterministic rules decide: an answer that contradicts the tool evidence is rejected. Every element on the map is labelled as sourced, derived, assumed, calibrated or reconstructed.

**Start here:**
- [docs/17-team-handoff.md](docs/17-team-handoff.md): status, how to run, how we work, open tasks.
- [docs/16-decision-log.md](docs/16-decision-log.md): every decision and why.

## Quick start

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r backend/requirements.txt -r backend/requirements-dev.txt
cd backend && ../.venv/bin/uvicorn main:app --port 8010
# RESILYX: http://127.0.0.1:8010/
# Mansoub flood replay: http://127.0.0.1:8010/?autoplay=1
```

Without an LLM key, everything runs on the rules. To show the recorded agent run offline, set `LLM_CACHE_MODE=replay` and `LLM_MODEL='!!cliproxy:claude-sonnet-5-5'`. For a live LLM, see the handoff doc.

The development container check uses `docker compose up -d --build` from the repository root and serves the same URLs on port 8000. The [Compose workflow](.github/workflows/compose-baseline.yml) exercises PostgreSQL, Redis and Celery, plus the two demo APIs.

## Read in this order

| File | What |
| --- | --- |
| [docs/17-team-handoff.md](docs/17-team-handoff.md) | **Status, run, workflow, open tasks** |
| [docs/16-decision-log.md](docs/16-decision-log.md) | **Decisions with reasons and evidence** |
| [openspec/specs/](openspec/specs/) | The specs the code implements; `openspec/changes/` holds active and archived changes |
| [docs/01-flood-research.md](docs/01-flood-research.md) | What happened on 2 Dec 2026, its causes, history and sources |
| [docs/02-hackathon.md](docs/02-hackathon.md) | Rules, deadline, deliverables, judging |
| [docs/05-strategy.md](docs/05-strategy.md) | Why this idea (agent research loop output) |
| [docs/09-fork-plan.md](docs/09-fork-plan.md), [docs/10-transformation-plan.md](docs/10-transformation-plan.md) | Fork decision and how WeatherFall became Mansoub |
| [docs/11-drainage-network-research.md](docs/11-drainage-network-research.md) | Drainage engineering parameters, incl. the Hassan et al. 2022 addendum |
| [docs/12-data-contract.md](docs/12-data-contract.md) | Shape and honesty rules of the network and incident data |
| [docs/13-eval-method.md](docs/13-eval-method.md) | How we evaluate triage on real posts |
| [docs/15-network-engineering-review.md](docs/15-network-engineering-review.md) | Independent engineering review of the network |
| [docs/11-proposal-draft-ar.md](docs/11-proposal-draft-ar.md), [docs/14-demo-video-script.md](docs/14-demo-video-script.md) | Proposal and video script (Arabic) |
| [docs/engineering/skill-workflow.md](docs/engineering/skill-workflow.md) | Engineering workflow for AI coding agents (rules in [AGENTS.md](AGENTS.md)) |

## Hard dates

- **10 Dec 2026:** application deadline (demo video, demo link, proposal, dean-signed endorsement letter)
- 18 Dec: qualified teams announced
- 28–29 Dec: final at the Triumph Luxury Hotel, Cairo

## Credits

Built on [WeatherFall](https://github.com/roberto3554/WeatherFall) (MIT, see `LICENSE`); its original README is in [docs/upstream-weatherfall-README.md](docs/upstream-weatherfall-README.md). The network uses © OpenStreetMap contributors (ODbL) and Copernicus GLO-30 terrain data.
