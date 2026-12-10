# RESILYX demo requirements and progress

The baseline map below records the existing Mansoub demo at `0344c925bf710b0b7c4b9705717af1778f5d6916`. The progress manifest records the RESILYX demo now under review. See the [baseline](BASELINE.md) and [data inventory](data_inventory.md) for audit evidence and source limitations.

The project blueprint defines the research goals. The end-to-end implementation requirements define the engineering phases and tests. The product and demo requirements define what judges must be able to see. The Codex message illustrates that experience with Port Said, while the product specification selects a bounded Greater Cairo pilot after a coverage and licensing review. The supplied reading list provides candidate sources. The separately referenced `EgyptResilience_Engineering_Requirements.md` was unavailable for this audit.

## Requirement-to-code map at the pinned baseline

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
| M0 Repository baseline | PH-00 | Passed. The [baseline report](BASELINE.md) links the original failure, its correction, and the passing Compose run. |
| M1 Country-pack model | PH-01, PH-02, PH-04 | Synthetic slice implemented. The [country pack](../../backend/resilyx/cairo-synthetic-v1.json) and [validation and simulation](../../backend/resilyx/simulation.py) cover versioned fixture data, provenance, typed service edges, and separate access paths. Public source ingestion remains open. |
| M2 Cairo pilot and simulator | PH-03, PH-05, PH-06 | Synthetic slice implemented. The simulated heat-stress event has causal transitions, seeded backup assumptions, and repair replay. The research area is schematic. An empirical coverage and licensing review remains open. |
| M3 Optimizer and baselines | PH-07 | Synthetic slice implemented. The [planner](../../backend/resilyx/recovery.py) compares B1–B4 on a common schedule grid with independent checks, or returns explicit no-plan reasons. Larger networks and uncertain graph structures remain open. |
| M4 Agent review | PH-08 | Deterministic six-role review implemented in [`review.py`](../../backend/resilyx/review.py). Policies receive planner-visible evidence and emit typed records. B4 is the bounded single-policy fallback. Live LLM evaluation remains open. |
| M5 Evaluation and UI | PH-09, PH-10, PH-11 | Arabic demo and run export implemented in [the UI](../../frontend/resilyx.html). The [API](../../backend/resilyx/api.py) reports common belief draws and separate held-out seed summaries for the same synthetic network. The release benchmark, ablations, and real-world validation remain open. |

The comparison uses synthetic service weights and perturbations of backup durations on a fixed fictional topology. It demonstrates deterministic software behavior and feasibility under the fixture assumptions. The results do not establish the quality of a field response or a measured causal advantage from multi-agent collaboration.
