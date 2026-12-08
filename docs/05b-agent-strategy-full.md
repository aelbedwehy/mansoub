# Full agent strategy (round 2 version, judged 68/100)

> Produced by the 2026-12-08 research loop. The focused direction we adopt is in 05-strategy.md.

# Mansoub (منسوب): revised strategy, AOU AI Summit 2026 Hackathon, Agentic AI track

Date: 2026-12-08. Application due 10 Dec (~40 working hours). Finals 28-29 Dec, Cairo.
Changes vs the previous draft: scope cut to one hero and one number; the rain tool replaced by a declared scenario; the agent given a case where it must beat the optimizer; every number tied to one article; unverifiable claims deleted or marked UNVERIFIED.

---

## 1. Thesis and name

**Thesis:** Mansoub is an Arabic-first agentic operations room that replays the 2 Dec 2026 New Cairo flood and shows that cross-checking conflicting field reports before dispatch reduces flooded road-minutes compared with taking reports at face value.

**Name:** منسوب (Mansoub, "water level"). Alternative: تصريف (Tasreef). Tagline: "قبل ما تبعت الطلمبة، اتأكد من البلاغ".

**Three real differences from WeatherFall (inspired by it, MIT, no code reused):**
1. Replay of a real event (2 Dec) instead of a hand-seeded graph.
2. Evidence verification of conflicting reports before dispatch.
3. Real road routing (OSM) plus an Arabic ops-room UI.

The "nothing closes this loop" claim is the team's own judgment and is NOT made in the proposal. We say only: PetaBencana's own adopters call it a "second opinion" and flag hoax risk (https://restofworld.org/2021/hi-im-disaster-bot/, https://info.petabencana.id/200228).

---

## 2. Hero feature and the first 30 seconds

**Hero: replay with verified dispatch.** One number: **flooded road-minutes**, for (a) reported-response baseline, (b) optimizer on reports at face value, (c) agent with verification.

**Seconds 0-30 (works with no vision dependence):**
- 0-6 s: title card, each figure with its own source, never mixed:
  - "15 machines (New Cairo authority), Youm7, 2 Dec": https://www.youm7.com/story/2026/12/2/%D8%AC%D9%87%D8%A7%D8%B2-%D8%A7%D9%84%D9%82%D8%A7%D9%87%D8%B1%D8%A9-%D8%A7%D9%84%D8%AC%D8%AF%D9%8A%D8%AF%D8%A9-%D9%8A%D8%AF%D9%81%D8%B9-%D8%A8%D9%8015%D9%85%D8%B9%D8%AF%D8%A9-%D9%84%D8%B1%D9%81%D8%B9-%D8%AA%D8%AC%D9%85%D8%B9%D8%A7%D8%AA-%D9%85%D9%8A%D8%A7%D9%87-%D8%A7%D9%84%D8%A3%D9%85%D8%B7%D8%A7%D8%B1-%D8%A8%D8%A7%D9%84%D8%AA%D8%AC%D9%85%D8%B9/7640718 (also Telegraph Misr article 302279: https://www.egypttelegraph.com/article/302279/%D8%BA%D8%B1%D9%82%D8%AA-%D9%81%D9%8A-%D8%B4%D8%A8%D8%B1-%D9%85%D9%8A%D9%87-%D8%A7%D9%84%D8%A3%D9%85%D8%B7%D8%A7%D8%B1-%D8%AA%D9%83%D8%B4%D9%81-%D8%B3%D9%88%D8%A1%D8%A9)
  - "40+ machines incl. 25 suction trucks (Housing Ministry deputy minister)", Youm7: https://www.youm7.com/story/2026/12/2/%D9%86%D8%A7%D8%A6%D8%A8-%D9%88%D8%B2%D9%8A%D8%B1-%D8%A7%D9%84%D8%A5%D8%B3%D9%83%D8%A7%D9%86-%D8%AA%D8%AC%D9%85%D8%B9%D8%A7%D8%AA-%D8%A7%D9%84%D8%A3%D9%85%D8%B7%D8%A7%D8%B1-%D8%A8%D8%A7%D9%84%D9%82%D8%A7%D9%87%D8%B1%D8%A9-%D8%A7%D9%84%D8%AC%D8%AF%D9%8A%D8%AF%D8%A9-%D8%A3%D8%B2%D9%85%D8%A9-%D8%B9%D8%A7%D8%B1%D8%B6%D8%A9-%D9%84%D9%86/7641201
  - Say "machines" (معدات), not "pumps". The "12 pumps" are the permanent lift station, not the field fleet.
- 6-14 s: Arabic RTL map of the Fifth Settlement. Reported hotspots in red: 90th St North/South, Gamal Abdel Nasser axis, Air Force Hospital area (Youm7 15-machines article above; Telegraph Misr 302190 confirms the 90th and Gamal Abdel Nasser axes).
- 14-26 s: press play. The scenario replays; the dispatch panel shows a conflicting report ("station OK" vs two citizen reports of a road under water). The agent flags the unverified report in the trace and re-assigns the machines.
- 26-30 s: the flooded road-minutes counter drops vs the reported-response baseline.

The photo-to-depth feature is a **bonus** after the hook, never in the first 30 s and never required by routing.

---

## 3. Architecture

### Non-LLM backbone (deterministic, always runs)
1. **Scenario input (replaces the "rain tool").** A declared hyetograph in JSON, for example a 1-hour design burst, labelled as an assumption, not a measurement.
   - Open-Meteo is shown only as an honest sanity check, never as the rain source. Reanalysis for 2 Dec at New Cairo is hourly: ERA5 (0.25 deg) peak 0.4 mm/h, IFS (~9 km) peak 0.6 mm/h, both around 03:00-04:00 (our own reading of the API; ERA5-Land returned no values). Docs: https://open-meteo.com/en/docs/historical-weather-api
   - Slide line: "Reanalysis cannot resolve street-scale convective rain, so the scenario input is explicit."
   - Do NOT use `minutely_15`: for Egypt it is repackaged hourly data.
   - Do NOT use the 350,000 m3 figure (UNVERIFIED). Press describes only "light to moderate showers" before dawn: https://egyptianstreets.com/2026/12/02/rain-sweeps-across-egypt-as-december-begins/ and https://english.ahram.org.eg/UI/Front/Inner.aspx?NewsContentID=584917
   - Context for the story: the Housing Ministry attributes the incident to a partial blockage at the "City Center" lift station (one of ~30), cleared in about an hour (Youm7 40+ machines article above); Masrawy reports a fault ("عطل") and about an hour of downtime: https://www.masrawy.com/news/news_egypt/details/2026/12/2/3088230/%D8%A7%D9%84%D8%A5%D8%B3%D9%83%D8%A7%D9%86-%D8%AA%D8%B9%D8%B7%D9%84-%D9%85%D8%AD%D8%B7%D8%A9-%D9%88%D8%A7%D8%AD%D8%AF%D8%A9-%D9%85%D9%86-30-%D9%85%D8%AD%D8%B7%D8%A9-%D8%B1%D9%81%D8%B9-%D8%B3%D8%A8%D8%A8-%D8%A3%D8%B2%D9%85%D8%A9-%D8%A7%D9%84%D8%A3%D9%85%D8%B7%D8%A7%D8%B1-%D8%A8%D8%A7%D9%84%D8%AA%D8%AC%D9%85%D8%B9
2. **Terrain tool.** Copernicus GLO-30 DEM; the New Cairo tile `Copernicus_DSM_COG_10_N30_00_E031_00_DEM` returned HTTP 200 in the public `copernicus-dem-30m` bucket (verified by HEAD request, 2026-12-08). Background: https://registry.opendata.aws/copernicus-dem/ and https://docs.digitalearthafrica.org/en/latest/data_specs/COP_DEM_specs.html. Sink depth = filled minus raw DEM using WhiteboxTools (https://jblindsay.github.io/wbt_book/available_tools/hydrological_analysis.html).
   - Limits: it is a surface model (buildings and trees included), 30 m is coarse, pit-filling can hide underpasses (https://www.irpi.cnr.it/conference-files/geomorphometry-2020/4.pdf).
   - UNVERIFIED until run: that sinks rank 90th St or the Air Force Hospital in the top-N. If not, use the 4 reported points as a labelled manual hotspot list and say so.
3. **Routing tool.** OSMnx + NetworkX on a graph copy with flooded edges removed. https://osmnx.readthedocs.io/en/latest/internals-reference.html
   - OSM completeness for the Fifth Settlement: UNVERIFIED (Overpass blocked our IP; run from another network or a Geofabrik Egypt extract in hour 1).
4. **Dispatch optimizer.** OR-Tools assignment/MIP over travel times from the router. https://developers.google.com/optimization/routing/cvrp
   - Budget: 15 machines (Youm7, above). Machine start sites are **assumed** and labelled so; no public pump/inlet coordinates found. Housing Ministry says New Cairo has no separate stormwater network (secondary source, newsminimalist summary): https://www.newsminimalist.com/articles/egypts-housing-ministry-new-cairo-lacks-separate-rain-drainage-network-after-fifth-settlement-flooding-cc75df6d
5. **Scorer.** Flooded road-minutes weighted by assumed critical sites (hospital). A labelled simple exposure model, not hydraulics.

### Agent layer (the part that must add value)
- **Verifier agent** cross-checks every incoming report against DEM sink score, other reports, and the OSM graph (e.g., a road reported closed that the graph shows open; "station OK" vs two citizen reports of water). Output per report: accept / down-weight / flag, with reason. Down-weighted reports change the optimizer's input weights.
- **Dispatch agent** proposes and explains the allocation in Arabic; the optimizer still produces the final numbers, so the agent cannot invent capacity. The agent's added value is **only the verification step upstream of the optimizer**, and that is exactly what we measure (section 4).
- **Photo-to-depth (bonus tool).** Multimodal LLM with a structured prompt, depth classes. Label on screen: "zero-shot, validated only on New York photos (FloodVision, MAE 8.75 cm), not validated on Egyptian scenes." Source: https://arxiv.org/pdf/2509.04772. Test data: STURM "Flooded Cars" dataset, CC-BY-4.0, ~176 MB: https://zenodo.org/records/14833532. Drop the earlier "~10 cm / ~30 cm / ~12 in" figures (not matched to a source).

### Framework and models
- Plain Python function-calling, Pydantic tools, hand-written loop, full trace. No new framework.
- One Gemini Flash-class model. Official limits page lists no Flash numbers (https://aistudio.google.com/docs/rate-limits). Third-party reports conflict (UNVERIFIED); design for ~20 requests/day per model. Groq "100 RPD from 14 Dec" is third-party only (UNVERIFIED; Groq docs: https://console.groq.com/docs/rate-limits); assume it and do not depend on Groq.
- **Record the LLM trace once as a fixture and replay it**; live calls are a bonus. Hour 1: screenshot the AI Studio Limits page for our own project.

### Fallback (visible)
LLM unavailable: replay the recorded trace, optimizer runs alone, badge "deterministic mode".

---

## 4. Evaluation shown to judges (one headline, honest)

**Core test: corrupted-report condition.** Same seeded scenario, N = 20 random corruptions of the report set (a false "OK", a duplicated report, a phantom closed road, a dropped true report).
- Arms: (a) reported-response baseline (machines at the three reported areas), (b) optimizer on reports at face value, (c) agent-with-verification + optimizer.
- Metric: mean and spread of flooded road-minutes; hotspots served.
- Honesty rules: on clean input the agent should equal the optimizer, and we say so. We show the runs where the agent loses or does not help. If the measured delta is zero, we report zero.
- One-line limits on the slide: machine sites assumed, exposure model our own, only 4 journalistic hotspots (so this tests decision robustness, not forecast accuracy).

**Secondary (one slide, small):** hotspot rank of the 4 reported points in the DEM sink ranking, reported as hit/miss, only if run.

Deferred to post-qualification: ablation with/without tools, vision error table, tool-call-quality benchmark (DORA, GeoDisaster, TRACE papers not opened by us: UNVERIFIED, not cited).

---

## 5. Scope and plan

### Blockers first (hour 0-3, in parallel with coding)
Eligibility per docs/02 (official page https://www.arabou.edu.kw/AI-summit-2026/hackathon.html): 3-5 members, at least 2 enrolled at the applying university, one PhD/TA mentor, dean-signed endorsement letter by 10 Dec. These are the true critical path; if unresolved by hour 12, escalate before building more.

### Hour-1 gates (30-45 min, tell the team the results)
1. AI Studio Limits screenshot.
2. OSM counts (roads, hospitals, pumping stations, drains) from a non-banned network or Geofabrik extract.
3. DEM sink run on the GLO-30 tile; check rank of the 4 hotspots. Do not claim before seeing.
4. Flood Hub Coverage Maps flash-flood layer over Cairo (manual). Default: drop Flood Hub from the pitch.
5. Open the Google Form while logged in and copy the proposal template.

### 10 Dec demo scope (only this)
Scenario hyetograph JSON; hotspot list (DEM sinks + 4 reported points); OSM routing + OR-Tools dispatch; verifier agent with recorded trace; corrupted-report test; Arabic RTL UI with trace panel.

| Hours | Work |
| --- | --- |
| 0-3 | Gates above, blockers (team, mentor, letter), proposal template. |
| 3-12 | A (Abdullah): tool schemas, loop, trace log, fixture recorder. B: DEM sinks + OSM graph + district config. C: OR-Tools + scorer + baselines. D: map shell, RTL, replay clock. |
| 12-22 | Integration; verifier logic; corrupted-report harness (20 seeds); deterministic fallback. |
| 22-30 | Run evaluation, record trace fixture, hosted URL, README that runs. Trace panel and Arabic text polish. |
| 30-36 | Video: record and edit (three beats). Proposal and letter. Feature freeze at hour 30. |
| 36-40 | Submit with buffer. |

Roles (with 3 people merge B+C, and D+E where E = proposal, video, letter, mentor).

### Post-qualification (18-28 Dec), not in the submitted demo
Photo-to-depth bonus plus a small test table; ablation; second district shown running from config (Maadi or Alexandria; check its GLO-30 tile by the same HEAD pattern; Alexandria OSM completeness UNVERIFIED); citizen intake channel; failure-injection demo beyond the report-corruption test; live judge-input; re-check quotas on 27 Dec.

---

## 6. We do NOT build (for 10 Dec)
- No vision tool in the submitted path, no depth test set.
- No ablation, no district swap, no live judge input, no citizen channel, no Flood Hub claim.
- No trained model, no hydraulic simulation, no X/Facebook/Waze scraping, no mobile app, no accounts, no real notifications.
- No claim of minutes saved versus reality, no forecast accuracy claim, no invented pump locations presented as real, no Groq dependency.
- Cut order if late: bonus polish, then the secondary hotspot-rank slide. The replay + routing + optimizer + corrupted-report test is never cut.

---

## 7. Video script (<= 5 min, three beats)

| Time | Beat |
| --- | --- |
| 0:00-0:30 | Hook on the fallback path (section 2): map, replay, conflicting report flagged, machines re-assigned, counter drops. |
| 0:30-1:30 | **Beat 1, problem:** 2 Dec title card with sourced numbers (15 vs 40+ machines, labelled; 2018 inspection findings from Telegraph Misr 302279; commute 20 to 100 minutes from Lbraly https://lbraly.com/archives/51008, re-check quote before use). The conflict between "no fault, 12 pumps running" (Youm7) and "fault, ~1 h down" (Masrawy). |
| 1:30-3:45 | **Beat 2, one live decision with trace:** a corrupted report set goes in; the trace panel shows the verifier checking DEM, OSM, other reports; the plan changes; Arabic explanation to the operator. |
| 3:45-4:45 | **Beat 3, one honest number:** flooded road-minutes for the three arms, mean and spread over 20 corruptions, plus the case where the agent does not help. Assumptions line (sites assumed, own exposure model, 4 journalistic hotspots, scenario rain is declared). |
| 4:45-5:00 | Close: user, adoption step, team. |

---

## 8. Mapping to official criteria and prizes
Weights: https://www.arabou.edu.kw/AI-summit-2026/hackathon.html (via docs/02).

| Criterion | Answer |
| --- | --- |
| Innovation (20%) | Evidence verification before dispatch, evaluated on a real-event replay with a measured delta; the photo is a bonus. No "first of its kind" claim. |
| Technical Excellence (20%) | Typed tools, deterministic backbone, trace panel, recorded-fixture fallback, runnable README, hosted URL. |
| AI Methodology (20%) | A defined case where the agent must beat the pure optimizer (corrupted/conflicting reports), seeded repeats, honest losses reported. |
| Real-world Impact (15%) | Target users: the New Cairo City Authority ops room and the Housing Ministry utilities side (named in the Youm7 articles above). Each number tied to one article. Adoption step: a **mock** letter from an ops-room engineer, labelled as a mock; no named contact claimed unless actually obtained. |
| Scalability (10%) | District config file (bbox, hyetograph, sites) plus open global data (GLO-30, OSM). Second district is a stated finals item, not a submitted claim. |
| User Experience (10%) | Arabic RTL, trace panel, hook that works with no vision. |
| Presentation (5%) | Three-beat video above. |

**Prizes (pursue one properly):** Best Arabic AI Solution, only if the Arabic UI and Arabic trace explanations are visibly finished by hour 30. Best Social Impact is mentioned as alignment only (AOU Egypt's earlier SDG-themed challenge: https://www.aou.edu.eg/media/Pages/announcement-item.aspx?iid=243). Correct docs/02: the hackathon theme on the official page is "AI for Sustainable Innovation".

---

## 9. Risks and mitigations

| Risk | Mitigation |
| --- | --- |
| Team, mentor, dean letter unresolved | First task, hour 0-3; treat as a blocker equal to code. |
| Scope vs 40 h | Cut list above, freeze at hour 30, replay + routing + optimizer + test is the core. |
| Agent shows no gain over the optimizer | Report it honestly; the case is built on report corruption; show where it loses. |
| Rain reanalysis contradicts the flood | Declared scenario input; reanalysis shown as an honest-limits point. |
| Evaluation is circular (assumed sites, own model, 4 hotspots) | Stated on one slide line; claim robustness, not accuracy. |
| DEM does not rank known hotspots | Manual hotspot list, labelled. |
| OSM incomplete / Overpass banned | Geofabrik extract or another network; label gaps. |
| LLM quotas | Recorded trace fixture, deterministic mode, re-check on 10 and 27 Dec. |
| Conflicting official numbers | Show both with sources; never mix; say "machines". |
| Flood Hub / vision / benchmark claims unverified | Deleted from the proposal (see list below). |

**Deleted or marked UNVERIFIED, remove from proposal unless confirmed:** Flood Hub Egypt coverage (20 km figure confirmed at https://support.google.com/flood-hub/answer/16811681?hl=en, Egypt only on the riverine list; irrelevant at street scale); Waze/Norfolk/FloodTags; ITIDA/EUI winners; DORA/GeoDisaster/TRACE; Arabic LLM benchmark claims; Groq 100 RPD; Gemini Flash free-tier numbers; "~10/~30/~12 in" vision figures; FloodLlama figures (garbled source); 350,000 m3; AOU judge list; proposal template contents; ministry spokesperson "capacity exceeded" quote (search summary only); Egyin 164385 (not opened).

---

## 10. Sources
- Hackathon page: https://www.arabou.edu.kw/AI-summit-2026/hackathon.html
- Youm7 15 machines + Air Force Hospital + 90th N/S: URL in section 2.
- Youm7 40+ machines, 25 suction trucks, 12 pumps, ~30 stations, partial blockage: URL in section 2.
- Masrawy fault/downtime: URL in section 3.
- Telegraph Misr 302279 (15 machines, 2018 findings): URL in section 2. Telegraph Misr 302190 (pooling on 90th and Gamal Abdel Nasser axes; no counts or depth): https://www.egypttelegraph.com/article/302190
- Lbraly commute (re-check): https://lbraly.com/archives/51008
- Open-Meteo historical docs: https://open-meteo.com/en/docs/historical-weather-api
- Egyptian Streets / Ahram weather: URLs in section 3.
- Copernicus GLO-30: https://registry.opendata.aws/copernicus-dem/ ; https://docs.digitalearthafrica.org/en/latest/data_specs/COP_DEM_specs.html ; https://sentinels.copernicus.eu/-/copernicus-dem-30-metre-dataset-now-freely-available
- WhiteboxTools: https://jblindsay.github.io/wbt_book/available_tools/hydrological_analysis.html ; pit-filling: https://www.irpi.cnr.it/conference-files/geomorphometry-2020/4.pdf
- OSMnx: https://osmnx.readthedocs.io/en/latest/internals-reference.html ; Overpass: https://wiki.openstreetmap.org/wiki/Overpass_API
- OR-Tools: https://developers.google.com/optimization/routing/cvrp
- No stormwater network (secondary): https://www.newsminimalist.com/articles/egypts-housing-ministry-new-cairo-lacks-separate-rain-drainage-network-after-fifth-settlement-flooding-cc75df6d
- PetaBencana: https://restofworld.org/2021/hi-im-disaster-bot/ ; https://info.petabencana.id/200228
- FloodVision: https://arxiv.org/pdf/2509.04772 ; STURM Flooded Cars: https://zenodo.org/records/14833532
- Gemini limits (no Flash numbers officially): https://aistudio.google.com/docs/rate-limits ; Groq docs: https://console.groq.com/docs/rate-limits ; third-party (UNVERIFIED): https://klymentiev.com/blog/groq-pricing , https://www.activepieces.com/blog/groq-free-tier-daily-request-limits-2026-guide
- AOU Egypt Solutions Challenge 2023: https://www.aou.edu.eg/media/Pages/announcement-item.aspx?iid=243
- Multi-agent failure modes (MAST): https://arxiv.org/abs/2503.13657

Not checked in this revision: docs/01-04 were not re-read here (the revision relies on the supplied judge feedback and gap research); Shorouk page (snippet only: https://www.shorouknews.com/news/view.aspx?cdate=02122026&id=6f65e777-83bf-4925-8f66-317d2e3b8362); WeatherFall comparison relies on prior reading. Main risk: the agent-beats-optimizer result is unmeasured; if the delta is zero, the pitch becomes "verification matters under bad input" with the number reported as measured.
