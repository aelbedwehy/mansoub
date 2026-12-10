# RESILYX demo requirements and progress

This audit maps the EgyptResilience requirements supplied for RESILYX to the existing Mansoub demo at `0344c925bf710b0b7c4b9705717af1778f5d6916`. See the [baseline](BASELINE.md) and [data inventory](data_inventory.md) for evidence and limitations.

The project blueprint defines the research goals. The end-to-end implementation requirements define the engineering phases and tests. The product and demo requirements define what judges must be able to see. The Codex message illustrates that experience with Port Said, while the product specification selects a bounded Greater Cairo pilot after a coverage and licensing review. The supplied reading list provides candidate sources. The separately referenced `EgyptResilience_Engineering_Requirements.md` was unavailable for this audit.

## Requirement-to-code map

“Implemented” means the current behavior satisfies the named requirement within the stated scope. “Partial” means there is related code with an outstanding acceptance criterion. “Missing” means the required behavior has no implementation in the audited scope. “Blocked” records an unmet dependency.

| Requirement | Status | Existing code and remaining acceptance criteria |
| --- | --- | --- |
| REQ-001 Country and region configuration | Missing | [`backend/mansoub/data.py`](../../backend/mansoub/data.py) loads a fixed New Cairo drainage dataset with a test-fixture fallback. There is no versioned country or region-pack contract. |
| REQ-002 Provenance registry | Partial | [`data/new_cairo/manifest.json`](../../data/new_cairo/manifest.json) and [`docs/12-data-contract.md`](../12-data-contract.md) document source and model labels. The proposed registry needs record-level licensing, lineage, explicit unknowns, and a documented mapping of the existing labels. |
| REQ-003 Typed dependency graph | Partial | [`backend/mansoub/geo.py`](../../backend/mansoub/geo.py) handles drainage relationships. The typed multi-sector service graph and independent transportation graph are missing. |
| REQ-004 Graph validation | Partial | The [drainage checker](../../tools/network_review/check_network.py) and [legacy validator](../../backend/validator.py) check their own models. The Cairo service graph requires validation of typed edges, missing endpoints, cycles, and provenance. |
| REQ-005 Scenario input | Partial | The Cairo UI replays a fixed flood incident through [`backend/mansoub/api.py`](../../backend/mansoub/api.py). The Cairo pilot requires validated scenario controls, horizon, constraints, version, and seed. |
| REQ-006 Hazard exposure | Missing | Geographic report lookup and catchment assignment do not establish a scenario-driven exposure model. The modeled Cairo pilot needs a documented exposure calculation. |
| REQ-007 Discrete-event simulation | Partial | [`backend/worker.py`](../../backend/worker.py) supports the separate legacy cascade experience at `/cascade`. The Cairo flood replay does not run that engine. The pilot requires a deterministic causal state-transition trace tied to its own graph. |
| REQ-008 Recovery action catalog | Partial | [`backend/mansoub/dispatch.py`](../../backend/mansoub/dispatch.py) produces a modeled flood dispatch suggestion. A versioned catalog for simulation and plan replay is missing. |
| REQ-009 Optimization and independent feasibility | Missing | The existing dispatch logic supplies one suggestion. The pilot needs candidate schedules, independent checks of crew, access, budget and timing, plus explicit results for infeasible cases. |
| REQ-010 Structured agent proposals | Partial | [`backend/mansoub/diagnosis.py`](../../backend/mansoub/diagnosis.py) contains tool-based diagnosis and deterministic validation. The six-role review loop, typed proposals and objections, and belief-only access remain to be verified in the pilot. |
| REQ-011 Deterministic fallback | Partial | [`backend/mansoub/llm.py`](../../backend/mansoub/llm.py) and the diagnosis code support key-free flood replay. The same acceptance evidence is needed for the pilot simulator, optimizer, and bounded agent review. |
| REQ-012 Comparable recovery baselines | Missing | The existing evaluation measures report triage. B1 greedy, B2 optimizer, B3 robust optimizer, and B4 single agent need common seeds, constraints, and plan metrics. |
| REQ-013 Run audit and replay | Partial | [`data/incidents/`](../../data/incidents/) and replay responses support the flood demo. The pilot needs versioned input and output manifests, seed, causal evidence, agent source, and one shared run ID. |
| REQ-014 Dashboard | Partial | [`frontend/ops.html`](../../frontend/ops.html) and [`frontend/ops.js`](../../frontend/ops.js) provide the Arabic flood ops room. The pilot needs a linked map, dependency graph, simulation timeline, agent feed, recovery comparison, and clear assumptions. |
| REQ-015 Run evidence and reports | Missing | A pilot run must export its assumptions, trace, agent records, evaluated plans, and limitations. Existing documentation and triage evaluation are supporting materials. |
| REQ-016 Region portability | Blocked | Requires the country-pack contract and a separately validated fixture. Existing Miami and New Cairo entry points use different data and workflows. |

## Progress manifest

| Gate | Engineering phases | Status and evidence |
| --- | --- | --- |
| M0 Repository baseline | PH-00 | See the [baseline run and open checks](BASELINE.md). The existing Mansoub `clean-base` change established its flood prototype, and this audit establishes the starting point for the supplied RESILYX requirements. |
| M1 Country-pack model | PH-01, PH-02, PH-04 | Awaiting the M0 gate decision. Acceptance covers schemas, provenance, separate service and access edges, and import validation. |
| M2 Cairo pilot and simulator | PH-03, PH-05, PH-06 | Pending. Includes a coverage and licensing decision, synthetic operational parameters, and a reproducible, causally traceable heatwave scenario. |
| M3 Optimizer and baselines | PH-07 | Pending. Includes feasible or explicitly infeasible plans and matched B1–B4 comparisons. |
| M4 Agent review | PH-08 | Pending. Includes six roles, evidence, bounded review, and deterministic fallback. |
| M5 Evaluation and UI | PH-09, PH-10, PH-11 | Pending. Includes a complete UI run, exported evidence, evaluation, and reproducible release instructions. |
