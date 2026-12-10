# Decision log

Every decision that shaped Mansoub, with the reasoning behind it and the evidence it rests on. Newest decisions are at the bottom of each section. If you change one of these, add a new entry here instead of rewriting the old one.

Format: **Decision**. *Why.* Evidence or where it lives.

## Product and scope

1. **Build an agentic flood operations room for New Cairo, not a general flood map.** *The 2 Dec 2026 flood had a single root cause (City Center lift station partially blocked) that showed up as reports from 3–4 separate places. "Many reports, one cause" is a reasoning problem, which suits an agent with tools.* `docs/01-flood-research.md`, `docs/05-strategy.md`.
2. **Fork WeatherFall (MIT) instead of starting from zero.** *It already had FastAPI, Leaflet, a simulation loop and deploy files; two days were not enough to build all of that.* `docs/09-fork-plan.md`, `docs/10-transformation-plan.md`.
3. **The Miami cascade page stays at `/cascade` but is no longer linked from the ops room.** *It is upstream code we did not need for the demo, so we hid it rather than spend time removing it.*
4. **OpenSpec is the plan.** *One source of truth that both the AI implementers and the reviewers can check against.* `openspec/specs/` (synced), `openspec/changes/` (active and archived).
32. **Add the RESILYX research exercise as the default demo.** The user supplied a phased Greater Cairo specification and approved implementation after the Compose baseline passed. The new demo uses a separate fictional network and retains the original flood replay at `/flood-ops` and `/?autoplay=1`. See the [change record](../openspec/changes/cairo-resilyx-demo/proposal.md) and [baseline](repository/BASELINE.md).
33. **Cover sheet at `/` connects the three pages; RESILYX stays at `/resilyx`.** *Judges need one entry that connects the pages in story order (Ops Room replay, Scenario Lab, RESILYX) instead of landing on one of them; `/?autoplay=1` still serves the Ops replay for the demo video.* `frontend/home.*`. Supersedes the default-route choice in decision 32.

## Honesty rules

5. **Every record carries `provenance`: `sourced`, `derived`, `assumed`, `calibrated`, or `reconstructed`.** *The real drainage network is not public. The only way to show a believable network without lying is to label every element.* `docs/12-data-contract.md`, provenance chips in `frontend/ops.*`.
6. **The 8 incident reports are `reconstructed` from news articles, not real posts.** *Real public posts rarely name a place or a depth, so we could not replay the event from them.* `data/incidents/2026-12-02.json`.
7. **We say out loud when the evidence is against us.** *Example: AUC sits about 74 m above the City Center station, so its flooding is probably local runoff, not sewage backing up.* Checker output I03, proposal section 7.

## Drainage network (`tools/network/`)

8. **Generate a synthetic network from open data instead of hand-drawing one.** *A generator is reproducible and reviewable; a hand drawing is neither.* `tools/network/build_network.py`, `docs/11-drainage-network-research.md`.
9. **Streets come from the Geofabrik Egypt extract, not Overpass.** *Overpass returned 502 / at-capacity all session.* `manifest.json` → inputs.
10. **Terrain comes from Copernicus GLO-30 with a 3×3 minimum filter followed by a 3×3 median.** *Removes the building and tree tops that a surface model includes.*
11. **Station count k = round(30 × area / 250), which gives 8 for the 70.5 km² study box.** *The official account says about 30 stations serve about 250 km². Hassan et al. 2022 independently supports this density: 17 neighborhoods, each with a station, cover 53% of the urbanized area.*
12. **LS-CITY-CENTER is the lowest street node within 1 km of the district office anchor (996 m miss).** *The anchor area has very few mapped drivable streets; the lowest nearby node is where a real lift station would sit.*
13. **Pipes are sized for sanitary peak flow: PF = 1 + 14/(4+√P), plus infiltration, Manning n = 0.013.** *The Opus engineering review (which already quoted part of Hassan et al. 2022) argued that sizing for the full rain load would make the model better than the real network, which fails at a 2-year storm.* The full paper confirms the real system is **combined**, so our capacities are a lower bound. This is recorded in `manifest.system_type`. `docs/15-network-engineering-review.md`.
14. **Disclosed calibration: three stations are routed through LS-CITY-CENTER.** *The uncalibrated network sent every station straight to the treatment plant, which contradicts the official account that the City Center blockage flooded AUC, south of the Police Academy and the Prosecutor area. The rules are:*
    - we never move a landmark or draw a polygon by hand;
    - the uncalibrated result is kept (`footprint_check_uncalibrated`, which fails);
    - the rerouted elements carry `provenance: calibrated`;
    - Hassan et al. 2022 Fig. 11a documents that real New Cairo stations cascade station-to-station, so the pattern itself is real.

    `docs/12-data-contract.md` invariant 4, `manifest.calibration`.
15. **Boundary ties are broken by the lowest catchment id and recorded in `manifest.boundary_ties`.** *Deterministic, and the independent checker honours it.*
16. **The detail layers (every pipe ≤ 60 m and every manhole) load lazily from zoom 15.** *About 17 MB loaded up front froze the page.*
17. **Neon's review fixes (10 Dec).** Changes:
    - catchment holes are now written and honoured by point-in-polygon;
    - the street graph is clipped to the study box;
    - pipe crowns have at least 1 m of cover;
    - force mains carry the cumulative upstream flow;
    - the outputs are deterministic and the generator runs offline;
    - the bare "90" alias is removed, and LM-RD-90 no longer shadows the north and south 90th Street landmarks.

    Commit `7d852da`.

31. **The district pump cascade from Hassan et al. 2022 Fig. 11a is now sourced data.** It lives in `data/sources/hassan2022_cascade.json`, the figure crop is in `docs/sources/`, and `backend/tests/test_sourced_cascade.py` checks it.
    - *The figure shows Ganoub El-Academya Ra'esya (South of the Academy, one of the three flooded areas) pumping straight into Markaz El-Madena (City Center).* So for that area, routing through LS-CITY-CENTER is documented, not just calibrated. The test checks that our network agrees.
    - AUC and the Public Prosecutor area are not labelled in the figure, so their links stay `calibrated`.
    - The Investors area, named only by Masrawy, is downstream of City Center in the figure. A City Center blockage does not back water up into it, which fits the sources disagreeing about it.
    - *Next step, for the final round:* build stations per district from this cascade instead of the k-spread, which would remove most of the calibration.

## Agent and safety

18. **The diagnosis agent proposes and the rules decide.** *An LLM answer is accepted only if it matches the deterministic rule computed over the same tool results. Confidence is min(agent, rules). Otherwise the system falls back to the rules and logs why.* `backend/mansoub/diagnosis.py`.
19. **Diagnosis rule.** A report drains through its catchment's station and every station downstream of it. A station qualifies when it has at least 3 reports from at least 2 places and a share of at least 0.6. The most upstream qualifying station wins.
20. **The tool-call cap is 16 (raised from 12).** *The 2 Dec replay has 8 reports, so it needs 8 `catchment_of` calls plus station checks. A cap of 12 made the agent fall back on the final network.*
21. **The Arabic plan explanation has a number guard.** *Any number that is not in the computed plan is replaced by a fixed template.* `backend/mansoub/dispatch.py`.
22. **The LLM is reached through any OpenAI-compatible endpoint, with cache modes `off`, `record` and `replay`.** *The demo must work with no key and no internet.* Recorded runs live in `data/llm_cache/demo/`.
23. **Replay mode needs only `LLM_MODEL`, not a key.** *Without this, the deployed demo (which has no key) silently fell back to rules.*
24. **Demo LLM: Claude Sonnet through the team's private OpenAI-compatible gateway.** *The Gemini key returned 402 (credits used up).* The gateway URL and key are never committed.

## Evaluation (`backend/mansoub/eval.py`, `docs/13-eval-method.md`)

25. **The test set is 27 real public posts about 2 Dec, each verified verbatim at its public source. 14 were dropped.** `data/eval/verification.csv`, `collection-log.md`.
26. **Two independent AI labellers, Gemini 4 Neon and GPT 6.1 Terra, labelled blind. We say they are AI, not humans.** *There was no time for human labelling.* They agreed on place for 27/27 posts and on severity for 26/27; the disputed post is excluded.
27. **Report the eval honestly.**
    - The results: on 26 posts, the rules scored 100% for place and severity; the LLM scored 100% for place and 96% for severity.
    - Why that is not an achievement: coverage is only 11.5%. 23 posts name no place in the gazetteer, and none states a depth.
    - The finding we present instead: real posts are complaints, not actionable reports. The next step is a report form that asks for place and depth.

## Process (how the AI team worked)

28. **Roles:**
    - Claude (Opus) planned the work, wrote the specs and verified every claim.
    - Muse Spark 1.3 implemented each spec.
    - Gemini 4 Neon reviewed each change, using a different account each time.
    - Opus wrote the independent network checker and the engineering review.
29. **The Grok review panel was rejected.** *It claimed it had written a file it never wrote, and it marked checks VERIFIED without running them. Opus replaced it.*
30. **Every completion claim needs evidence** in `verification/evidence/<date>-<topic>/`.

## Sources worth knowing

- Youm7 and Masrawy, 2 and 4 Dec 2026: the official cause and the flooded areas (URLs in `data/incidents/2026-12-02.json`).
- Hassan, Yassine & Amin (2022), *Water* 14(15):2430, https://doi.org/10.3390/w14152430. New Cairo's real network: combined, with cascading pump stations. Summary in the addendum of `docs/11-drainage-network-research.md`.
