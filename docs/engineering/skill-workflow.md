# Engineering skill workflow

This is the detailed reference behind [`AGENTS.md`](../../AGENTS.md). Installed 2026-12-08 at project scope.

**Install locations:**
- Canonical: `.agents/skills/<name>/`, read by Codex, Cursor and other agents.
- Claude Code: symlinks in `.claude/skills/<name>`.
- Lockfile: [`skills-lock.json`](../../skills-lock.json), maintained by `npx skills`. To restore: `npx skills install`. To update: `npx skills update -p`.

## Installed skills

| Skill | Upstream (repo @ commit) | Invocation | Use when | Input → output |
| --- | --- | --- | --- | --- |
| `openspec` + `openspec-explore`, `-propose`, `-apply-change`, `-update-change`, `-verify-change`, `-sync-specs`, `-archive-change` | [Fission-AI/OpenSpec](https://github.com/Fission-AI/OpenSpec) CLI **2.3.0** (devDependency) | Model or `/openspec-propose` etc. | Any substantial change. This is the single planning system. | Idea → `openspec/changes/<id>/` (proposal, specs, design, tasks) → implementation → archive |
| `grilling` | mattpocock/skills @ `9169c92` | Model | Unresolved requirements and design decisions | Plan → one question at a time, with a recommended answer → decisions recorded in OpenSpec |
| `codebase-design`, `domain-modeling` | mattpocock/skills @ `9169c92` | Model (companions) | Called by `improve-codebase-architecture`. Also used for glossary and ADR work. | Module vocabulary; `GLOSSARY.md`, `docs/adr/` |
| `improve-codebase-architecture` | mattpocock/skills @ `9169c92` | **User-only** `/improve-codebase-architecture` | Before refactors, when coupling hurts, periodic audits | Codebase → HTML report in `$TMPDIR` → pick a candidate → grill → OpenSpec change |
| `deslop` | cursor/plugins (`cursor-team-kit`) @ `faa9c56` | Model | After implementing or fixing, before review | Branch diff → slop removed with behavior unchanged |
| `thermo-nuclear-code-quality-review` | cursor/plugins (`cursor-team-kit`) @ `faa9c56` | **User-only** | After `deslop`, before completing any substantial change | Spec + diff → findings by severity, with file locations and fixes |
| `create-verification-skill`, `maintain-verification-skill` | cursor/plugins (`pstack`, Claude Code harness variant) @ `faa9c56` | **User-only** | Generating or refreshing the project verification skill | Repo → `verify-mansoub` + feature map |
| **`verify-mansoub`** (generated) | This repo | Model | After every change, before done | Launch → doctor → drive → evidence → cleanup |
| `migrate-oxlint-config` | cloudflare/oxlint-config @ `4dd1bb8` | Model | Re-enabling the temporarily disabled lint rules one per commit | `oxlint.config.ts` → one rule fixed and committed |
| `impeccable` | pbakaus/impeccable @ `e45f324` (**v4.13.1**) | Model | Before any new page or redesign; critique, audit, polish | Brief → visual direction, then critique and audit |
| `better-interface` (+ `better-accessibility`, `-colors`, `-layout`, `-motion`, `-typography`, `-ui`, `-writing`, `interface-review`, `viewport-audit`) | jakubkrehel/skills @ `185cb53` | Model. `interface-review` and `viewport-audit` are **user-only**. | After UI implementation; use `better-interface` first, specialists only for a specific problem | Screen or flow → one ranked report → fixes |
| Emil Kowalski pack: `animate`, `animation-performance`, `break-ui`, `choreograph`, `emil-design-eng`, `find-animation-opportunities`, `fix-layout-shift`, `improve-animations`, `remove-animations`, `review-animations` | emilkowalski/skills @ `f2a50de` | Model. `review-animations` is **user-only**. | Only after layout is settled, and only for motion that communicates state | Component → motion with exact values, reduced-motion respected |

## Deliberate deviations

- **`grill-me`:** the project copy (mattpocock) was removed. It is a one-line stub that calls `grilling`, which is installed. It would also have collided with Abdullah's global `grill-me` (`~/.agents/skills/grill-me`), which is adapted from the same `grilling` skill and adds parallel grillers. So use `grilling` for code decisions, and `/grill-me` (global) for big plan stress tests.
- **`impeccable`:** a global copy exists at **v4.6.0** (`~/.agents/skills/impeccable`, plus its sub-commands such as `audit`, `critique`, `polish` in `~/.claude/skills`). When names collide, Claude Code may prefer the personal skill over the project one. **Pending Abdullah:** update the global copy to 4.13.1, or confirm that this project's copy is used. Until then, check which version loaded (its frontmatter `version`).
- **Oxlint scope:** it lints the frontend JS only. The app is Python plus vanilla JS, so Node is dev tooling only and is not shipped in Docker (see `package.json` description).
- **Python linting:** Ruff is run through `uvx` with no project config and no new dependency. It is the native equivalent for the backend.
- **Who installed what:** a separate agent session did most of the installs (skills, Oxlint baseline, OpenSpec Claude config) before this setup pass. This pass then:
  - re-ran `openspec init` to add the Codex and Cursor targets
  - removed the duplicate `grill-me`
  - generated and proved `verify-mansoub`
  - wrote `AGENTS.md`, `CLAUDE.md`, this file, and the OpenSpec project context

## Execution order and dependencies

1. **Understand.** Read `AGENTS.md` and the relevant `docs/`. Check `openspec list` for active changes. If anything is unresolved, run `grilling`.
2. **Plan.** Run `openspec-propose`. For architecture work, start with `/improve-codebase-architecture`. For UI work, start with `impeccable` to set the direction.
3. **Implement.** Run `openspec-apply-change` in small units, with `npm run lint` and ruff on touched files as you go.
4. **UI refinement.** Run `better-interface`, then Emil skills if there is motion, then `/viewport-audit` for responsive and RTL.
5. **Clean.** Run `deslop` on the diff, then rerun the checks.
6. **Review.** Run `/thermo-nuclear-code-quality-review` in a fresh subagent. Give it the spec and the diff, not a summary.
7. **Verify.** Run `verify-mansoub`, save evidence, then `openspec-verify-change`.
8. **Archive.** Run `openspec-archive-change`, only once verified.

## Quality gates

| Gate | Command | Status at install (2026-12-08) |
| --- | --- | --- |
| Oxlint | `npm run lint` | **Passes.** Exit 0, with 19 rules temporarily off (279 findings at adoption, listed in `oxlint.config.ts`) |
| Ruff | `uvx ruff@0.17.6 check backend` | **Baseline: 171 findings.** The rule is to add no new findings in touched files. |
| Compile | `.venv/bin/python -m compileall -q backend` | **Passes** |
| OpenSpec | `npm run spec:validate` | **Passes**, with no items yet |
| Tests | none upstream | **N/A.** New logic should bring focused tests. |
| Behavior | `verify-mansoub` | **Proven once.** Evidence is in `verification/evidence/2026-12-08-verify-skill-bootstrap/` |

## Verification requirements

- Use the real user path: the UI, or the same public API calls the UI makes.
- Never use mocks as proof of integration.
- Evidence goes in `verification/evidence/` (git-ignored). Never store secrets there.
- Fallback-path runs use an **invalid** `GROQ_API_KEY`. A missing key currently crashes the simulation; this is a known bug.
