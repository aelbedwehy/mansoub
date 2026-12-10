# Mansoub (tagamoa-flood-ops) — agent rules

This is an agentic flood operations room for New Cairo, built for the AOU AI Summit 2026 hackathon. It is a fork of WeatherFall (MIT, remote `upstream`).

- **Before any work, read:** [README.md](README.md), [docs/17-team-handoff.md](docs/17-team-handoff.md) (status, run, open tasks) and [docs/16-decision-log.md](docs/16-decision-log.md) (why things are the way they are). Do not reverse a logged decision silently; add a new entry instead.
- **Stack:** FastAPI (Python 3.12, `.venv` via `uv`) and a static vanilla-JS/Leaflet frontend in `frontend/`.
- **Node:** used only for dev tooling (OpenSpec, Oxlint).

The full skill workflow is in [docs/engineering/skill-workflow.md](docs/engineering/skill-workflow.md). Load a skill's `SKILL.md` only when its trigger applies. Skills live in `.agents/skills/` and are symlinked into `.claude/skills/`.

## Hard rules

- **OpenSpec is the plan.** Substantial features, architecture, API, DB or seed-model changes, cross-module refactors, and complex bugs go through an OpenSpec change (`openspec/changes/`). Do not write competing `PLAN.md` files. The existing `docs/` research and plans are inputs to changes, not a second plan.
- **Small isolated fixes** can skip OpenSpec: reproduce, apply the minimal fix, run the checks, verify.
- **No completion without evidence.** Run `verify-mansoub` and save proofs to `verification/evidence/<date>-<topic>/`. Never claim a check you did not run. If something is blocked, report it as partially verified.
- **Honesty labels.** Every New Cairo fact in the seed or UI is marked *sourced* (with a source) or *assumed*. Never present assumed data as real.
- **Secrets:** never commit `.env` files or API keys, and never print them in logs or chat.
- **Stay in scope.** Do not commit, push, merge, or deploy unless the human you work for asks. Work on a branch and open a PR; do not push to `main` directly. VPS work follows the global `vps-access` gate.
- **Ask first:** before major architectural changes, destructive operations, or ambiguous product decisions.
- **Language:** reply to the human in their language (the team writes Egyptian Arabic). Code, specs and commits are in English. UI copy is Arabic (RTL).

## Skill routing (default order; skip skills that don't apply)

| Task | Order |
| --- | --- |
| New substantial feature | `grilling` if needed → OpenSpec (`openspec-propose`) → implement (`openspec-apply-change`) → `deslop` → `thermo-nuclear-code-quality-review` → `verify-mansoub` → `openspec-verify-change` → `openspec-archive-change` |
| Ambiguous requirement | `grilling` → OpenSpec |
| New UI page / redesign | `impeccable` (direction) → OpenSpec → implement → `better-interface` → Emil skills (`animate` / `review-animations`) if motion → `deslop` → `verify-mansoub` |
| UI audit | `impeccable` critique → `better-interface` → OpenSpec for substantial fixes → verify |
| Major refactor / tech debt | `improve-codebase-architecture` → `grilling` → OpenSpec → implement → `deslop` → thermo-nuclear → verify |
| Complex bug | reproduce → root cause → OpenSpec → fix → `deslop` → regression test → verify |
| Simple bug | reproduce → minimal fix → lint and tests → verify |
| API change | OpenSpec → implement → `deslop` → thermo-nuclear → API verification (`verify-mansoub`) |
| Code review | `deslop` → `thermo-nuclear-code-quality-review` (fresh subagent; give it the spec and the diff, not a summary) |
| Release / submission | `openspec-verify-change` → review → lint → tests → full `verify-mansoub` run |

**User-only skills** cannot be auto-invoked, so suggest them by name:
- `/improve-codebase-architecture`
- `/thermo-nuclear-code-quality-review`
- `/interface-review`
- `/review-animations`
- `/viewport-audit`
- `/create-verification-skill`
- `/maintain-verification-skill`
- `/grill-me` (Abdullah's global version)

## Quality gates (run what applies)

| Gate | Command | Rule |
| --- | --- | --- |
| JS lint | `npm run lint` (Oxlint + `@cloudflare/oxlint-config`) | Must pass. The baseline turns off 19 rules temporarily (see `oxlint.config.ts`). Re-enable them one per commit. Never add new `off` entries just to pass. |
| Python | `uvx ruff@0.17.6 check <changed .py files>` and `.venv/bin/python -m compileall -q backend` | The baseline has 171 findings across `backend/`. Add no new ones in touched files. |
| Specs | `npm run spec:validate` | Must pass. |
| Behavior | `verify-mansoub` (launch → doctor → drive → evidence → cleanup) | Required before declaring done. |

## Definition of done

Each item is either done or marked N/A:
- Spec accurate
- Implementation matches
- `deslop` done
- Review done and its blockers fixed
- Lint and ruff clean on touched files
- Behavior verified with evidence
- Docs synced
- Change archived

**Final report format:**
- Implementation
- OpenSpec change ID
- Skills used
- Review findings
- Commands run and their results
- Remaining issues
- Status: complete / partially verified / blocked
