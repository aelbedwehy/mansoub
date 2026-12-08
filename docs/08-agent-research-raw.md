# Raw agent research (2026-12-08)


## research:judging

## 0. Correction to our own docs (verified)
- The official hackathon page (fetched) says the HACKATHON theme is "Artificial Intelligence for Sustainable Innovation"; the summit theme is esports/gaming/AI. Our 02-hackathon.md lists only the summit theme. Sponsors/partners named: Pearson and the Egyptian Ministry of Higher Education (strategic partner). Stated objectives: Arab-region AI talent, practical real-world solutions, interdisciplinary work, startups, university-industry-government ties. Prizes with direct fit: Best Social Impact ($800) and Best Arabic AI Solution ($800). Source: https://www.arabou.edu.kw/AI-summit-2026/hackathon.html
- AOU Egypt's only prior hackathon I found: a 24h Solutions Challenge (3 Feb 2023) run by its Google Developer Student Club, built around the 17 UN SDGs and "projects that benefit communities and countries". Criteria not published. Hint: sustainability and community benefit are the culture. https://www.aou.edu.eg/media/Pages/announcement-item.aspx?iid=243
- UNVERIFIED: no past winners or judge list for this AOU summit hackathon found (2026 is apparently its first). Judges' identities unknown. The AOU Kuwait "AI Horizons" summit exists (https://kuwaittimes.com/article/35958/kuwait/other-news/aou-concludes-international-summit-on-ai-horizons-2025/) but I found nothing linking its hackathon outcomes to this one.

## 1. What wins / what gets punished (agentic hackathons)
These are organizer/guide sources, not AOU evidence. Treat them as a convergent pattern.
- "Wrapper" = a prompt plus thin API call plus UI. Agents are credited when they run a loop with real tools on real data and change external state. One hackathon caps wrappers at 40%. https://tensorhack.com/guides/ai-agent-hackathons ; https://www.aws-aicd.com/hackathon/ ; https://www.truefoundry.com/truefoundry-hackathon
- Judges inspect traces: show logs, state, retries, tool calls, handoffs, and where a human can stop the agent. Showing failure handling (a tool call erroring and the agent recovering) is explicitly rewarded. Same sources.
- A judge's spot-check list: ask for an input the team did not prepare (hardcoded output breaks); ask to see the request go out; check whether the team evaluated anything (ten test cases with three honest failures reads as maturity). https://dev.to/pranjulrathour/judging-ai-hackathon-projects-what-to-check-when-every-team-says-we-used-ai (from search summary; the direct fetch returned 404, so UNVERIFIED in detail).
- Devfolio built an AI judge that flags a README claiming a backend the repo does not contain, or a claimed custom model that is a wrapper. https://devfolio.co/blog/the-discerning-machine/ (search summary only).
- Demo craft: opinion forms in the first ~30 s; one narrow workflow end to end; ~3 min; repo must run from the README; hosted URL, public repo, video all present. Same guides.
- Egyptian precedent (what actually won, none were agentic-flood): ITIDA DevOps Hackathon 2026 (theme "Age of Agentic AI", 142 teams, 20 finalists), student winners were an agent that diagnoses system issues, a docs/code sync tool, and a secure AI testing environment. https://itida.gov.eg/English/PressReleases/Pages/devops-hackathon-2026-winners-devopsdays-cairo.aspx . Egypt University of Informatics Gen AI for Education 2026: 228 teams, winners Hikaya (GUC), Kahrabba-Shafahi (MSA), Play2Be (EUI). https://techreviewafrica.com/news/7739/egypt-university-of-informatics-announces-six-winners-of-gen-ai-for-education-hackathon-2026 . Renewable-energy AI hackathon (Aug 2026, 21 teams): Ain Shams "Hacktastic" first, AUC "The Overfitters" second. https://egyptinnovate.com/en/news/university-ai-capacity-building-initiative-concludes-hackathon-winners-honored-for-smart-innovation . Pattern: winners are narrow, domain-specific, ministry/industry-relevant tools; I found no evidence on what separated them from losers (UNVERIFIED).
- Academic evidence that LLM multi-agent "debate" is fragile: MAST taxonomy, 14 failure modes in 3 categories from 150 traces; role/prompt refinement alone was insufficient. Supports our non-LLM backbone and a verification step. https://arxiv.org/abs/2503.13657

## 2. Prior art map
- Google Flood Hub urban flash flood: launched Mar 2026 (one secondary source dates it; https://pasqualepillitteri.it/en/news/11503/google-flood-hub-what-it-is-how-it-works), 24 h ahead, ~20 km x 20 km cells, population density >100/km2, trained on Groundsource (2.6M flood events from 20 years of news reports, Gemini-extracted, Google Maps boundaries). Open dataset. 150+ countries claimed. https://blog.google/innovation-and-ai/technology/research/gemini-help-communities-predict-crisis/ ; https://research.google/blog/protecting-cities-with-ai-driven-flash-flood-forecasting/ (search summary; direct fetch blocked). Gap: probability per 20 km cell, not street, not depth, not dispatch. UNVERIFIED: whether Egypt/Cairo is actually covered or whether it forecast 2 Dec; the sources never list countries.
- PetaBencana.id (Jakarta): Twitter/Telegram/Facebook bot asks reporters for location, water height, photo; 1,050 confirmed reports in 10 h in 2017; 800+ reports in <24 h Feb 2020; used by Jakarta's BPBD since ~2015, replaced 6-hourly PDFs; adopted/used by NASA calibration and Google Maps. Limits stated by its own adopters: "second opinion" only, hoax risk (a false report can trigger a costly response), reporter bias, dependence on platform access (Twitter data grant ended). https://restofworld.org/2021/hi-im-disaster-bot/ ; https://info.petabencana.id/200228 . Its live API covers Jakarta only (search summary). Lesson: government adoption came from fitting existing ops workflows plus a human verification loop.
- FloodTags / Global Flood Monitor: NLP over Twitter, news, forums, 12 languages; Philippine Red Cross "Relevancer". Newest sources ~2017-2020; X API access today is UNVERIFIED/likely a constraint. https://www.ivm.vu.nl/en/news-and-agenda/news/2018/jan-mrt/global-flood-detection-and-monitoring-using-social-media.aspx
- Waze: crowdsourced hazard reports; Waze for Cities lets agencies push closures; Norfolk VA + FloodMapp pilot put predicted flooded-road icons on Waze, ~9,500 driver thumbs-ups; a Norfolk study rated 71.7% of Waze flood reports trustworthy; Waze reports correlate with low-lying depressions. https://www.esri.com/about/newsroom/arcnews/real-time-flood-intelligence-helps-coastal-city-build-resilience ; https://nhess.copernicus.org/articles/23/1/2023/ (search summaries). Waze Egypt flood-reporting behavior: UNVERIFIED.
- FloodNavigator (Berkeley, Accra, 2025): community flood map, red/yellow/green roads, won Chen Award and a Big Ideas prize; a map, not an agentic ops room. https://www.ischool.berkeley.edu/projects/2025/floodnavigator . Accra Flood Watch (AWS hackathon, one-tap depth + flood-avoiding routes) https://github.com/Ray-Griffiths/accra-flood-watch . Both on our docs list already.
- LLM crisis-ops research: DisasTeller (Nature Comms, multi-LVLM post-disaster agents; assessment, alerts, resources, recovery) https://www.nature.com/articles/s41467-025-68216-z.pdf ; LLM+ABM emergency framework https://www.mdpi.com/2227-7390/13/21/3463 ; DispatchMAS https://arxiv.org/pdf/2510.21228 . These are simulations/generic frameworks; none anchored to a real local event with ground-truth validation (my reading of abstracts only, UNVERIFIED in full text).
- Photo-to-depth tech exists and is free: STURM-FloodDepth (submerged-car reference objects, YOLO-World + ResNet50, 3,367-image Zenodo dataset, 5 depth levels) https://zenodo.org/records/14833532 ; street-photo depth from stop signs with ~12 in mean absolute error on crowdsourced photos https://www.sciencedirect.com/science/article/abs/pii/S0198971521000351 ; VLM depth estimation from single images (paper title only, found via search) https://www.researchgate.net/publication/402739791 . Unvalidated on Egyptian cars/street scenes.

## 3. The gap we can own
Existing tools are each one slice: forecast (Flood Hub, coarse), report map (PetaBencana, FloodNavigator, Waze), social monitoring (FloodTags). None found closes the loop from raw citizen evidence to a verified, prioritized, DISPATCH decision under scarce resources. In Egypt specifically, our own docs found no crowdsourced flood map and say Cairo relies on ~15 mobile pumps (docs/01). The unowned niche: an Arabic-first agentic operations room that fuses (a) forecast/rain data, (b) citizen photos/reports verified and converted to depth, (c) terrain low-points, and (d) a constrained optimizer allocating a handful of pumps/crews, with every decision traceable. The adopters' own complaints about PetaBencana (hoax risk, "second opinion") tell us verification and decision-support, not another map, is the missing value.

## 4. Candidate "wow" moment (new to these judges)
Recommended: "Replay 2 Dec, then beat it." Feed the real 2 Dec rain and a few real/found news photos (e.g., Air Force Hospital low point, 90th St) into the room at 5-10x speed. Show (1) a citizen photo of a submerged car going in and a depth + confidence coming out in front of the judge, with the agent rejecting a faked/duplicate photo (verification live); (2) the dispatcher agent assigning the ~15 pumps in real time and a counterfactual score against what actually happened (hours/minutes of blockage avoided), clearly labelled as simulation; (3) then the judge hands in an unprepared photo or rain value and the system responds (defeats the "hardcoded demo" check). Why it differs: WeatherFall is a hand-seeded theatrical debate with no real-event check (our docs/03); the others are maps. A backtest on a real local event plus live adversarial input plus trace view is rare in student demos (my judgment; no source says nobody has done it).
Fallback if depth-from-photo is unreliable: pump allocation backtest with an optimizer plus agents that must call real tools and show a retry/failure path.

## 5. Judge-fit mapping to official weights
Innovation 20 and AI Methodology 20: real tool-calling loop plus non-LLM optimizer plus verification agent plus a small eval table (even 10-20 labelled photos, with honest failures). Technical Excellence 20: runs from README, hosted URL, traces visible. Real-world Impact 15: cite 2 Dec facts from docs/01 (all journalistic/unverified, label them so). Scalability 10: show the district config swappable (second district or city as data file). UX 10 and Presentation 5: Arabic-first RTL UI, visual payoff in 30 s. Target special prizes: Best Social Impact and Best Arabic AI Solution, both explicitly offered.

## 6. Cross-check notes
- Several details above come from search-result summaries, not fetched pages (Flood Hub urban details, Waze/Norfolk stats, FloodTags, ITIDA/EUI winners). Verify the specific numbers before putting them in the proposal.
- Search tool returned errors on first attempt for 5 queries; retried once each successfully.

**Recommendations:**
- Build the demo around one hero moment: replay the real 2 Dec rain through the room, verify a citizen flood photo (depth + confidence, reject a fake), dispatch ~15 pumps with an optimizer, then score against what really happened (clearly labelled simulation).
- Make agents genuinely agentic and inspectable: real tool calls (weather, terrain/low points, photo depth model, routing), a deterministic optimizer as the backbone, a visible trace/log panel, and one on-screen failure-and-recovery path.
- Defeat the hardcoded-demo suspicion: let a judge hand in an unprepared photo or rainfall value live, and ship a README that runs plus a small honest eval table (10-20 labelled cases with failures noted).
- Position as the verification-and-dispatch layer that PetaBencana, Waze, FloodNavigator and Flood Hub lack; cite their limits (hoaxes, second-opinion status, 20 km cells) as the gap.
- Aim at the two fitting special prizes (Best Social Impact, Best Arabic AI Solution) and echo the official hackathon theme 'AI for Sustainable Innovation' and the Ministry/Pearson partner context in the proposal; fix 02-hackathon.md which lists only the summit theme.
- Label every 2 Dec number as journalistic/unverified and mark scalability by showing a swappable district config.
- Keep a cut list: if photo-to-depth is unreliable by 9 Dec, fall back to report-based verification plus pump allocation backtest.

**Risks:**
- No judge list, rubric detail, or past-winner data exists for this AOU hackathon (first edition apparently), so 'what wins' is inferred from other hackathon guides and Egyptian precedents; UNVERIFIED for AOU specifically.
- Flood Hub urban flash-flood coverage of Egypt/Cairo and its behavior on 2 Dec is unconfirmed; do not claim it missed or covered the event.
- Photo-to-depth models (STURM-FloodDepth etc.) were trained on European/other imagery; accuracy on Cairo scenes is untested, so the wow moment has real technical risk within ~40 h.
- A backtest against 2 Dec is only as good as available ground truth (news figures are unverified, e.g., the 350,000 m3 claim); overclaiming accuracy would be exactly what judges punish.
- Some cited statistics come from search-engine summaries rather than fetched pages (research.google fetch was blocked; dev.to 404); re-verify before including in the proposal.
- Social-media sources (X/Twitter) may be inaccessible or costly now; any plan that depends on scraping them is UNVERIFIED and should use user-submitted photos instead.

## research:agentic

## Scope and method
I read the four docs in /Users/abdullah/Downloads/Programming_Projects/tagamoa-flood-ops/docs/ and ran 12 web searches. I created no files. I fetched no page in full, so every claim below comes from search-result summaries, not from reading the source page. Items marked UNVERIFIED need a direct check before they go into the proposal.

## 1. Architecture: make the agents agentic, not a scripted debate
The rubric (04-rubric.md, criterion 2, 24 points) asks for agents that plan, call real tools, and act. It also asks for a non-LLM backbone, an evaluation method and failure handling. WeatherFall's committee is the thing to beat. Our own notes (03-weatherfall-reference.md) call it "LLM theatre over a hand-seeded graph", with a deterministic knapsack fallback.

Recommended design: deterministic tools do the math, and LLM agents choose which tool to call, with what arguments, and explain the result.

**Tools (each a typed Python function, called by the agents):**
1. `get_rainfall(lat, lon, window)` calls Open-Meteo. The forecast API takes `minutely_15` and hourly `precipitation` (mm) and needs no key for non-commercial use. It interpolates hourly data to 15 minutes where the model has no native 15-minute data. Source: https://open-meteo.com/en/docs. UNVERIFIED: whether Open-Meteo has a historical archive that gives usable 2 Dec 2026 rain for New Cairo. Check https://open-meteo.com/en/docs/historical-weather-api. Also UNVERIFIED: the "350,000 m3 in about an hour" figure in 01-flood-research.md.
2. `terrain_risk(polygon)` uses a DEM and hydrology. Copernicus GLO-30 is a free 30 m surface model, with no-sign-up AWS access (`s3://copernicus-dem-30m`) and on Planetary Computer. Sources: https://registry.opendata.aws/copernicus-dem/ and https://planetarycomputer.microsoft.com/dataset/cop-dem-glo-30.
   - It is a DSM, so buildings and trees inflate heights, and 30 m is coarse for streets.
   - Sink depth (filled DEM minus raw DEM) is a quick hotspot layer. WhiteboxTools offers `DepthInSink`, `FillDepressions` and `FlowAccumulationFullWorkflow`: https://jblindsay.github.io/wbt_book/available_tools/hydrological_analysis.html. pysheds is the lighter option, but pysheds 0.5 needs a NumPy 2.4 shim: https://www.technicalgis.com/tutorials/watershed-delineation-python/.
   - Pit-filling can hide real sinks such as underpasses. Check the output against the known hotspots (90th St, Air Force Hospital) before trusting it. Source: https://www.irpi.cnr.it/conference-files/geomorphometry-2020/4.pdf.
3. `route(origin, dest, flooded_edges)` uses OSMnx plus NetworkX Dijkstra on a copy of the graph with flooded edges removed or heavily penalised. OSMnx supplies `shortest_path`, `add_edge_travel_times` and `route_to_gdf`. It returns None when the origin and destination get disconnected, so handle that case. Source: https://osmnx.readthedocs.io/en/latest/internals-reference.html. A planning issue in another repo (FLOW #34) says to route on the full graph and drop only the flooded edges: https://github.com/Pouya2077/FLOW/issues/34.
4. `allocate_pumps(sites, pumps, budget)` uses OR-Tools. Assignment or MIP handles the allocation. CVRP or VRPTW handles the pump-delivery routes, with a travel-time matrix from tool 3. OR-Tools does not compute distances itself. Sources: https://developers.google.com/optimization/routing/cvrp and https://developers.google.com/optimization/routing/vrptw. The pump count itself must come from the sources: about 15 machines on 2 Dec (01-flood-research.md).
5. `assess_photo(image)` is the vision tool (section 3). It writes a depth estimate with a confidence value into the shared state.
6. Optional: `get_citizen_reports()` reads a local queue of seeded and live photo reports.

**Agent loop (plan, act, observe, replan):**
- A Planner agent reads the situation (a time slice of the replayed event) and writes a short plan. Examples: "check rain, then terrain risk for the top-5 low cells, then route to the hospital."
- Specialist agents (Hydrology, Routing/Traffic, Dispatch) each own a tool subset and can disagree. Dispatch has to justify allocations against the optimizer's output.
- A Supervisor issues orders. If the LLM or a tool fails, a deterministic fallback runs (WeatherFall has the same idea). Failure handling to show: tool timeout, an invalid photo, no route available, rate-limit hit.
- Keep the full tool-call trace in a log. It is the visual payoff for the demo and the raw material for the evaluation in section 4.

**What makes it genuinely agentic and not theatre (state this in the proposal):** the plan is chosen at run time. Tools return real data. The agent can change its plan when a tool result contradicts its assumption. An optimizer result bounds the agent's final decision. We evaluate the agent against baselines.

## 2. Framework choice for 40 hours
All comparisons below are from third-party blog posts, so treat them as opinion. Version numbers in these posts conflict (one lists Google ADK at 1.26.0, another at 2.13.0), so check the official docs before pinning.
- LangGraph: explicit state graph, retries, human approval gates, and the most mentioned for production use. Source: https://letsdatascience.com/blog/ai-agent-frameworks-compared.
- CrewAI: roles and crews, fastest to a prototype (one source claims about 40% faster than LangGraph, which is UNVERIFIED). It gives less low-level control. Source: https://www.requesty.ai/blog/best-ai-agent-sdks-compared-2026-langchain-crewai-openai-anthropic-google.
- OpenAI Agents SDK: handoffs, guardrails, tracing, thin abstractions, but built around the OpenAI ecosystem.
- Google ADK: graph workflows in several languages, strong on multimodal and A2A. A good fit if we use Gemini.
- Plain function-calling: no framework to learn, and it is the safest in 40 hours.

Recommendation: plain function-calling with a hand-written planner loop (about 150 lines), or LangGraph if one teammate already knows it. Reasons: the team needs a stable demo by 10 Dec, a framework learning curve is a risk, and the explicit loop makes the trace easy to show. LangChain and LlamaIndex are on the organisers' suggested list (02-hackathon.md), but teams may use anything. Use Pydantic schemas for every tool so malformed model output fails fast.

## 3. LLMs for Arabic, including Egyptian dialect
No single benchmark compares Gemini, Llama, Qwen, Jais and ALLaM on Egyptian Arabic. The evidence is scattered:
- AraDiCE (COLING 2025): Arabic-centric models (Jais, AceGPT) beat multilingual models on dialect tasks. Jais did best at Egyptian dialect identification. Llama is competitive on MSA but drops sharply on dialect, especially Egyptian. Source: https://aclanthology.org/2025.coling-main.283.pdf.
- Cultural benchmarking in MSA and dialect dialogue (2026): GPT-5 has the best judged quality. Gemini-2.5-pro is slightly behind on quality but stronger on strict dialect-code adherence. ALLaM-7B is the most reliable Arabic-centric model. Source: https://arxiv.org/pdf/2605.00119.
- Jais 2 and Jais 3 papers report wins on dialect benchmarks, but these are vendor papers. Qwen2.5-72B slightly beats Jais 2-70B on DialectalArabicMMLU. Sources: https://aclanthology.org/2026.emnlp-main.657.pdf and https://arxiv.org/pdf/2611.10224v2.
- Emirati benchmark (not Egyptian): ALLaM-7B 77.24, Gemma-3-27B 74.68, Qwen2.5-72B 74.6, Llama-3.3-70B 69.74. Source: https://huggingface.co/blog/tiiuae/emirati-benchmarks.

Free-tier access (all figures from third-party pages and they change often, so confirm in the console):
- Gemini free tier: one source reports 5 requests per minute and 20 per day for the current Flash model, and 15 per minute and 500 per day for Flash-Lite. Another reports about 10 per minute and 1,500 per day, which Google does not confirm. Pro models get 0 on the free tier. Sources: https://www.activepieces.com/blog/gemini-api-rate-limits-for-every-tier-in-2026 and https://ai.google.dev/gemini-api/docs/rate-limits (official page; the numbers were not in the excerpt I saw).
- Groq free tier: one source says 30 per minute and 1,000 per day on gpt-oss and Qwen models now, dropping to 10 per minute and 100 per day on every free model from 14 Dec 2026. Source: https://www.activepieces.com/blog/groq-free-tier-daily-request-limits-2026-guide. UNVERIFIED against Groq's own page. If true, it hits our finals period, so do not depend on the Groq free tier for 28-29 Dec.
- Jais and ALLaM hosted APIs and their free limits: UNVERIFIED (I did not search for them).

Recommendation: use one strong hosted model for agent reasoning and for Arabic output (Gemini Flash-class for the demo, because it also does vision). Add a second model as a fallback so a rate limit cannot kill the live demo. Run a small Egyptian-dialect test of about 20 prompts before choosing. Arabic-centric 7B models are probably weaker at tool calling than frontier models. Treat that as UNVERIFIED and test it. Cache LLM responses for the demo replay.

## 4. Vision: flood depth from a street photo
Published methods and datasets (all can be cited in the proposal):
- Vehicle and tyre method: Springer paper on floodwater depth from side-view vehicle images. It segments the wheel and water line and estimates depth relative to wheel size, so it needs no known tyre dimensions. Source: https://link.springer.com/article/10.1007/s42421-022-00056-5. Earlier work by Park et al. (2021) is named in the same results.
- STURM-FloodDepth: open-source pipeline using submerged vehicles. It was trained on 3,367 annotated images in five depth classes. Depth comes out as classes, not continuous values. Sources: https://www.researchgate.net/publication/393338318_STURM-FloodDepth_A_deep_learning_pipeline_for_mapping_urban_flood_depth_using_street-level_and_oblique_aerial_imagery and https://www.itu.int/en/ITU-T/Workshops-and-Seminars/2025/0508/Documents/Nicla%20Notarangelo-ESA-ITU-workshop.pdf.
- Stop signs: mean absolute error about 12 inches on crowdsourced photos, with 9,000+ training images. Source: https://www.sciencedirect.com/science/article/abs/pii/S0198971521000351. Mask R-CNN on traffic signs: https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8402382/.
- People as reference: depth from the ratio of detected body-part boxes to real body lengths, with a mean absolute error of 10.22 cm. Source: https://www.sciencedirect.com/science/article/abs/pii/S0263224123004554.
- Large multimodal model approaches (FloodDepth-GPT, and a 2025 Hydrology paper that pairs pre-trained large models with simple edge training): https://doi.org/10.3390/hydrology12110307. The newest image-text fusion work: https://www.mdpi.com/2220-9964/15/9/430.
- DeepFlood dataset: 8,145 ground-level images with water-level annotations (person, car, bus, bicycle, building). Source: https://arxiv.org/pdf/2007.06749. Download availability: UNVERIFIED.
- Weibo Henan 2021 datasets: 4,189 flood scenes. Public availability: UNVERIFIED. Source: https://www.sciencedirect.com/science/article/abs/pii/S0263224124019997.
- Common limit: real heights of vehicles and people vary, which caps accuracy.

Recommendation for 40 hours: do not train a model. Use a multimodal LLM (Gemini) with a structured prompt that asks for: the reference objects it sees, the fraction of each submerged (tyre, door sill, seat, knee), a depth range in cm, and a confidence. Map the answer to classes like the five-level scheme in STURM-FloodDepth. Validate on 20 to 50 public images that have known depth (DeepFlood if downloadable, or photos of 2 Dec with a stated depth in the news). Report the error honestly. This tool must return a range and a confidence, and the agent must lower its trust when confidence is low.

Gap: I found no Egypt-specific flood photo dataset. UNVERIFIED that none exists. Egyptian cars and street furniture may differ from the training sets of the papers above.

## 5. Evaluation method to show judges
The existing disaster-agent benchmarks give us a template and a citation:
- DORA: 515 expert tasks, 3,500 gold tool-call steps. It reports trajectory and final-answer metrics separately. The best tool-using model scores about 54% against 80% for the gold trajectory, and the gap widens with task length. Source: https://arxiv.org/pdf/2605.11633.
- GeoDisaster: planning accuracy, delegation accuracy, and deterministic trace metrics. Source: https://arxiv.org/pdf/2606.17246.
- TRACE: scoring tool-use trajectories for efficiency, hallucination and adaptivity, since several trajectories can be valid. Source: https://arxiv.org/pdf/2510.02837.

Our evaluation (three tests, each with one headline number):
1. Hotspot replay (prediction vs reality). Replay the 2 Dec rain for New Cairo through the terrain and routing tools. Compare the predicted top-N risk areas with the reported worst points: North and South 90th St, the Gamal Abdel Nasser axis, and the Air Force Hospital area (01-flood-research.md). Metric: precision and recall at N, and rank agreement. Caveat: the reported hotspots come from news, so the ground truth is thin. Say so, and try to add more reported spots from the cited articles.
2. Allocation vs baseline. Same scenario with 15 pumps (the reported figure). Compare the agent's allocation against (a) a random or nearest-first baseline, (b) a "most reports first" baseline, and (c) the pure optimizer without the LLM. Metrics: total flooded-road-minutes or population-weighted exposure under a simple simulation, and response time. Show that the agent equals the optimizer when data is clean and beats naive baselines, and that it handles messy inputs (photos, conflicting reports) better than the optimizer alone. The last claim is only true if we measure it.
3. Tool-use quality. Log every run and score: valid tool calls, fabricated numbers (target zero), plan changes after contradicting evidence, and recovery from injected failures (timeout, bad photo, disconnected route). Run each scenario at least 5 times and report variance, since LLM outputs vary.
Also run one ablation (agent with and without tools) to show the tools matter. This mirrors DORA's tool-free baselines.

Caveat to state in the demo: this is a replay and a pilot, not a validated forecast. Do not claim predictive accuracy beyond what the three tests show.

## 6. Open items and risks for the team
- Egyptian road-network data comes from OpenStreetMap. Its completeness in the Fifth Settlement is UNVERIFIED. Pump locations, lift stations and inlet positions are probably not public, so they must be assumed and labelled as assumptions. UNVERIFIED that any public source exists.
- No ground-truth flood extent or depth map for 2 Dec was found. Everything we compare against is news reporting.
- All free-tier limits are from third-party pages and change monthly. Re-check on 10 Dec and again before 28 Dec.
- The proposal template inside the Google Form has not been seen (02-hackathon.md), so section structure is unknown.

**Recommendations:**
- Build deterministic tools (Open-Meteo rainfall, Copernicus GLO-30 plus WhiteboxTools/pysheds sink and flow analysis, OSMnx/NetworkX routing with flooded edges removed, OR-Tools pump allocation) and let the LLM agents choose and sequence them in a plan-act-observe-replan loop. Keep a deterministic fallback and log the full tool trace for the demo.
- Use plain function-calling with Pydantic-typed tools and a hand-written planner loop for the 10 Dec demo. Use LangGraph only if a teammate already knows it. Do not spend the 40 hours learning CrewAI or ADK.
- Use one hosted Gemini Flash-class model for reasoning, Arabic output and vision, with a second fallback model. Run a 20-prompt Egyptian-dialect test first. Do not rely on the Groq free tier for the finals, because one source says it drops to 100 requests per day from 14 Dec.
- Do not train a vision model. Use a multimodal LLM with a structured prompt (reference objects, fraction submerged, depth range, confidence) mapped to five depth classes. Validate it on 20 to 50 images with known depth and report the error. Cite STURM-FloodDepth, the Springer vehicle-depth paper, DeepFlood and the Weibo datasets.
- Show three evaluations: replay of 2 Dec with precision and recall at N against the reported hotspots; agent vs random, most-reports-first and pure-optimizer baselines under the same 15-pump budget; and tool-use quality with injected failures and repeated runs. Add one with-tools vs without-tools ablation and cite DORA and GeoDisaster as the methodology precedent.
- Label every assumed input (pump locations, inlet positions, depth thresholds) as an assumption, and state that the system is a replay-based pilot, not a validated forecast.

**Risks:**
- Ground truth for 2 Dec is only news reporting: no depth or extent map was found, so the hotspot validation is weak and must be presented honestly.
- Copernicus GLO-30 is a 30 m surface model, not a bare-earth model. It may miss street-scale sinks and underpasses, and may misplace the known hotspots. Test it early.
- Free LLM quotas are sourced from third-party pages and are changing (Groq reportedly drops to 100 requests per day from 14 Dec; Gemini free Flash may be as low as 20 per day). A rate limit during the live demo or the finals could break the agent loop. Cache responses and keep a fallback model.
- Vision depth estimates from a general multimodal LLM have no published accuracy on Egyptian scenes. Published methods report about 10 cm (people) to about 30 cm (stop signs, 12 inches) mean error under their own conditions, so expect worse and report it.
- Several facts are UNVERIFIED: the 350,000 m3 rain figure, Open-Meteo historical data for 2 Dec 2026, DeepFlood and Weibo dataset download availability, OSM completeness in the Fifth Settlement, Jais/ALLaM hosted API limits, and whether any Egypt flood-photo dataset exists.
- All search findings come from result summaries, not full-page reads. Model names and version numbers in the third-party posts conflict, so check official docs before pinning versions.
- Scope risk: six tools, three agents, a vision step and an evaluation harness in about 40 hours. The cut list should drop citizen-photo ingestion and the second model before the replay, routing and allocation core.

## gap-research:r1

## Scope and method
Read docs/01-04. Verified live on 2026-12-08 via WebFetch/WebSearch plus read-only curl. No files created, nobody contacted. Items I could not verify are marked UNVERIFIED.

## A. Evidence gaps closed (use these as the citation map)

**"~15 pumps" is real, but it is in different articles than the one you checked.**
- Youm7, published 2 Dec 2026: the authority sent 15 machines plus light equipment. Quote: "تم الدفع بـ15 معدة، بالإضافة إلى المعدات الخفيفة". Same article names the Air Force Hospital area as a low point where rainwater collects, and "بعض النقاط المنخفضة بمحوري التسعين الشمالي والجنوبي". https://www.youm7.com/story/2026/12/2/%D8%AC%D9%87%D8%A7%D8%B2-%D8%A7%D9%84%D9%82%D8%A7%D9%87%D8%B1%D8%A9-%D8%A7%D9%84%D8%AC%D8%AF%D9%8A%D8%AF%D8%A9-%D9%8A%D8%AF%D9%81%D8%B9-%D8%A8%D9%8015%D9%85%D8%B9%D8%AF%D8%A9-%D9%84%D8%B1%D9%81%D8%B9-%D8%AA%D8%AC%D9%85%D8%B9%D8%A7%D8%AA-%D9%85%D9%8A%D8%A7%D9%87-%D8%A7%D9%84%D8%A3%D9%85%D8%B7%D8%A7%D8%B1-%D8%A8%D8%A7%D9%84%D8%AA%D8%AC%D9%85%D8%B9/7640718
- Telegraph Misr drainage-projects article (the one listed in docs/01 as "drainage projects", /article/302279) also says "جرى الدفع بنحو 15 معدة، إلى جانب المعدات الخفيفة". It does NOT mention the Air Force Hospital. The same article covers the 2018 Administrative Control Authority findings (inadequate inlets). https://www.egypttelegraph.com/article/302279/%D8%BA%D8%B1%D9%82%D8%AA-%D9%81%D9%8A-%D8%B4%D8%A8%D8%B1-%D9%85%D9%8A%D9%87-%D8%A7%D9%84%D8%A3%D9%85%D8%B7%D8%A7%D8%B1-%D8%AA%D9%83%D8%B4%D9%81-%D8%B3%D9%88%D8%A1%D8%A9
- The Telegraph Misr flood article (/article/302190) gives no pump count, no Air Force Hospital and no depth. It confirms water pooling on the 90th North/South and Gamal Abdel Nasser axes and that some buildings sit below road level.
- Shorouk also carries the 15-machine headline (search snippet only, page not opened): https://www.shorouknews.com/news/view.aspx?cdate=02122026&id=6f65e777-83bf-4925-8f66-317d2e3b8362
- Almanassa EN (/news/35289) was fetched. It gives no count, no Air Force Hospital and no depth. Global Arab Network gave ECONNRESET on one try and I did not retry it.

**A bigger competing number exists. The title card must name its source.** The Housing Ministry's deputy minister Ahmed Omran said more than 40 machines were deployed, including 25 suction trucks.
- Youm7 (verified by fetch): station "محطة رفع مركز المدينة", one of about 30; partial blockage ("انسداد جزئي") caused by debris, cleared in about an hour; 12 pumps back at full capacity; "أكثر من 40 معدة" including "25 سيارة شفط"; four main spots including "محيط المستشفى الجوي"; "ولن يتكرر". https://www.youm7.com/story/2026/12/2/%D9%86%D8%A7%D8%A6%D8%A8-%D9%88%D8%B2%D9%8A%D8%B1-%D8%A7%D9%84%D8%A5%D8%B3%D9%83%D8%A7%D9%86-%D8%AA%D8%AC%D9%85%D8%B9%D8%A7%D8%AA-%D8%A7%D9%84%D8%A3%D9%85%D8%B7%D8%A7%D8%B1-%D8%A8%D8%A7%D9%84%D9%82%D8%A7%D9%87%D8%B1%D8%A9-%D8%A7%D9%84%D8%AC%D8%AF%D9%8A%D8%AF%D8%A9-%D8%A3%D8%B2%D9%85%D8%A9-%D8%B9%D8%A7%D8%B1%D8%B6%D8%A9-%D9%84%D9%86/7641201
- Masrawy (verified by fetch) says the station had a fault ("عطل") plus a partial blockage and was down "قرابة ساعة كاملة". It does not mention 12 pumps or 40 machines. https://www.masrawy.com/news/news_egypt/details/2026/12/2/3088230/%D8%A7%D9%84%D8%A5%D8%B3%D9%83%D8%A7%D9%86-%D8%AA%D8%B9%D8%B7%D9%84-%D9%85%D8%AD%D8%B7%D8%A9-%D9%88%D8%A7%D8%AD%D8%AF%D8%A9-%D9%85%D9%86-30-%D9%85%D8%AD%D8%B7%D8%A9-%D8%B1%D9%81%D8%B9-%D8%B3%D8%A8%D8%A8-%D8%A3%D8%B2%D9%85%D8%A9-%D8%A7%D9%84%D8%A3%D9%85%D8%B7%D8%A7%D8%B1-%D8%A8%D8%A7%D9%84%D8%AA%D8%AC%D9%85%D8%B9
- Egyin 164385 was not opened (domain fetch blocked). Its content comes only from a search summary: https://egyin.com/article/164385/%D9%84%D9%85%D8%A7%D8%B0%D8%A7-%D8%BA%D8%B1%D9%82%D8%AA-%D8%A7%D9%84%D8%AA%D8%AC%D9%85%D8%B9-%D8%A7%D9%84%D8%AE%D8%A7%D9%85%D8%B3-%C2%AB%D8%A7%D9%84%D8%A5%D8%B3%D9%83%D8%A7%D9%86%C2%BB-%D8%AA%D9%83%D8%B4%D9%81-%D9%85%D9%81%D8%A7%D8%AC%D8%A3%D8%A9
- Per search summaries (not fetched), a ministry spokesperson separately said rainfall exceeded station capacity. That conflicts with Omran's "no technical fault, 12 pumps running".

Practical rule for the title card: "15 machines (New Cairo authority, Youm7 2 Dec)" and "40+ machines incl. 25 suction trucks (Housing Ministry, Youm7 2 Dec)". Do not mix them. Do not call them "pumps": the sources say معدة (machine) and سيارة شفط (suction truck), and "12 pumps" is the permanent station.

**Rainfall (Open-Meteo): re-queried and your finding is confirmed.** All figures below are my own reading of the API responses.
- ERA5 (0.25 deg grid, snapped to 30.0/31.5): 2 Dec peak 0.4 mm/h, daily sum 0.9 mm, at 03:00-04:00 Cairo time.
- ECMWF IFS archive (about 9 km, 30.05/31.51): peak 0.6 mm/h at 04:00, daily sum 1.7 mm.
- ERA5-Land returned an all-empty array for that date (no usable values).
- The historical-forecast API does return minutely_15 values for 2 Dec, but they are flat repeated steps (0.03, 0.08, 0.1 repeated in 4-slot blocks). That is hourly data repackaged, not observed sub-hourly rain. Open-Meteo's historical page lists only hourly/daily variables and no minutely_15, and gives ERA5 0.25 deg (about 25 km), ERA5-Land 0.1 deg (about 11 km), IFS about 9 km. https://open-meteo.com/en/docs/historical-weather-api
- No gauge or radar millimeter figure for New Cairo on 2 Dec was found. Egyptian Streets and Ahram describe "light to moderate showers" before dawn: https://egyptianstreets.com/2026/12/02/rain-sweeps-across-egypt-as-december-begins/ and https://english.ahram.org.eg/UI/Front/Inner.aspx?NewsContentID=584917. The "350,000 m3 in about one hour" claim stays UNVERIFIED.
- Consequence: the reanalysis says "almost no rain", which contradicts the flood. Per the Housing Ministry the proximate cause was a station blockage or fault, not only rainfall. See the scenario design below.

**DEM: GLO-30 tile for New Cairo exists (verified).** HTTP HEAD returned 200 for `Copernicus_DSM_COG_10_N30_00_E031_00_DEM` in the public `copernicus-dem-30m` S3 bucket. The matching 90 m tile (`copernicus-dem-90m`, `Copernicus_DSM_COG_30_N30_00_E031_00_DEM`) also returned 200. So GLO-30 is available for the study area, and the "some country tiles are not released" risk does not apply to this tile. Background on withheld tiles: https://sentinels.copernicus.eu/-/copernicus-dem-30-metre-dataset-now-freely-available and https://docs.digitalearthafrica.org/en/latest/data_specs/COP_DEM_specs.html. Whether the sink analysis ranks 90th St or the Air Force Hospital in the top-N is UNVERIFIED (not run). Note GLO-30 is a surface model (buildings and trees included), and its vertical error on a gently sloped city is not checked.

**OSM: UNVERIFIED.** overpass-api.de returned "permanently banned" for my IP, and I did not try to evade the ban. The kumi.systems mirror returned a non-JSON response (probably overloaded). So there are no OSM completeness counts. What is established: Egypt's Housing Ministry says New Cairo has no separate stormwater network (newsminimalist summary, secondary source: https://www.newsminimalist.com/articles/egypts-housing-ministry-new-cairo-lacks-separate-rain-drainage-network-after-fifth-settlement-flooding-cc75df6d). So public pump/inlet coordinates are unlikely to exist, and sites must be declared as assumptions. Hour-1 action: run the Overpass query yourself from a different network (or use a Geofabrik Egypt extract with osmium). Query road network `highway`, `amenity=hospital`, `man_made=pumping_station`, `manhole=drain`. Docs: https://wiki.openstreetmap.org/wiki/Overpass_API

**Gemini free tier: official page lists no Flash numbers (confirmed).** The fetch of the official rate-limits page (redirects to aistudio.google.com/docs/rate-limits) says "View your active rate limits in AI Studio" and lists free numbers only for other models. https://aistudio.google.com/docs/rate-limits Third-party reports conflict: about 5 RPM / 20 RPD for Flash and 15 RPM / 500 RPD for Flash-Lite (observed on Sep and Oct 2026 per one blog), versus older 250 or 1,500 RPD. Aggregators such as https://aipromptshub.co/blog/gemini-api-free-tier-rate-limits and https://www.aifreeapi.com/en/posts/google-gemini-api-free-tier are not authoritative. Fix: open AI Studio for your own project in hour 1 and screenshot the Limits page for the proposal. Design for about 20 RPD per model, with a cached trace and a deterministic fallback.

**Groq: "100 RPD from 14 Dec" is only in third-party blogs.** Groq's own docs page does not mention it. It lists the Developer-plan base table (for example gpt-oss-120b 30 RPM, 1K RPD, 8K TPM, 200K TPD) and says exact values are in account settings. https://console.groq.com/docs/rate-limits Claimed source of the change is a 1 Dec email, reported by https://klymentiev.com/blog/groq-pricing and https://www.activepieces.com/blog/groq-free-tier-daily-request-limits-2026-guide. Some other sites still show 1,000 RPD. Status: UNVERIFIED. Practical impact: the finals are 28-29 Dec, after 14 Dec, so assume 100 RPD and 10 RPM. Record the demo trace once and replay it, with live calls as a bonus.

**Flood Hub: coverage of Egypt for flash floods is UNVERIFIED, and the 20 km figure is confirmed.** Google's help page: "spatial resolution of 20km x 20km", 24 h lead time, urban areas "across numerous countries", no country list, and Egypt is not named. https://support.google.com/flood-hub/answer/16811681?hl=en Egypt appears on the riverine forecast country list only. Google blog: https://research.google/blog/protecting-cities-with-ai-driven-flash-flood-forecasting/ A 20 km cell cannot resolve 90th Street, so drop it from the pitch unless the Coverage Maps Flash Flood layer visibly covers Cairo (check manually in hour 1).

**Vision accuracy (photo-to-depth): evidence exists but none on Egyptian scenes.**
- STURM-FloodDepth "Flooded Cars" dataset is downloadable (verified via Zenodo API): doi 10.5281/zenodo.14833532, CC-BY-4.0, open access, flooded_cars.zip about 176 MB with train/val/test lists. https://zenodo.org/records/14833532
- FloodVision (zero-shot VLM + knowledge graph): MAE 8.75 cm vs 15.62 cm baseline on 654 crowdsourced New York MyCoast images. Labels are resident-reported proxies. https://arxiv.org/pdf/2509.04772
- FloodLlama (fine-tuned Llama 3.2 11B Vision): reported MAE under 0.8 cm is on synthetic data. Real-world result is a 3-level class accuracy (98.62% vs 86.61% baseline) on 300 STURM photos, authors' own claim. https://arxiv.org/pdf/2608.07562 (search result text was garbled; verify before citing).
- Your "about 10 cm / 30 cm / 12 in" figures were not matched to a source. Cite only FloodVision 8.75 cm (New York, zero-shot) and say "not validated on Egypt". I did not test any model on Egyptian photos.

**Not checked (still UNVERIFIED):** DORA, GeoDisaster, TRACE and Arabic LLM benchmark papers; Waze, Norfolk, FloodTags and ITIDA/EUI winner details; the proposal template (needs a Google login); AOU judges and past winners. My search found no judge list or past editions. A GitHub repo (CC0) "Momen-Sanad/AI-Hackathon-2026" shows a different stated theme and no rules, so it is not a source: https://github.com/Momen-Sanad/AI-Hackathon-2026 The official page is the source: https://www.arabou.edu.kw/AI-summit-2026/hackathon.html (via your docs/02). Recommendation: delete these from the proposal rather than cite from memory.

## B. Concrete fixes per gap

**1. Feasibility (6/12). Submitted 10 Dec demo cut.**
Build only: (a) scenario input as a declared hyetograph (JSON), (b) hotspot list from DEM sinks plus the 4 reported points, (c) OSM routing plus OR-Tools dispatch, (d) LLM trace, (e) Arabic UI. Pre-record the LLM trace as a fixture so the demo does not depend on free-tier quotas. Hour-1 checks, 30 minutes total, tell the team the results: Open-Meteo already done (0.4/0.6 mm/h); GLO-30 tile already 200 OK; OSM extract and AI Studio Limits page remain. The three non-technical blockers (team, mentor, dean-signed letter) are the real critical path: eligibility needs 3-5 members, at least 2 enrolled at the applying university, one PhD/TA mentor, and a dean-signed letter by 10 Dec (docs/02, from the official page). Do these first, in parallel with coding.

**2. Rainfall tool.**
Remove "Open-Meteo = rain tool". State a scenario hyetograph as the input (for example a 1-hour design burst; label it an assumption, not a measurement). Present Open-Meteo honestly as a sanity check: "Reanalysis (ERA5 0.25 deg, IFS 9 km) shows a 0.4-0.6 mm/h peak at 03:00-04:00 on 2 Dec. It cannot resolve convective cells at street scale, which is why the scenario input is explicit." This turns the weakness into an honest-limits point. Do not use minutely_15 anywhere (it is repackaged hourly data).

**3. Case where the LLM agent demonstrably beats the pure optimizer. Use the real conflict in the 2 Dec reporting.**
- Sourced conflict: the Housing Ministry's deputy minister says "no technical fault, 12 pumps running, partial blockage upstream" (Youm7 link above), while Masrawy reports a "عطل" and about an hour of downtime, and a spokesperson reportedly said capacity was exceeded.
- Test design: inject N conflicting or unverified reports (a report that says "station OK" while two citizen reports say a road is under water; a road reported closed that the OSM graph shows open). The pure optimizer takes reports at face value; the agent cross-checks each report against DEM sink score, other reports, and OSM, then flags or down-weights it and re-plans.
- Metric: flooded road-minutes (or served-hotspot count) for baseline "reported-response" vs optimizer-with-trusted-reports vs agent-with-verification, over the same seeded perturbations (for example 20 random corruptions of the report set). Report mean and spread, and show the cases where the agent loses. The honest number is the delta in the corrupted-report condition; on clean input the agent should equal the optimizer, and say so.
- This is self-referential by construction (assumed pump sites, own exposure model). State it in one slide line and mark pump sites "assumed".

**4. Photo-to-depth hero.**
Make it a bonus, not the 30 s hook. Hook on the fallback path: map of New Cairo with the 4 reported hotspots (90th N/S, Gamal Abdel Nasser axis, Air Force Hospital) in red, hit play, the replay floods, the dispatch panel re-assigns the 15 machines (title card cites Youm7) live, with a counter of flooded road-minutes versus the reported response. If the vision step is shown, label it "zero-shot, validated only on New York photos (MAE 8.75 cm, FloodVision)", ship a pre-run example with the model's confidence, and never let routing depend on it.

**5. Scalability (5/7).**
GLO-30 availability is verified for the Cairo tile only. For a second district (Maadi/Alexandria) check its tile with the same HEAD request (tile names follow the pattern N{lat}_00_E{lon}_00). Show a config-only switch in the video: a 10-second cut from the Fifth Settlement to Maadi using only a changed bbox and a new hyetograph. Mark Alexandria as UNVERIFIED for OSM completeness until queried. This is a finals-phase item if time is short (the cut list in the task already defers it).

**6. Real-world impact (8/12).**
Tie each headline number to one article: 15 machines to Youm7 (New Cairo authority) or Telegraph Misr 302279; 40+ machines and 25 suction trucks to Youm7 (Omran); 12 pumps and about 30 lift stations to Youm7/Masrawy; 100-minute commute and 20-minute baseline to Lbraly (https://lbraly.com/archives/51008; this one I did not re-open, so re-check the quote); 2018 ACA findings to Telegraph Misr 302279. Keep the "above half a meter" depth tied to its source in docs/01 and re-check which article states it, since the Telegraph and Almanassa pages I opened do not give a depth. The adoption step should be a mock letter, labeled as a mock, not a real endorsement; do not claim a named contact unless Abdullah actually obtains one. Naming the New Cairo City Authority and the Housing Ministry's deputy minister for utilities as the target users is supported by the cited articles.

**7. Focus (3/5).**
Hero: replay with verified dispatch. One number: flooded road-minutes under reported-response baseline vs optimized vs agent-with-verification. Move failure injection (except the report-corruption test), the ablation, live judge input, citizen channel, district swap and both special prizes to a "post-qualification" slide. Mention one prize only (Best Arabic AI Solution fits the Arabic UI) and only if the Arabic UI is demonstrably finished.

**8. Originality vs WeatherFall (4/5).**
State exactly three differences: (1) replay of a real event (2 Dec) rather than a hand-seeded graph, (2) evidence verification of conflicting reports before dispatch (this is where WeatherFall's committee is theatre), (3) ops-room integration with real road routing and an Arabic UI. Say "inspired by WeatherFall (MIT)" and do not copy code, per docs/03. The comparison relies on your reading of the repo, which I did not re-check.

**9. Evidence quality (5/8) / video structure (UX 10/13).**
Three beats: problem (title card with the cited numbers), one live decision with trace (conflicting report, agent flags it, re-plans), one honest number (delta plus the case where the agent does not help). Correct the Open-Meteo wording to "hourly, ERA5 0.25 deg / IFS about 9 km; 2 Dec peak 0.4-0.6 mm/h". Add an "assumptions" line: pump sites assumed, exposure model own, 4 hotspots journalistic.

## C. Hour-1 checklist (30-45 min, all free)
1. Open AI Studio Limits page, screenshot Gemini Flash limits.
2. Run Overpass from another IP or use a Geofabrik extract, count roads, hospitals, pumping stations, drains.
3. Run the DEM sink analysis on the GLO-30 tile and check whether the 4 reported hotspots rank in the top N. Do not claim it before you see it.
4. Check Flood Hub Coverage Maps (Flash Flood layer) for Cairo.
5. Get the proposal template from the Google Form while logged in.

**Recommendations:**
- Do the non-code blockers first (3-5 members, PhD/TA mentor, dean-signed letter): they gate eligibility and are unresolved, while the data checks take under an hour.
- Fix the evidence map: 15 machines is in Youm7 (2 Dec) and Telegraph Misr article 302279, not article 302190; the Air Force Hospital is in Youm7. Also cite the Housing Ministry's competing figure (40+ machines incl. 25 suction trucks, 12 permanent pumps, about 30 lift stations) and label them machines/suction trucks, not pumps.
- Replace Open-Meteo as 'the rain tool' with a declared scenario hyetograph. Report honestly that ERA5/IFS show only 0.4-0.6 mm/h peak (hourly, 25 km/9 km) on 2 Dec, and never use minutely_15 (repackaged hourly data).
- Build the agent-beats-optimizer case on the real reporting conflict: Housing Ministry says no fault with 12 pumps running, Masrawy says fault with about 1 hour downtime. Inject corrupted or conflicting reports and measure flooded road-minutes for baseline vs optimizer vs agent-with-verification; show where the agent does not help.
- Make photo-to-depth a bonus labeled 'zero-shot, validated only on New York photos (FloodVision MAE 8.75 cm)'; script the 30 s hook on the fallback path (map, replay, machine re-assignment, flooded road-minutes counter).
- Verify manually in hour 1: AI Studio Limits page for Gemini Flash, OSM counts from a non-banned network, DEM sink ranking of the 4 hotspots, Flood Hub flash-flood coverage for Cairo, and the proposal template in the Google Form. Delete every item that stays UNVERIFIED.
- Plan for Groq at 100 requests/day and Gemini Flash at about 20 requests/day: ship a recorded trace fixture and deterministic fallback so the demo and finals do not depend on quotas.
- Cut focus to one hero (verified-dispatch replay) and one number (flooded road-minutes delta); push failure injection, ablation, district swap, live judge input, citizen channel and the second prize to a post-qualification slide.

**Risks:**
- OSM completeness and the DEM sink ranking of the 4 hotspots were not verified (Overpass banned my IP; the mirror returned non-JSON). If OSM roads are thin in the Fifth Settlement or sinks do not rank 90th St and the Air Force Hospital, the replay story weakens.
- Groq 14 Dec limit change and Gemini free-tier numbers rest on third-party blogs or a project's own AI Studio page; actual limits may be lower than assumed at the finals on 28-29 Dec.
- Official accounts of the cause conflict (blockage with 12 pumps working vs fault with about 1 hour downtime vs capacity exceeded); the Egyin article was not opened and the spokesperson claim comes only from a search summary, so cite only what was fetched (Youm7, Masrawy).
- Several figures come from search summaries or a lightweight fetch summarizer rather than full page reads (Shorouk, Egyin, the 100-minute commute on Lbraly, the depth 'above half a meter' source); re-check the exact wording before placing them on a title card.
- No vision accuracy evidence exists for Egyptian scenes. FloodLlama's high accuracy is on synthetic or coarse 3-level classes from the authors' own papers. Any live photo demo could produce a visibly wrong depth in front of judges.
- The evaluation is still self-referential (assumed pump sites, own exposure model, 4 journalistic hotspots); the proposal must state this plainly or a judge will mark it down.
- Team, mentor and dean-signed endorsement letter are unresolved with a 10 Dec deadline; if they slip, no technical work counts. The proposal template inside the Google Form and the AOU judge list remain unseen.

## gap-research:r2

## A. The demo hook: corrected attribution (all verified by fetching the pages today, 8 Dec)

The real 2 Dec record is a **timeline of conflicting official statements**. This is better than a synthetic counter because every claim has a timestamp and a URL.

| Time (2-3 Dec) | Who | Exact claim | Source |
|---|---|---|---|
| 07:00 (fault time, reported later) | Ministry spokesman Amr Khattab | "عطلًا وقع في الساعة السابعة صباحًا بمحطة رفع رئيسية", "استمر العطل لمدة ساعة". He said 29 of 30 lift stations worked, and 12 pumps stopped at one station. The station had just been upgraded, and debris blocked the main feeder pipe. | [Al Mal, 2 Dec 22:43](https://almalnews.com/2151258/%D8%A7%D9%84%D8%A5%D8%B3%D9%83%D8%A7%D9%86-%D8%B9%D8%B7%D9%84-%D8%A8%D9%85%D8%AD%D8%B7%D8%A9-%D8%B1%D9%81%D8%B9-%D8%B1%D8%A6%D9%8A%D8%B3%D9%8A%D8%A9-%D9%81%D9%8A-%D8%A7%D9%84%D9%82%D8%A7%D9%87%D8%B1%D8%A9/); [Masrawy, published 4 Dec 23:09](https://www.masrawy.com/news/news_egypt/details/2026/12/4/3089147/%D8%A7%D9%84%D8%A5%D8%B3%D9%83%D8%A7%D9%86-%D8%AA%D9%83%D8%B4%D9%81-%D8%B3%D8%A8%D8%A8-%D8%BA%D8%B1%D9%82-4-%D9%85%D9%86%D8%A7%D8%B7%D9%82-%D8%A8%D8%B4%D8%A7%D8%B1%D8%B9-%D8%A7%D9%84%D8%AA%D8%B3%D8%B9%D9%8A%D9%86-%D9%81%D9%8A-%D8%A7%D9%84%D8%AA%D8%AC%D9%85%D8%B9-%D8%A7%D9%84%D8%AE%D8%A7%D9%85%D8%B3) |
| 14:30 | New Cairo city authority (جهاز) | "أكد الجهاز جاهزية محطات الصرف والمعدات وفرق الطوارئ والمولدات". "تم الدفع بـ15 معدة، بالإضافة إلى المعدات الخفيفة". Roads named: 90th North/South axes and the Air Force Hospital area. **Gamal Abdel Nasser is NOT in this article.** | [Youm7 7640718](https://www.youm7.com/story/2026/12/2/%D8%AC%D9%87%D8%A7%D8%B2-%D8%A7%D9%84%D9%82%D8%A7%D9%87%D8%B1%D8%A9-%D8%A7%D9%84%D8%AC%D8%AF%D9%8A%D8%AF%D8%A9-%D9%8A%D8%AF%D9%81%D8%B9-%D8%A8%D9%8015%D9%85%D8%B9%D8%AF%D8%A9-%D9%84%D8%B1%D9%81%D8%B9-%D8%AA%D8%AC%D9%85%D8%B9%D8%A7%D8%AA-%D9%85%D9%8A%D8%A7%D9%87-%D8%A7%D9%84%D8%A3%D9%85%D8%B7%D8%A7%D8%B1-%D8%A8%D8%A7%D9%84%D8%AA%D8%AC%D9%85%D8%B9/7640718) |
| 14:45 | Same authority statement, other outlet | "بعض النقاط بمحوري التسعين الجنوبي والتسعين الشمالي ومحور جمال عبد الناصر شهدت تجمعات". **The Gamal Abdel Nasser axis comes from Telegraph Misr, not Youm7.** The page does not mention the Air Force hospital. | [Telegraph Misr 302190](https://www.egypttelegraph.com/article/302190/%D8%BA%D8%B1%D9%82-%D8%A7%D9%84%D8%AA%D8%AC%D9%85%D8%B9-%D8%A7%D9%84%D8%AE%D8%A7%D9%85%D8%B3-%D8%A8%D8%B9%D8%AF-%D8%A3%D9%85%D8%B7%D8%A7%D8%B1-%D8%A7%D9%84%D9%81%D8%AC%D8%B1-%D8%B4%D9%84%D9%84) |
| 21:41 | Deputy Housing Minister Ahmed Omran, on Youm7 | "عطل طارئ في محطة رفع واحدة فقط من أصل قرابة 30"; the station is named **"محطة رفع مركز المدينة"**; "استغرق تطهيره نحو ساعة"; 12 pumps; 40+ machines and 25 suction trucks; "لن تتكرر". **Youm7 does NOT say "no fault".** | [Youm7 7641201](https://www.youm7.com/story/2026/12/2/%D9%86%D8%A7%D8%A6%D8%A8-%D9%88%D8%B2%D9%8A%D8%B1-%D8%A7%D9%84%D8%A5%D8%B3%D9%83%D8%A7%D9%86-%D8%AA%D8%AC%D9%85%D8%B9%D8%A7%D8%AA-%D8%A7%D9%84%D8%A3%D9%85%D8%B7%D8%A7%D8%B1-%D8%A8%D8%A7%D9%84%D9%82%D8%A7%D9%87%D8%B1%D8%A9-%D8%A7%D9%84%D8%AC%D8%AF%D9%8A%D8%AF%D8%A9-%D8%A3%D8%B2%D9%85%D8%A9-%D8%B9%D8%A7%D8%B1%D8%B6%D8%A9-%D9%84%D9%86/7641201) |
| 21:43 | Housing Minister | Headline "تعطل محطة رفع ... سبب وجود تجمعات الأمطار". The body criticizes "عدم الإعلان عن وجود عطل بمحطة رفع الصرف الصحي". | [Masrawy 3088216](https://www.masrawy.com/news/realestate-news/details/2026/12/2/3088216/%D9%88%D8%B2%D9%8A%D8%B1%D8%A9-%D8%A7%D9%84%D8%A5%D8%B3%D9%83%D8%A7%D9%86-%D8%AA%D8%B9%D9%84%D9%82-%D8%B9%D9%84%D9%89-%D9%88%D8%AC%D9%88%D8%AF-%D8%AA%D8%AC%D9%85%D8%B9%D8%A7%D8%AA-%D9%84%D9%85%D9%8A%D8%A7%D9%87-%D8%A7%D9%84%D8%A3%D9%85%D8%B7%D8%A7%D8%B1-%D8%A8%D8%A7%D9%84%D8%AA%D8%AC%D9%85%D8%B9-%D8%A7%D9%84%D8%AE%D8%A7%D9%85%D8%B3-%D9%88%D8%AA%D9%83%D8%B4%D9%81-%D8%A7%D9%84%D8%B3%D8%A8%D8%A8) |
| 3 Dec 00:45 | Omran, paraphrased by EgyIn | The station "لم تتعرض لأي أعطال فنية". There was a blockage before the water reached the station, and all 12 pumps ran at full capacity. **This is where "no fault" comes from, and it contradicts Youm7 21:41 and Khattab.** | [EgyIn 164385](https://www.egyin.com/article/164385/%D9%84%D9%85%D8%A7%D8%B0%D8%A7-%D8%BA%D8%B1%D9%82%D8%AA-%D8%A7%D9%84%D8%AA%D8%AC%D9%85%D8%B9-%D8%A7%D9%84%D8%AE%D8%A7%D9%85%D8%B3-%C2%AB%D8%A7%D9%84%D8%A5%D8%B3%D9%83%D8%A7%D9%86%C2%BB-%D8%AA%D9%83%D8%B4%D9%81-%D9%85%D9%81%D8%A7%D8%AC%D8%A3%D8%A9-%D8%A8%D8%B4%D8%A3%D9%86-%D9%85%D8%AD%D8%B7%D8%A9-%D8%A7%D9%84%D8%B6%D8%AE) |
| 3 Dec 17:23 | Minister | Removed the deputy head of the New Cairo Development Authority (name not given) and referred the matter for investigation. | [Youm7 7642087](https://www.youm7.com/story/2026/12/3/%D8%A7%D8%B3%D8%AA%D8%A8%D8%B9%D8%A7%D8%AF-%D9%85%D8%B3%D8%A4%D9%88%D9%84-%D9%85%D9%86-%D9%85%D9%86%D8%B5%D8%A8%D9%87-%D8%A8%D8%B3%D8%A8%D8%A8-%D8%BA%D8%B1%D9%82-%D8%A7%D9%84%D8%AA%D8%AC%D9%85%D8%B9-%D8%A8%D8%A7%D9%84%D8%A3%D9%85%D8%B7%D8%A7%D8%B1-%D9%81%D9%8A%D8%AF%D9%8A%D9%88/7642087) |

Corrections to the strategy:
- The conflict is **real and checkable**. The 14:30 authority statement ("stations ready") comes before the 21:43 minister statement (an undisclosed fault).
- The statements also contradict each other internally. Khattab says a 1 h fault at 07:00. Yet the authority was still handling pooled water at 14:30, which is 7.5 h after the fault.
- Omran's two accounts also differ: "emergency fault" (Youm7) versus "no technical fault, upstream blockage" (EgyIn).
- The hook must not say "Youm7 says no fault". Say "the ministry's own statements differ: fault vs no fault".
- Masrawy's body is now confirmed (the earlier UNVERIFIED claim). It says "العطل استمر لمدة ساعة", and the 1 h figure also appears in Youm7 and Al Mal.
- The 15 machines in Telegraph Misr 302279 is confirmed ("جرى الدفع بنحو 15 معدة، إلى جانب المعدات الخفيفة"). The Administrative Control Authority 2018 findings are also confirmed ([Telegraph Misr 302279](https://www.egypttelegraph.com/article/302279/%D8%BA%D8%B1%D9%82%D8%AA-%D9%81%D9%8A-%D8%B4%D8%A8%D8%B1-%D9%85%D9%8A%D9%87-%D8%A7%D9%84%D8%A3%D9%85%D8%B7%D8%A7%D8%B1-%D8%AA%D9%83%D8%B4%D9%81-%D8%B3%D9%88%D8%A1%D8%A9)): "الأمطار ... تجاوزت القدرة الاستيعابية لمحطات الرفع", "أعطال جسيمة وجوهرية بعدد من الطلمبات", handover violations, and "غياب التنسيق بين وزارات الإسكان والكهرباء والنقل ومحافظة القاهرة".
- The ministry's four named areas are confirmed ([Masrawy 3089147](https://www.masrawy.com/news/news_egypt/details/2026/12/4/3089147/%D8%A7%D9%84%D8%A5%D8%B3%D9%83%D8%A7%D9%86-%D8%AA%D9%83%D8%B4%D9%81-%D8%B3%D8%A8%D8%A8-%D8%BA%D8%B1%D9%82-4-%D9%85%D9%86%D8%A7%D8%B7%D9%82-%D8%A8%D8%B4%D8%A7%D8%B1%D8%B9-%D8%A7%D9%84%D8%AA%D8%B3%D8%B9%D9%8A%D9%86-%D9%81%D9%8A-%D8%A7%D9%84%D8%AA%D8%AC%D9%85%D8%B9-%D8%A7%D9%84%D8%AE%D8%A7%D9%85%D8%B3)): جنوب الأكاديمية, منطقة المستثمرين, أمام الجامعة الأمريكية, تقاطع النائب العام.
  - Youm7 and EgyIn use a different list: the Air Force Hospital and "حي النائب العام". Use the ministry's four for the hotspots and cite the source.
- The "backflow" wording is confirmed only as a summary. The 'ارتدت المياه' phrase is from search summaries of Youm7 and Al Mal, not read verbatim. Mark it **UNVERIFIED verbatim**.
- The strategy's cause story is also contradicted by Khattab: debris was carried by rain "إلى فتحات صرف المطر" and blocked the feeder pipe. The cause is a blockage and debris, not terrain.

## B. Gap 1: circular evaluation (non-circular checks that fit in about 8 h)

1. **Real-claims held-out set from the timeline above.**
   - Hand-label about 15 to 25 timestamped statements in Arabic from these 7+ sources. Add the 2018 Administrative Control Authority findings from Telegraph Misr 302279.
   - Labels: station status (ready / fault / no fault), duration, areas. Keep the set fixed and written before running the agent. The ground truth is "which statements conflict", checked by Abdullah.
   - Report precision/recall of conflict detection for a rule baseline (regex and keyword) against the LLM. A rule baseline cannot reconcile "جاهزية" with "عطل" or "تأثرت بتوقف" across paraphrases.
   - This is small (n about 20), so say so on screen. It is still non-circular, because the data is public and not produced by our own model.
2. **Do not claim depth ground truth for 2 Dec.** ERA5 (0.25 degree reanalysis, via Open-Meteo archive at 30.03N, 31.47E) shows only 0.4 mm at 03:00 and 0.4 mm at 04:00 on 2 Dec, and 1.1 mm total over 1 to 3 Dec ([API call run today](https://archive-api.open-meteo.com/v1/archive?latitude=30.03&longitude=31.47&start_date=2026-12-01&end_date=2026-12-03&hourly=precipitation&models=era5&timezone=Africa%2FCairo)).
   - Gridded rain badly under-represents the localized event. That matches the press: the cause was a lift-station fault and blockage, not rain volume.
   - So frame the replay as an **incident-timeline replay (reports and decisions)**, not a flood-depth replay.
   - The earlier "ERA5 and IFS hourly verified" claim now has a number. It cannot validate flood depth.
3. **Arabic crisis-tweet corpus (optional, probably too heavy).** [Kawarith](https://github.com/alaa-a-a/kawarith) has gold labels for 3 flood events (Jordan, Kuwait-18, Hafr Albatin-19) and is CC BY-NC 4.0. **It publishes tweet IDs only**, so the text must be rehydrated with Twarc. X API access cost and access are UNVERIFIED. Skip it for 10 Dec. Cite it only as future work. Paper: [aclanthology.org/2021.wanlp-1.5](https://aclanthology.org/2021.wanlp-1.5.pdf).
4. **Name the framing honestly.** Say "dispatch reasoning verified against sourced reports; simulated numbers marked". Do not say "agent beats optimizer".

## C. Gap 5: the LLM's added value (what a rule cannot do)

- **Free-text Arabic claim extraction and cross-source reconciliation.** Turn the heterogeneous statements above into structured claims (station, status, time, source) and flag conflicts. The same fact appears as "عطل طارئ", "تعطل", "توقف 12 طلمبة", "انسداد جزئي" and "لم تتعرض لأي أعطال فنية".
- **Live in the demo.** Paste or fetch 2 to 3 of the exact articles above, and show the agent extracting the claims and flagging the conflict on screen. A recorded trace is then optional.
- Show the baseline score for a rule-only version next to the LLM score, from the held-out set in B.1.
- Related benchmark for the proposal: OffQuery, "Right Answers, Wrong States", covers hidden-information failures in multi-agent disaster response ([arXiv 2610.01244](https://arxiv.org/html/2610.01244v1)). It was returned by search; I did not read it. DisasterBench ([arXiv 2605.27957](https://arxiv.org/pdf/2605.27957)) covers tool planning with 233 tasks (search summary only). Use them only as related work, with UNVERIFIED details.

## D. Gap 4 and feasibility: data and tool gates (tested today)

- **Overpass is not usable now.**
  - overpass-api.de and z.overpass-api.de return "You are permanently banned ... install your own Overpass API" from this machine (confirms the IP-block risk).
  - overpass.private.coffee and overpass.kumi.systems returned "open64: No such file or directory /opt/osm/db//osm3s_osm_base" (backend down at the time). maps.mail.ru returned 504. overpass.openstreetmap.fr returned "only available to white-listed usages".
  - The [OSM wiki](https://wiki.openstreetmap.org/wiki/Overpass_API) says AC3 asks users to "please be fair and use the Geofabrik extract for bulk downloads". It states no general daily cap.
  - **Fix: use one fixed Geofabrik extract and drop Overpass.** The Egypt PBF is **179,420,897 bytes**, Last-Modified 7 Dec 2026, at `https://download.geofabrik.de/africa/egypt/egypt-latest.osm.pbf` (a 307 redirect to egypt-261207.osm.pbf was observed). Cut the bbox locally with osmium or pyrosm.
  - **OSM completeness for the Fifth Settlement is STILL UNTESTED**, because no Overpass instance worked. Count highways and buildings from the local PBF in hour 1.
- **GLO-30 DEM.**
  - The N30 E031 tile returns HTTP 200 (49,536,822 bytes).
  - **The N29 E031 tile also returns 200 (45,238,261 bytes).**
  - The Fifth Settlement is near 30.0 N, so it may straddle two tiles. This is UNVERIFIED for specific hotspots; check the coordinates, and fetch both tiles if needed. The tile URL pattern was `https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N29_00_E031_00_DEM/Copernicus_DSM_COG_10_N29_00_E031_00_DEM.tif`.
  - Since the cause was not terrain, drop the DEM sink ranking. Use the ministry's four areas as the hotspot list.
- **Open-Meteo 15-minute data: now confirmed.** The docs say: "Only available in Central Europe and North America. Other regions use interpolated hourly data" ([open-meteo.com/en/docs](https://open-meteo.com/en/docs)). Egypt is not in the covered regions, so do not sell 15-minute rain as real resolution.
- **LLM free-tier limits (still open).**
  - [Gemini rate-limits page](https://aistudio.google.com/docs/rate-limits) lists no free RPM/TPM/RPD for standard text models. It says limits "can be viewed in Google AI Studio". UNVERIFIED: check the AI Studio quota page for your key.
  - [Groq rate-limits page](https://console.groq.com/docs/rate-limits) shows Developer-plan base limits: openai/gpt-oss-120b 30 RPM, 1K RPD, 8K TPM, 200K TPD. It has no free-plan table.
  - The 8K TPM cap is tight for pasted Arabic articles. Truncate inputs, or pre-extract the claim sentences.
- **Flood Hub.** The Flood Hub help page was only seen in search summaries. It says urban flash-flood forecasts use a 20 km x 20 km grid for the next 24 h and that Egypt is on the covered-locations list. The covered-locations page is [support.google.com/flood-hub/answer/16508958](https://support.google.com/flood-hub/answer/16508958?hl=en). Whether Egypt has flash-flood coverage is **UNVERIFIED**. A 20 km grid is also too coarse for a district. Drop the claim, as the judge suggested.

## E. Team, mentor and letter (blocking; all from the official page, read today)

Source: [hackathon page](https://www.arabou.edu.kw/AI-summit-2026/hackathon.html).
- Mentor: "One faculty mentor (a PhD holder or a teaching assistant)". A TA qualifies, which is the fastest route.
- Letter: "One faculty endorsement letter per team, listing the team members and their supervisor, signed by the Dean or an authorized delegate (no stamp required)." It is due with the application by 10 Dec.
  - An authorized delegate (for example a vice-dean for student affairs) can sign. No stamp is needed, so a scanned signed PDF is likely fine. UNVERIFIED: the form's upload type and file-size rules.
- Team: 3 to 5 members, at least 2 currently enrolled at the university the team applies under, fresh graduates allowed, mixed universities allowed.
  - Fastest legal team: Abdullah plus 1 enrolled classmate from the same faculty applying under that faculty, plus 1 to 2 others from anywhere (including fresh graduates).
- The page does not give a contact email or phone, FAQ, or proposal-template contents. Those remain unseen without a Google login. Open the form while logged in today and copy the fields.
- The page confirms "Each faculty may nominate at most 2 teams per track", so ask the dean's office early whether the quota is already used.

## F. Gaps 3 and 6 (impact, scale) and per-criterion fixes

- **Impact numbers (all sourced).**
  - 4 affected areas (names above).
  - 1 station of about 30 failed, with 12 pumps stopping for about 1 h (Khattab, Youm7).
  - 40+ machines and 25 suction trucks.
  - Reporting delay was named as an aggravating factor: "عدم إبلاغ الجهات المعنية والمرور ووزارة الداخلية في الوقت المناسب" ([Masrawy 3089147](https://www.masrawy.com/news/news_egypt/details/2026/12/4/3089147/%D8%A7%D9%84%D8%A5%D8%B3%D9%83%D8%A7%D9%86-%D8%AA%D9%83%D8%B4%D9%81-%D8%B3%D8%A8%D8%A8-%D8%BA%D8%B1%D9%82-4-%D9%85%D9%86%D8%A7%D8%B7%D9%82-%D8%A8%D8%B4%D8%A7%D8%B1%D8%B9-%D8%A7%D9%84%D8%AA%D8%B3%D8%B9%D9%8A%D9%86-%D9%81%D9%8A-%D8%A7%D9%84%D8%AA%D8%AC%D9%85%D8%B9-%D8%A7%D9%84%D8%AE%D8%A7%D9%85%D8%B3))). This is the pain point the agent addresses: **detect, verify and escalate faults faster**.
  - 2018 recurrence with Administrative Control Authority findings, including "غياب التنسيق" between ministries and the governorate ([Telegraph Misr 302279](https://www.egypttelegraph.com/article/302279/%D8%BA%D8%B1%D9%82%D8%AA-%D9%81%D9%8A-%D8%B4%D8%A8%D8%B1-%D9%85%D9%8A%D9%87-%D8%A7%D9%84%D8%A3%D9%85%D8%B7%D8%A7%D8%B1-%D8%AA%D9%83%D8%B4%D9%81-%D8%B3%D9%88%D8%A1%D8%A9)).
  - Do NOT use the 350,000 m3 figure, the Lbraly "20 to 100 minutes" resident quote, or the Flood Hub and "hoax" lines. They are unverified and cost evidence points.
  - Real contact for a quote: none found. UNVERIFIED. The public record names the new deputy head Hossam Hosny Abul-Ela ([Youm7 7642087](https://www.youm7.com/story/2026/12/3/%D8%A7%D8%B3%D8%AA%D8%A8%D8%B9%D8%A7%D8%AF-%D9%85%D8%B3%D8%A4%D9%88%D9%84-%D9%85%D9%86-%D9%85%D9%86%D8%B5%D8%A8%D9%87-%D8%A8%D8%B3%D8%A8%D8%A8-%D8%BA%D8%B1%D9%82-%D8%A7%D9%84%D8%AA%D8%AC%D9%85%D8%B9-%D8%A8%D8%A7%D9%84%D8%A3%D9%85%D8%B7%D8%A7%D8%B1-%D9%81%D9%8A%D8%AF%D9%8A%D9%88/7642087)). The user must decide whether to contact anyone; I contacted no one. A safer substitute is a resident quote already printed in the press (EgyIn: "بيوتنا بتغرق كل سنة"), cited with the URL from docs/01.
- **Scalability.**
  - A second district is cheap with the single Egypt PBF: run the same pipeline on a second bbox from config, using the same GLO-30 S3 pattern.
  - Hotspots are the only per-district input. Say "two bboxes from config" only after the second run actually completes.
- **Cut list (feasibility).** Cut the DEM sink step (not causal). Use the Geofabrik extract. Use a greedy allocator unless OR-Tools passes in hour 1. Use the ministry's four areas as hotspots. Machine start sites remain assumed, so label them as assumptions on screen.
- **Originality.** Cite [WeatherFall](https://github.com/roberto3554/WeatherFall) as inspiration. Per docs/03 it simulates a hand-seeded Miami graph with an LLM debate. Ours reconciles real, timestamped Arabic statements. The WeatherFall details rest on docs/03 only; I did not re-read the repo.

## G. What remains UNVERIFIED
- Whether Egypt has Flood Hub flash-flood coverage.
- Overpass-based OSM completeness (no working instance today).
- Gemini free-tier numbers for text models.
- Verbatim "ارتدت المياه" (backflow) wording.
- The Lbraly and petabencana claims (dropped by recommendation).
- AOU proposal template and judging panel.
- Any named real contact or quote source.
- Hotspot elevations versus the DEM.
- Whether a signed scanned letter is accepted by the form.

**Recommendations:**
- Rewrite the hook as a timeline of conflicting official statements, each with a timestamp and a URL. Authority 14:30 says stations are ready (Youm7 7640718); minister 21:43 criticizes an undisclosed fault (Masrawy 3088216); Omran says 'emergency fault' on Youm7 21:41 but 'no technical fault' on EgyIn 00:45. Do not say 'Youm7 says no fault', and do not attribute Gamal Abdel Nasser to the Youm7 15-machines article (it is in Telegraph Misr 302190).
- Replace the circular evaluation with a held-out set of 15 to 25 real Arabic statements from these sources, labelled by hand before running the agent. Report conflict-detection P/R for a rule baseline versus the LLM, and state n on screen.
- Make the LLM do what rules cannot: free-text Arabic claim extraction and cross-source reconciliation, run live on 2 or 3 pasted articles. Keep the recorded trace only as backup.
- Do not claim a depth replay. ERA5 shows 0.4 mm at 03:00 and 0.4 mm at 04:00 on 2 Dec (1.1 mm over 1 to 3 Dec), so gridded rain cannot validate the flood. Frame the replay as an incident-timeline replay.
- Use the ministry's four areas as hotspots (جنوب الأكاديمية, منطقة المستثمرين, أمام الجامعة الأمريكية, تقاطع النائب العام). Drop the DEM sink step, because the cause was a blockage and debris, not terrain.
- Switch OSM to the single Geofabrik Egypt PBF (179,420,897 bytes, 7 Dec 2026), since overpass-api.de permanently bans this IP and the mirrors tried were down. Test completeness locally in hour 1. Fetch both GLO-30 tiles N29 and N30 E031 if the DEM is used.
- Resolve team, TA mentor and dean-or-delegate letter today. The rules allow a TA as mentor, mixed-university teams, at least 2 enrolled students from the applying university, and no stamp on the letter. Open the Google Form logged in to copy the proposal template.
- Drop the Flood Hub, 'hoax', 350,000 m3 and Lbraly lines. Check the Gemini free-tier quota in AI Studio, and plan around Groq's 8K TPM cap by sending only extracted claim sentences.

**Risks:**
- The conflict is between official statements, not an agent-discovered ground truth. n is about 20 hand-labelled claims, so say 'small held-out set' on screen.
- Khattab's '1 h fault at 07:00' and the 14:30 authority statement mix several outlets and paraphrases. The 'backflow' wording is verified only from search summaries, not verbatim.
- Overpass was down or banned for all mirrors tried, so OSM completeness for the Fifth Settlement is untested. If the Geofabrik extract is sparse, the routing demo may need a hand-curated road subset.
- Gemini free-tier quotas for text models are not documented on the public page, and Groq's 8K TPM cap can throttle a live Arabic demo. Keep a recorded fallback.
- Team, mentor and signed letter are still open with about 2 days left. This blocks submission regardless of code. The form may also enforce the 2-team-per-faculty quota.
- The Kawarith labelled data is IDs-only and CC BY-NC. Do not plan on it for 10 Dec.
- Names, quotes and a real contact are not available from this research. Naming officials in the video carries reputational and legal risk, so use titles as the sources do.
- I did not read the OffQuery and DisasterBench papers, only search snippets. Cite them cautiously.
