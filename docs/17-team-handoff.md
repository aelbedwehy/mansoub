# Team handoff: status, how to work, open tasks

> **بالمصري في سطرين:** ده الملف اللي تبدأ منه لو هتكتب كود في المشروع. فيه إيه اللي خلص، وإيه اللي ناقص، وإزاي تشغّل المشروع، وقواعد الشغل. القرارات وأسبابها في [16-decision-log.md](16-decision-log.md)، والـspecs في `openspec/`.

Last updated: 10 Dec 2026, at commit `7d852da` plus this docs commit.

## What exists (verified)

| Area | State | Where |
| --- | --- | --- |
| Triage: Arabic report → place + severity, by rules and by LLM | Done, archived spec | `backend/mansoub/triage.py`, `openspec/specs/report-triage/` |
| Diagnosis: agent with tools, rules guardrail | Done, archived spec | `backend/mansoub/diagnosis.py`, `openspec/specs/incident-diagnosis/` |
| Dispatch: truck plan + Arabic explanation with number guard | Done | `backend/mansoub/dispatch.py`, `openspec/specs/response-dispatch/` |
| Ops room UI: Arabic, RTL, map, replay, live report box, provenance chips | Done, archived spec | `frontend/ops.*`, `openspec/specs/ops-room/` |
| New Cairo network generator + data | Done. Neon's review fixes are applied; Neon has not re-reviewed yet | `tools/network/`, `data/new_cairo/`, `openspec/changes/new-cairo-network/` |
| Independent network checker | All 13 must-pass checks pass; 3 advisory checks fail (disclosed) | `tools/network_review/check_network.py` |
| Evaluation on 27 real posts | Done; the honest numbers are in decision 27 | `backend/mansoub/eval.py`, `data/eval/`, `openspec/changes/report-eval/` |
| Recorded LLM runs for an offline demo | Done; the agent diagnoses LS-CITY-CENTER with no key | `data/llm_cache/demo/` |
| Docker image + compose | Done; built and checked locally | `deploy/` |
| Public demo deployment | **Not done** | see open tasks |
| Cover sheet: one entry linking Ops Room, Scenario Lab, RESILYX in story order | Done (ui-polish P6) | `frontend/home.*`, `/` route in `backend/main.py` |

Tests: `backend` 108 pass. `tools/network` + `backend` with the real network: 124 pass. Ruff is clean on `backend/mansoub` and `tools/`; the 168 warnings left are in old WeatherFall code in `backend/*.py`.

## Run it

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r backend/requirements.txt -r backend/requirements-dev.txt
cd backend && ../.venv/bin/uvicorn main:app --port 8010
# open http://127.0.0.1:8010/ (cover sheet) or http://127.0.0.1:8010/?autoplay=1 (Ops replay)
```

The three LLM modes:

| You want | Set |
| --- | --- |
| No LLM (rules only; always works) | nothing |
| The recorded demo (agent shown, no key, no internet) | `LLM_CACHE_MODE=replay` and `LLM_MODEL='!!cliproxy:claude-sonnet-5-5'` |
| A live LLM | `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` (any OpenAI-compatible endpoint). Add `LLM_CACHE_MODE=record` to save new runs |

Notes:
- The cache key includes the model name, so replay only hits when `LLM_MODEL` is exactly the recorded name.
- Put your settings in a root `.env`. It is gitignored; never commit it, and keep keys out of logs and chat.
- `MANSOUB_DATA_DIR` defaults to `data/new_cairo`; when that is missing, the app falls back to the small test fixture.

Checks to run before you push:

```bash
.venv/bin/python -m pytest -q backend tools/network
MANSOUB_DATA_DIR=data/new_cairo .venv/bin/python -m pytest -q backend
uvx ruff@0.17.6 check backend/mansoub tools
npm run lint            # oxlint for frontend/
npm run spec:validate   # OpenSpec
.venv/bin/python tools/network_review/check_network.py   # after any network change
```

Regenerate the network (needs the raw inputs in `data/raw/`, which are gitignored):

```bash
.venv/bin/python tools/network/build_network.py --out data/new_cairo --offline --no-overpass
```

If you change the network, re-record the demo cache, because the tool results change. The steps are in the decision log (decisions 20–23); ask Abdullah for gateway access.

## How we work

- **Branches and PRs:** branch from `main` (`feat/...`, `fix/...`, `docs/...`), open a PR, and have one teammate review it. Do not push straight to `main` once more than one person is coding.
- **Bigger changes start as an OpenSpec change:** `npm run spec -- new change <name>`, then write the proposal, design, specs and tasks before you write code. Small fixes can skip this. Rules are in [AGENTS.md](../AGENTS.md).
- **Honesty labels are mandatory.** Any New Cairo fact you add needs `provenance` and a `source`. See [12-data-contract.md](12-data-contract.md).
- **Evidence for "done":** screenshots and API outputs go in `verification/evidence/<date>-<topic>/`.
- **If you code with an AI agent,** point it at `AGENTS.md`; `CLAUDE.md` loads the same rules.

## Open tasks

Deadline for the application: **10 Dec 2026**. Final: **28–29 Dec**.

| # | Task | Notes | Suggested owner |
| --- | --- | --- | --- |
| 1 | Deploy the public demo | The Docker image is ready (`deploy/`). Run it in replay mode with no key. The VPS route needs Abdullah's approval | Abdullah |
| 2 | Record the demo video (4:30) | Script: [14-demo-video-script.md](14-demo-video-script.md); record from `/?autoplay=1` | team |
| 3 | Final proposal text | Draft: [11-proposal-draft-ar.md](11-proposal-draft-ar.md); the numbers are already in | team |
| 4 | Dean-signed endorsement letter | Draft: `docs/07-endorsement-letter-ar.*` | Abdullah |
| 5 | Submit the form (video + demo link + proposal + letter) | | Abdullah |
| 6 | Neon re-review of the network fixes, then archive `new-cairo-network` and `report-eval` | `openspec-archive-change` | anyone |
| 7 | Report form that asks for place and depth | The eval shows real posts lack both; this is the strongest next feature | frontend + backend |
| 8 | Route stations along streets instead of spill "teleports" | Neon finding 3 / P2: multi-source Dijkstra, cost L·(1+20·max(0, rise/L)), per docs/15 | backend/GIS |
| 8b | Build stations per district from the sourced cascade (`data/sources/hassan2022_cascade.json`) | Needs district polygons (OSM `place=neighbourhood` or manual tracing from a sourced map). Would replace most of the calibration with sourced topology | backend/GIS |
| 9 | Second incident replay (an older New Cairo flood from news) | Shows the system is not tuned to one day | anyone |
| 10 | Decide on LM-RD-GAN | The Gamal Abdel Nasser axis lies south of the study box, so it is flagged `outside_network`. Either move the box or keep the flag | GIS |
| 11 | Final round | Real photos with an estimated depth, a second city, a resident's opinion | team |

## Map of the repo

```
backend/mansoub/      the Mansoub engine (triage, geo, diagnosis, dispatch, llm, eval, api)
backend/tests/        pytest (fixture network in tests/fixtures/new_cairo)
frontend/ops.*        the ops room (served at /)
tools/network/        network generator (+ unit tests)
tools/network_review/ independent checker
data/new_cairo/       generated network (committed)
data/incidents/       2 Dec replay reports (reconstructed from news)
data/eval/            27 verified posts, AI labels, results
data/llm_cache/demo/  recorded LLM runs for the offline demo
openspec/             specs (synced) and changes (active + archive)
docs/                 research, plans, decisions (read 16 and 17 first)
deploy/               Docker, compose, Caddy snippet
verification/         evidence screenshots and outputs
```
