# Reference: WeatherFall

Repo: https://github.com/roberto3554/WeatherFall (MIT). We read its code on 2026-12-08 and did not run it.

## What it is

WeatherFall is a climate-hazard cascade simulator for Miami's critical infrastructure.

- **Discrete-event simulation** (`backend/worker.py`, `heapq`, clock starts at T+00:00). A hazard hits an epicenter node, and downstream facilities fall back to battery or UPS with a deadline. A repair crew that reroutes supply before the deadline brings the node back ONLINE and the crew returns to the pool. If no crew arrives in time, the node goes OFFLINE and the failure cascades.
- **Multi-agent "Crisis Committee"** (`backend/agent.py`). Engineering, Social (SVI and population), and Finance agents are prompted in parallel through `asyncio.gather` on Groq. A Supervisor then issues a binding 20-word verdict and a recovery command. If the LLM fails, a deterministic fallback (2D knapsack over budget and crews) takes over.
- **NetworkX validator** (`backend/validator.py`). It detects cycles, orphaned lifelines, and capacity bottlenecks, and blocks the simulation when it finds critical errors.
- **Frontend.** Leaflet/OSM map, a live timeline of the agents' debate, an Intro.js tour, and PDF export.
- **Stack.** FastAPI, PostgreSQL, Redis, Celery, Docker, and Traefik.

## Our read

- The project is polished. All of the latest 50 commits are dated 7–9 Oct 2026, so it looks like a hackathon or portfolio build, likely AI-assisted. It has **no tests**, and `scikit-learn` is listed as a dependency but never used.
- **Weakness:** it is a demo, not a tool. Its debate is LLM theatre over a hand-seeded graph, and it never checks its results against a real event.

## Take or avoid

- **Take the ideas:** a deadline-driven cascade, a committee of agents with conflicting objectives, a deterministic fallback, and a timeline that makes the reasoning visible.
- **Avoid copying the code.** The MIT license allows it, but judges who recognize it would see the work as unoriginal. We write our own and credit WeatherFall as inspiration if we cite it.
- **Do better:** anchor the system on a **real, recent local event** (2 Dec), **validate it against what actually happened**, use real tools (weather, terrain, roads, citizen photos), and talk to users in Arabic.
