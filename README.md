# tagamoa-flood-ops (working name)

AI operations room for urban flooding in New Cairo (التجمع الخامس), built for the AOU **AI Summit 2026 Hackathon** (track: Agentic AI & Autonomous Intelligent Systems).

The project was inspired by the 2 December 2026 flood in the Fifth Settlement, when water reached car seats, and by [WeatherFall](https://github.com/roberto3554/WeatherFall) (a Miami infrastructure cascade simulator).

**Built on [WeatherFall](https://github.com/roberto3554/WeatherFall) (MIT; see `LICENSE`).** Upstream history is kept, and the remote is named `upstream`. The original README is in [docs/upstream-weatherfall-README.md](docs/upstream-weatherfall-README.md).

## Run locally

```
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -r backend/requirements.txt
cd backend && ../.venv/bin/uvicorn main:app --port 8010
```

No database, Redis, or LLM key needed: data goes to `data/mansoub.db`, simulations run in-process, and a missing `GROQ_API_KEY` takes the deterministic fallback.

## Read in this order

| File | What |
| --- | --- |
| [docs/01-flood-research.md](docs/01-flood-research.md) | What happened on 2 Dec 2026, its causes, history and sources |
| [docs/02-hackathon.md](docs/02-hackathon.md) | Rules, deadline, deliverables, judging, prizes |
| [docs/03-weatherfall-reference.md](docs/03-weatherfall-reference.md) | What the reference repo does and what we take or avoid |
| [docs/04-rubric.md](docs/04-rubric.md) | The 100-point rubric used to score our strategy |
| [docs/05-strategy.md](docs/05-strategy.md) | **The focus plan: what exactly we build and why** (output of the agent research loop) |
| [docs/06-research-loop-log.md](docs/06-research-loop-log.md) | Each loop round's score and gaps |
| [docs/07-endorsement-letter-ar.pdf](docs/07-endorsement-letter-ar.pdf) | Draft faculty endorsement letter (Arabic) |
| [docs/08-agent-research-raw.md](docs/08-agent-research-raw.md) | Raw agent research |
| [docs/09-fork-plan.md](docs/09-fork-plan.md) | **PM decision: fork WeatherFall, what to keep/cut/add, stack, 2-day plan** |
| [docs/10-transformation-plan.md](docs/10-transformation-plan.md) | **Concept mapping fork → flood ops room + step-by-step build** |
| [docs/engineering/skill-workflow.md](docs/engineering/skill-workflow.md) | **Engineering workflow: skills, OpenSpec, quality gates, verification** (rules in [AGENTS.md](AGENTS.md)) |

## Hard dates

- **10 Dec 2026: application deadline** (demo video, demo link, proposal, dean-signed endorsement letter)
- 18 Dec: qualified teams announced
- 28–29 Dec: final at the Triumph Luxury Hotel, Cairo
