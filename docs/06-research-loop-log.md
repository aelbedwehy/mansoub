# Research loop log (2026-12-08)

Setup: 4 research agents, then 3 competing drafts, then 1 synthesis, then a harsh judge loop (max 3 rounds, target 90). Rubric: 04-rubric.md.

**Network failures:** research:data, research:impact, and all 3 drafts failed with `ENOTFOUND`. Synthesis used only the judging and agentic research. Gap-research agents later covered data checks (Open-Meteo, GLO-30 tile, Youm7/Masrawy).

| Round | Score | Note |
|---|---|---|
| 1 | 68 | synthesis |
| 2 | 68 | revise after gap research |
| 3 | 61 | revision drifted into a news-contradiction checker; worse |


## judge:r1 — 68/100

| Criterion | Score | Reason | Best fix |
|---|---|---|---|
| Innovation | 10/14 | Evidence-to-dispatch framing is sensible, but photo-to-depth via a multimodal LLM plus a pump optimizer is a recombination of known pieces (PetaBencana-style reports, VLM depth, OR-Tools). The 'nothing closes the loop' claim is admitted to be the author's judgment. The wow moment depends on the riskiest tool. | Pick one genuinely new moment that works with no vision dependence, e.g. 'reported-response vs optimized dispatch' replayed on the real 2 Dec hotspots with a measured delta, and make the photo a bonus. |
| Technical excellence and AI methodology | 17/24 | Architecture is credible: typed tools, deterministic backbone, trace, fallback, failure injection, ablation. But the LLM is boxed in by the optimizer ('final plan is the optimizer output'), so the agentic value is thin and the ablation may show no gain. Evaluation is largely circular (own simplified exposure model, assumed pump sites, 4 news hotspots as ground truth). Verified: Open-Meteo archive for 2 Dec at New Cairo peaks at only 0.6 mm/h, so the rainfall tool cannot reproduce the event. | Define one case where the agent must beat the pure optimizer (e.g. conflicting or unverified reports, closed roads), and build the evaluation around it. Drop Open-Meteo as 'the rain tool' and state a scenario hyetograph as the input. |
| Real-world impact | 8/12 | User is named (New Cairo City Authority ops room) and the pain numbers come from docs/01 (journalistic, labelled). But the adoption path is generic ('decision support in an existing ops room'). The PetaBencana adoption analogy is thin. I fetched the Telegraph Misr article cited in docs/01 and it gives no pump count or Air Force Hospital mention, so the '~15 pumps' title card is not supported by that source (it may be in another source I did not open). | Tie each headline number to the exact article that states it, and add one concrete adoption step (a named contact or a mock letter from an ops-room engineer). Remove the title-card pump count if no source states it. |
| Scalability | 5/7 | District config file, plus open global data (Copernicus DEM 30 m, OSM, Open-Meteo) is a fair story. But 'a second district proved' is a stretch item for 28 Dec. Hazard generalization (not just floods) is not addressed. Verified: GLO-30 is a free 30 m surface model, but the registry page notes some country tiles are not yet released and I did not check Egypt coverage. | Confirm GLO-30 tiles for Egypt in the first hour. Show a second district (e.g. Maadi or Alexandria) running from the config in the video itself. |
| UX and presentation | 10/13 | Scripted 5-minute outline and a 30-second hook, Arabic RTL, trace panel. But the first 30 s depends on photo-to-depth, which the plan itself says may be cut at hour 24. The 5-minute video tries to include a hook, walkthrough, failure injection, evidence, a live judge input and a close, which is too dense. The 'live judge input' is not part of a submitted video. | Script the 30 s hook so it works on the fallback path (map plus replay plus pump re-assignment). Cut the video to three beats: problem, one live decision with trace, one honest number. |
| Feasibility | 6/12 | About 40 h for 5 data tools, a vision tool plus test set, an agent loop, an optimizer, a baselines harness, repeated-run evaluation, an Arabic RTL UI, hosting, video and proposal is not credible, and the endorsement letter, mentor and team are still open items in docs/02. Data feasibility is mixed. The Open-Meteo archive is hourly only at 0.25 deg ERA5 or 0.1 deg ERA5-Land, and minutely_15 is interpolated hourly outside Central Europe and North America (verified). The proposal's unverified items (OSM completeness, pump locations, Gemini quotas, DEM hotspot detection) are not yet gated. A cut list does exist. | Cut the submitted demo to: scenario rain input, a hotspot list, OSM routing plus OR-Tools, an LLM trace and an Arabic UI. Defer the vision tool, ablation and second district to the finals phase. Run the Open-Meteo, DEM and OSM checks in hour 1 and tell the team. |
| Evidence quality | 5/8 | Honest about UNVERIFIED items, and several claims checked out: hackathon page theme, weights, prizes and partners; PetaBencana 'second opinion' and hoax quote; MAST paper; Copernicus 30 m DSM; AOU Egypt 2023 GDSC Solutions Challenge mentions SDGs. But the author did no new research and left many items unchecked. The Open-Meteo claim ('minutely_15 and hourly precipitation') hides that it is interpolated for Egypt. The official Gemini rate-limit page gives no Flash free-tier numbers, so the quota plan rests on third-party blogs. Many cited papers and 2026 URLs are abstract-level or search-summary only. | Verify or delete every UNVERIFIED item before submission, and correct the Open-Meteo description (hourly, 0.1 to 0.25 deg, 2 Dec peak 0.6 mm/h). |
| Originality vs. WeatherFall | 4/5 | Clearly different: real local event, real tools, Arabic, an evaluation step, no code reuse. Remaining risk: the 'agent plus optimizer plus deterministic fallback plus trace' pattern is close to WeatherFall's own design (LLM committee plus knapsack fallback), and the strategy's own differentiator, validation against reality, is weak (4 news hotspots). | State the three real differences explicitly in the proposal (real event replay, evidence verification, ops-room integration), and make the validation against the 2 Dec hotspots honest but visible. |
| Focus | 3/5 | One thesis and a 'do not build' list exist, but the plan carries a hero plus fallback hero, four tests plus an ablation, failure injection, a district swap, live judge input, a citizen channel and prize targeting for two special awards. That is a lot of surface for 40 h. | Name one hero (replay with verified dispatch), one number (flooded road-minutes vs the reported-response baseline) and cut everything else to the post-qualification list. |

**Top gaps:**
- Feasibility: scope far exceeds about 40 h for 3-5 students whose team, mentor and dean-signed endorsement letter are still unresolved. Cut the 10 Dec demo to the replay, routing, optimizer, trace and Arabic UI.
- The rainfall tool does not support the story. Open-Meteo archive for 2 Dec at New Cairo shows a peak of only 0.6 mm/h (verified by query), hourly only, at roughly 11-25 km grid. A reanalysis showing 'no flood' will undercut the demo, and minutely_15 is interpolated outside Central Europe and North America.
- The agent is bounded by the optimizer so its added value is unproven, and the evaluation is largely self-referential (assumed pump sites, own exposure model, 4 journalistic hotspots). Define a case where the LLM agent demonstrably beats the pure optimizer.
- The hero moment (photo-to-depth with a multimodal LLM) is the riskiest piece and has no accuracy evidence on Egyptian scenes. The 30 s hook must work on the fallback path.
- Evidence gaps: the '~15 pumps' title-card number was not found in the Telegraph Misr article I checked (it may be in another source), and the Gemini free-tier quotas rest on third-party blogs because the official page lists no Flash numbers.
- Focus: too many parallel features (failure injection, ablation, district swap, live judge input, citizen channel, two special prizes).

**Unverified:**
- Flood Hub urban flash-flood product at about 20 km, and any Egypt coverage (not checked by me; the strategy itself marks it UNVERIFIED)
- 'About 15 pumps' and 'Air Force Hospital area' (not in the Telegraph Misr article I fetched; docs/01 attributes them to other sources I did not open, e.g. Cabinet Media Centre)
- Copernicus GLO-30 tile availability for the New Cairo area (the registry notes some country tiles are not released)
- OSM completeness in the Fifth Settlement and any public source for pump, lift station or inlet locations
- Whether the DEM sink analysis will rank 90th St and the Air Force Hospital low point in the top-N
- Gemini Flash free-tier limits and the Groq 100 requests per day from 14 Dec claim (third-party blogs only)
- STURM-FloodDepth, DeepFlood and other vision accuracy figures (about 10 cm, about 30 cm, about 12 in) and dataset downloadability
- DORA, GeoDisaster, TRACE and Arabic LLM benchmark papers (2026 arXiv and ACL links not opened by me)
- Waze, Norfolk, FloodTags and ITIDA/EUI hackathon winner details (the strategy itself marks them UNVERIFIED)
- The proposal template inside the Google Form and the AOU judge list or past winners

## judge:r2 — 68/100

| Criterion | Score | Reason | Best fix |
|---|---|---|---|
| Innovation | 9/14 | Verifying conflicting reports before dispatch is a sensible angle, but the payoff is a counter dropping on a self-built synthetic scenario. It is not a clear wow. PetaBencana already treats the tool as a 'second opinion' (restofworld.org/2021/hi-im-disaster-bot/, quote verified). | Make the wow a visible, checkable moment, such as a real 2 Dec conflict (city authority 'stations ready' vs the ministry's admitted lift-station fault) that the agent catches live. Use that instead of a synthetic counter. |
| Technical excellence and AI methodology | 16/24 | Good structure: typed tools, a deterministic backbone, a trace and a fallback. But the evaluation is circular. The corruptions are injected by us, and the verifier checks them against the same OSM/DEM and flood model that define ground truth, so it wins by construction. The 'agent' is mostly deterministic cross-checks with an LLM narrating. The demo plays a recorded trace, so it does not show live agency. The 2 Dec 'replay' has no depth ground truth, only journalistic hotspots. The causal story (a blocked City Center lift station caused backflow, per Youm7) is hydraulics, not terrain sinks, which weakens the DEM tool. | Add one non-circular check. Use a held-out real conflicting-report set, for example the actual conflict between the 15-machines/'stations ready' statement and the ministry's fault statement. Or let the LLM do something a rule cannot, such as free-text Arabic report triage. Run at least some of the trace live. |
| Real-world impact | 8/12 | The user is named (New Cairo City Authority, Housing Ministry utilities). The sourced numbers are real: 15 machines, and 40+ machines with 25 suction trucks, 12 pumps and about 30 stations (Youm7 articles, content verified). The adoption path is only a mock letter, and no pain figure is quantified beyond the Lbraly headline '20 to 100 minutes' (title verified, body not read). | Get one real contact (a city authority or utilities engineer, or a resident group) for a short quote. Or quantify a sourced pain metric, such as the number of affected areas from the ministry statement. |
| Scalability | 4/7 | A district config file plus global open data (GLO-30 tile verified 200) is plausible. The second district is deferred and untested, and OSM completeness is UNVERIFIED. | Run a second bbox through the pipeline before 10 Dec, even if rough. Then say 'two districts from config' with proof. |
| UX and presentation | 10/13 | A three-beat script, a hook in the first 30 s, Arabic RTL and a trace panel are all specified. The first 30 s shows machines 'assumed' and a synthetic counter, which a judge may read as staged. The Arabic-first claim is unproven until the UI exists. | Open with a real map frame and a real quote from 2 Dec, then show the agent catching a real conflict. Mark the simulated numbers on screen. |
| Feasibility | 7/12 | The team, the mentor and the dean's letter are all still open. Per docs/02 the team needs 3-5 members, a PhD or TA mentor and a dean-signed letter by 10 Dec, and the strategy admits this is the critical path. The scope in 40 h is heavy: OSM graph, DEM sinks, OR-Tools, verifier, a 20-seed harness, a hosted URL, RTL UI and a video. OSM completeness and the DEM-ranking outcome are unknown. Overpass is reported blocked, though I could not test that. The Gemini quota is unconfirmed. A cut list exists. Verified: the GLO-30 tile returns HTTP 200 and Geofabrik responds (301). | Confirm team, mentor and letter today. Cut the DEM sink step (use the manual hotspot list). Use one fixed OSM extract. Drop OR-Tools for a greedy allocator unless the gate passes in hour 1. |
| Evidence quality | 6/8 | Many claims verified by me. Youm7: 15 machines, Air Force Hospital and 90th N/S, and 40+ machines with 25 suction trucks, 12 pumps, about 30 stations and a partial blockage cleared in about 1 h. Open-Meteo: ERA5 peak 0.4 mm/h at 03-04 and IFS peak 0.6 mm/h at 04:00. FloodVision: MAE 8.75 cm on 654 New York images. STURM: CC-BY-4.0, 175.76 MB. The 'second opinion' quote. The hackathon page. Errors found: (1) the video beat 'Youm7 says no fault, 12 pumps running vs Masrawy fault' is wrong, because the same Youm7 article quotes the deputy minister saying 'عطل طارئ' and about an hour to clear. The real conflict is the city authority's 'stations ready' vs the ministry. (2) The Youm7 15-machines article does not mention Gamal Abdel Nasser (grep found none). (3) The ministry's own four areas (south of the Academy, Air Force Hospital, Attorney General area, in front of AUC) differ from the strategy's four hotspots. (4) The Flood Hub 20 km page did not render for me, and the 'hoax' reference on info.petabencana.id/200228 only matched a Kumparan link. | Fix the conflict attribution, which is the demo's hook, using the exact Youm7 quotes. Use the ministry's four named areas as the hotspot list. Drop the Flood Hub and 'hoax' lines. |
| Originality vs. WeatherFall | 4/5 | The differences are real: a real-event replay, evidence verification, OSM routing and Arabic. The strategy states WeatherFall is only inspiration. WeatherFall was read by an earlier session, not re-read here (docs/03 is the only source). | Add a one-line side-by-side in the proposal. Cite the WeatherFall repo as inspiration. |
| Focus | 4/5 | There is one thesis, one number and an explicit do-not-build list. The three-arm test, the photo-to-depth bonus, the DEM secondary slide and the second district still blur it a little. | Drop the photo and secondary-slide items from the submitted material entirely. Keep only the verified-dispatch story. |

**Top gaps:**
- Circular evaluation: the corruptions, the ground truth and the verifier all come from our own model, so 'agent beats optimizer' holds by construction. A judge will notice. The 2 Dec 'replay' has no depth ground truth.
- Team, mentor and dean-signed letter are unresolved with about 40 h left. This blocks submission regardless of code.
- Wrong attribution in the hook: Youm7 does not say 'no fault'. Its deputy-minister article says an emergency fault and about 1 h to clear. The real conflict is the city authority's 'stations ready' vs the ministry. The Youm7 15-machines article also does not mention Gamal Abdel Nasser.
- The causal story (a blocked City Center lift station, backflow into 4 areas per the ministry) is not terrain or rain driven, so the DEM sink ranking may not match. Machine start sites are assumed.
- The LLM's added value is thin and the demo relies on a recorded trace. 'Agentic' reads as rule-based verification plus narration.
- Scope in 40 h is heavy for a team that is not yet formed. The OSM completeness and Gemini quota gates are still open.

**Unverified:**
- Flood Hub 20 km coverage claim: support.google.com/flood-hub/answer/16811681 returned no readable text to curl (JS-rendered), so unverified by me.
- Masrawy article body (about 1 h downtime, 'عطل'): only the headline 'تعطل محطة واحدة من 30 محطة رفع' was confirmed. The 1 h figure is confirmed via Youm7, not Masrawy.
- info.petabencana.id/200228 'hoax risk': only a Kumparan hoaxbuster link matched. The restofworld 'second opinion' quote is verified.
- Open-Meteo minutely_15 'repackaged hourly for Egypt': my grep of the docs did not confirm this.
- Lbraly '20 to 100 minutes': the page title is verified, the resident quote in the body was not read.
- Telegraph Misr 302190 (90th and Gamal Abdel Nasser axes) was not fetched. The 302279 page was only partly confirmed (2018 recurrence yes, 15 machines and the Administrative Control Authority findings not seen in the snippet).
- Overpass IP block, OSM completeness for the Fifth Settlement, the DEM sink ranking of the hotspots, and the Gemini/Groq free-tier limits: all untested, as the strategy itself says.
- AOU proposal template contents and the judging panel: not visible without a Google login (docs/02 says unseen).
- WeatherFall details: relied on docs/03 only, repo not re-read.
- Verified by me: Youm7 15 machines, 40+ machines/25 trucks/12 pumps/about 30 stations/partial blockage; ERA5 and IFS hourly values; GLO-30 N30 E031 tile HTTP 200 (copernicus-dem-30m.s3.amazonaws.com); FloodVision MAE 8.75 cm (arxiv.org/abs/2509.04772); STURM CC-BY-4.0 and 175,762,528 bytes (zenodo.org/records/14833532); hackathon page dates and deliverables, with 'Artificial Intelligence for Sustainable Innovation' present alongside the summit title 'Esports, Gaming, and AI-Driven Innovation' (arabou.edu.kw/AI-summit-2026/hackathon.html).

## judge:r3 — 61/100

| Criterion | Score | Reason | Best fix |
|---|---|---|---|
| Innovation | 8/14 | Real timestamped conflicting official statements is a credible, locally grounded hook. But the wow is 'paste two articles, get a flagged contradiction', which reads as an LLM fact-check or claim-extraction demo, not an operations room. The 14:30 'stations ready' vs 21:43 'undisclosed fault' pair is a weak contradiction, since readiness is not refuted by a later fault. The strongest real conflict is Youm7 21:41 'عطل طارئ' vs EgyIn 00:45 'لم تتعرض لأي أعطال فنية', and EgyIn is only a paraphrase. | Build the hook on the strongest verified conflict (Masrawy 3089147 / Youm7 7641201 'fault' vs EgyIn 164385 'no technical fault'), not on the 14:30 vs 21:43 pair. Show the conflict changing the dispatch plan on screen. |
| Technical excellence and AI methodology | 14/24 | The non-LLM backbone is solid (OSM graph, allocator, fallback). The evaluation idea is honest, with a frozen set and a rule baseline. But the agency is thin. The claim extractor is a structured-extraction call, and the reconciler has three trivial tools (get_claims, compare, check_route). The dispatch step is deterministic and decoupled from the conflicts, so the agent plans nothing and acts on nothing. The eval is weak: the sources are about 7 articles about one incident, so 15-25 statements give a handful of conflicting pairs and P/R is statistically meaningless. Prompts are iterated hours 10-20 'on the frozen set', which is leakage unless a separate dev split exists. The labeller is the author. The LLM-vs-regex win is expected, not measured. | Close the loop: the reconciler's conflict output must change the allocator input (e.g. station status uncertain, so route to verify first or hold machines). Use a dev/test split of the statements, and label with at least 2 people. Report counts of conflicting pairs, not only P/R. |
| Real-world impact | 6/12 | The sourced numbers check out (4 areas, 1 of about 30 stations, 12 pumps, 1 h, 40+ machines with 25 suction trucks, delayed reporting named as aggravating). But the named users (New Cairo City Authority ops room, Housing Ministry utilities) were never contacted, so the adoption path is a mock letter. The tool addresses information consistency in ministry communications, and a ministry is unlikely to adopt a system that flags its own statements as contradictory. The pain is real but the user-to-product link is speculative. | Reframe the user as an operator who receives mixed field and official reports (a duty officer or resident-liaison desk). Add one realistic adoption step and a named pilot ask, clearly marked as not yet contacted. |
| Scalability | 3/7 | One incident, one district, and the second district is 'config-driven (untested)'. The claim extractor generalizes to other Arabic text in principle, but nothing is shown. A single Egypt PBF is only a data-availability point. | Before 10 Dec, run the extractor and reconciler on a second incident (e.g. the 2018 New Cairo case from Telegraph Misr 302279, or 2020) and show it working. That is cheap, because it is only text. |
| UX and presentation | 9/13 | The script is timed, with a 30 s hook of real map and real quotes, an Arabic RTL UI and the 'simulated' badge. Good honesty. But the visual payoff in the first 30 s is text and quotes, not a dynamic map. The live 'paste 2 articles' step depends on an LLM quota that is UNVERIFIED. Arabic-first is plausible. | Make the first 8 s animate: the four areas pulse on the map and the two conflicting quotes link to pins. Have the live step run on a cached response as a hard backup. |
| Feasibility | 6/12 | There is no team yet, no mentor and no signed letter, and these gate submission. The strategy admits this. The build plan (map UI, RTL, graph, allocator, extractor, reconciler, eval, hosting, video) in 40 h is credible only with 4 working people, which the 'Fastest legal team' note does not yet provide. The Geofabrik PBF is confirmed free (179,420,897 bytes), but OSM completeness for the Fifth Settlement and the Gemini quota are UNVERIFIED. The cut list is good. | Resolve the team, TA mentor and letter first, with a named person for each by hour 6. Get the Gemini quota and the OSM count in the first 30 min, and cut the scope further if the road graph is thin. |
| Evidence quality | 7/8 | I verified the following. (1) Hackathon page: the 10 Dec deadline, the dean or authorized delegate with no stamp, the mentor PhD or TA, max 2 teams per faculty, the 20/20/20 weights, and both theme lines. (2) Geofabrik: redirect to egypt-261207.osm.pbf, 179,420,897 bytes, Last-Modified 7 Dec. (3) ERA5: 0.4 mm at 03:00 and 04:00 on 2 Dec, 1.1 mm total over 1-3 Dec. (4) Youm7 7640718: 14:30, 'جاهزية محطات الصرف', 15 معدة, the Air Force Hospital (المستشفى الجوي) area. (5) Youm7 7641201: 21:41, عطل طارئ, 1 of about 30 stations, 1 h, 12 طلمبة, 40+ معدة incl. 25 suction trucks. (6) EgyIn 164385: 'لم تتعرض لأي أعطال فنية', 12 pumps, and the 'حي النائب العام' area. (7) Masrawy 3089147: the four areas (جنوب الأكاديمية, المستثمرين, أمام الجامعة الأمريكية, تقاطع النائب العام), the 1 h fault, and delayed reporting to the relevant bodies, traffic and Interior. (8) Masrawy 3088216: 21:43 and 'انتقدت الوزيرة عدم الإعلان عن وجود عطل'. (9) Telegraph Misr 302190 names the Gamal Abdel Nasser axis. (10) Telegraph Misr 302279: the 2018 case with the Administrative Control Authority. (11) RestOfWorld: 'second opinion' quote. (12) WeatherFall: MIT license, pushed 2026-10-09. (13) GLO-30 N30 E031 returns HTTP 200. Not verified: the ~07:00 spokesman time, the 'غياب التنسيق' wording, the 17:23 removal timestamp, 00:45 for EgyIn, and the Almal page. Correction against the strategy: 'ارتدت/ارتداد المياه' IS verbatim in Masrawy 3089147 ('أدى إلى ارتداد المياه وظهورها في الشوارع'), so the 'UNVERIFIED, do not quote' note is over-cautious. 'Housing Minister' is a woman (وزيرة), so the strategy's masculine wording is a minor slip. | Verify the remaining timestamps (07:00, 00:45, 17:23) and the Almal quote on the page, and fix the backflow note. Check that the 'Omran / Youm7 21:41' item is not mislabeled. |
| Originality vs. WeatherFall | 4/5 | The difference is clear and defensible: real statements, evidence reconciliation, no shared code. The proposal line is fair. The 'ops room' framing still echoes WeatherFall's committee and map-and-timeline UI. | Drop the 'operations room' label for 'incident verification desk' so the product reads as a different category. |
| Focus | 4/5 | One thesis, a hero feature, and a long explicit 'do NOT build' list. But the pitch carries two products, a claim verifier and a dispatch optimizer, that are only loosely joined. | Choose the verifier as the product and make dispatch a thin consequence of it. |

**Top gaps:**
- The agent is not very agentic: the conflict output does not drive dispatch, so the 'plan, call tools, act' loop is not shown
- The evaluation is tiny and not very credible: about 7 source articles give a handful of conflicting pairs, there is no dev/test split, one labeller who is a team member, and prompts tuned on the frozen set
- The team, the mentor and the signed letter do not exist yet, and they gate submission
- The weakest conflict is the headline hook (14:30 'ready' vs 21:43 fault is not a real contradiction), while the strong one (Youm7 21:41 fault vs EgyIn 00:45 no fault) relies on a paraphrase
- The named users were never contacted, and a ministry is a doubtful buyer of a tool that flags its own contradictions
- Scalability is asserted, not shown; a second incident run on text only is cheap and missing
- LLM quota (Gemini) and OSM completeness for the Fifth Settlement are unverified, and the live paste step depends on them

**Unverified:**
- Spokesman statement ~07:00 time (not found on the fetched Masrawy page)
- EgyIn 00:45 timestamp and Youm7 17:23 removal timestamp (not checked)
- Telegraph Misr 302279 'غياب التنسيق' wording (the page confirms the 2018 Administrative Control Authority findings, but the exact phrase was not seen)
- Almal News Khattab page (not fetched)
- Gemini free-tier limits and Groq plan limits (not checked)
- OSM coverage of the Fifth Settlement in the PBF
- AOU proposal template and form upload rules
- Existence of a team, mentor, or endorsement letter
- docs/07-endorsement-letter-ar.md (not re-read)

## Round 4: independent judge on the new direction (05-strategy.md, "4 reports = 1 station") — 68/100

| Criterion | Score |
|---|---|
| Innovation | 10/14 |
| Technical and AI | 16/24 |
| Real-world impact | 8/12 |
| Scalability | 3/7 |
| UX and presentation | 10/13 |
| Feasibility | 7/12 |
| Evidence | 6/8 |
| Originality | 4/5 |
| Focus | 4/5 |

- **Fixed since rounds 1–3:**
  - The agent now drives dispatch.
  - The plan has one hero feature.
  - The hook is the real event.
  - Fact errors are corrected.
  - The rain-forecasting tool was dropped.
- **Not fixed:**
  - The evaluation is circular (the graph and scenarios are ours).
  - Team, mentor, dean's letter and code are all missing.
  - No user has been contacted.
  - Scalability is only asserted.
  - The LLM adds little over rules.
  - The baseline is a strawman.
- **New fact:** Masrawy 3089147 lists a different 4th area (المستثمرين, not the Air Force Hospital). The hospital comes from Youm7 alone.
- **Applied afterwards to 05-strategy.md (not re-scored):**
  - A test on real Arabic resident reports, LLM vs. a regex baseline.
  - A reasonable clustering baseline.
  - A second incident replay.
  - Only the areas confirmed by both outlets are used.
