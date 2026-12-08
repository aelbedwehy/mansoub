# Strategy: what we focus on

Written 2026-12-08 after the agent research loop. The full agent strategy is in [05b-agent-strategy-full.md](05b-agent-strategy-full.md), and the round scores are in [06-research-loop-log.md](06-research-loop-log.md).

## The finding that changes everything

**New Cairo did not flood because of a lot of rain. It flooded because one pump station failed.**

- **The station.** According to the Deputy Housing Minister, debris carried by the rain partially blocked the **City Center lift station (محطة رفع مركز المدينة)**, one of about **30** stations serving the city. Clearing it took **about 1 hour**. Water then spilled onto the streets in **4 areas**: south of the Academy, around the Air Force Hospital, the Public Prosecutor area, and in front of the AUC. The response used **40+ machines, including 25 suction trucks**, and the station has 12 pumps. Source: [Youm7](https://www.youm7.com/story/2026/12/2/%D9%86%D8%A7%D8%A6%D8%A8-%D9%88%D8%B2%D9%8A%D8%B1-%D8%A7%D9%84%D8%A5%D8%B3%D9%83%D8%A7%D9%86-%D8%AA%D8%AC%D9%85%D8%B9%D8%A7%D8%AA-%D8%A7%D9%84%D8%A3%D9%85%D8%B7%D8%A7%D8%B1-%D8%A8%D8%A7%D9%84%D9%82%D8%A7%D9%87%D8%B1%D8%A9-%D8%A7%D9%84%D8%AC%D8%AF%D9%8A%D8%AF%D8%A9-%D8%A3%D8%B2%D9%85%D8%A9-%D8%B9%D8%A7%D8%B1%D8%B6%D8%A9-%D9%84%D9%86/7641201) (checked by Claude on 2026-12-08). Masrawy also says 1 of 30 stations failed (29 worked), **but lists a different set of 4 areas**: south of the Academy, El-Mostathmerin (المستثمرين), in front of AUC, and the Public Prosecutor intersection. It does **not** mention the Air Force Hospital. **Areas confirmed by both outlets:** south of the Academy, AUC, and the Public Prosecutor area. The hospital comes from Youm7 alone.
- **The rain was light.** Open-Meteo reanalysis for New Cairo on 2 Dec peaks at only **0.4–0.6 mm/h** (the agents queried the API). The press described "light to moderate showers".
- **No separate storm drains.** New Cairo has no separate stormwater network, so rainwater goes into the sewer network (secondary source).

**What this means for us:**
- Flooding in the Tagamoa is an **infrastructure dependency cascade**: station → its catchment area → roads → hospital access. That is exactly what WeatherFall models, but here it **really happened**, with real numbers.
- Predicting rain from weather data is **useless** for this event: the data says it barely rained.

## Thesis

**Mansoub (منسوب)** is an Arabic-first agentic operations room. It reads scattered citizen reports and works out that **"4 places flooding at the same time are not 4 problems, they are 1: a specific station"**. It then dispatches the limited crews and trucks to the root cause and to the critical roads first.

## Hero moment (first 30 seconds of the video)

1. **Reports come in.** On the Tagamoa map, Arabic reports appear one after another from the 3 areas both outlets confirm (AUC, south of the Academy, Public Prosecutor). A fourth area is shown and labelled as reported differently by Youm7 and Masrawy.
2. **The agent diagnoses.** It calls its tools (`get_reports`, `catchment_of`, `station_status`) and writes in the trace panel: "The 4 areas share the City Center station catchment, so this is most likely a station fault, not 4 separate problems."
3. **The plan changes.** The station lights up red. A maintenance crew goes to the station, and the suction trucks go to the highest-priority roads using OSM routing. Priorities are an explicit, labelled assumption, not a sourced fact.
4. **The comparison.** A counter shows "time to diagnosis" and "flooded road-minutes" against the obvious baseline of sending a truck to every report.

Why this works:
- **AI methodology:** this is real diagnosis using tools. It is not a scripted debate between agents.
- **Real-world impact:** it matches what actually happened on 2 Dec, in the same 4 areas.
- **Arabic AI prize:** the reports are in Egyptian Arabic.

## Architecture (minimum)

- **Data (non-LLM, deterministic):**
  - Tagamoa map from OSM.
  - Dependency graph from catchment area to lift station. This is **hand-built and labelled as assumed**, because the real drainage network is not public. Only the City Center station and its 4 areas are sourced; the rest are illustrative.
  - Report timeline for 2 Dec in JSON, labelled as a reconstruction.
- **Agents:**
  - **Triage:** Egyptian Arabic text (and photo as a bonus) → location + severity.
  - **Diagnosis:** clusters reports onto the dependency graph → root-cause hypothesis + confidence.
  - **Dispatch:** a simple deterministic optimizer (trucks × locations, priority for the hospital). The LLM explains the plan but does not invent numbers.
- **Fallback:** if the LLM is down, a recorded trace plays and the rule-based diagnosis runs instead.
- **Stack:** Python, a plain function-calling loop (no heavy framework), Leaflet in RTL, and one Gemini Flash model. Responses are recorded so the demo cannot die because of a rate limit.

## Evaluation shown to the judges

1. **Main test, not circular: real Egyptian Arabic reports.**
   - **The data:** we collect 40–80 *real* resident posts and comments about 2 Dec from public Facebook/X posts and news quotes (anonymized). They describe places with local landmarks and dialect, such as "قدام الأمريكية", "عند النائب العام", or "المية لحد الكاوتش".
   - **The task:** turn each report into a location and a severity.
   - **The comparison:** the LLM triage agent versus a keyword/regex baseline. Labels are done by two team members, and we report agreement.
   - **Why it matters:** this is where the LLM measurably beats rules, and none of the data is ours.
2. **Replay of 2 Dec:** time until the right station is identified, compared with a *reasonable* baseline: rules-based clustering by nearest station, not one truck per report.
3. **Second incident (scalability):** a text-only replay of another New Cairo flood (2018 or 2020) from its news reports, to show the pipeline is not tuned to a single day.
4. **Honesty slide:** what is real (the station, the areas confirmed by both outlets, the machine counts, the resident reports) and what is assumed (the network map, the priorities, the report timings).

## Scope for 10 Dec (≈40 hours)

**We build:** the map + 4 areas + station graph + Arabic text report input + the diagnosis agent with tools + a simple optimizer + the trace panel + a 5-minute video.

**We do NOT build:**
- Rain forecasting
- A hydraulic model or DEM analysis
- A WhatsApp bot
- Training a vision model
- A second city
- User accounts

**For the final (28 Dec):** photo input with a depth estimate, a second station failure live in front of the judges, and real feedback from one actual resident or compound manager.

## Score status

The research loop scored 68, 68 and 61. The new direction was then scored by an independent judge: **68/100**. That judge said it fixes the earlier problems with agentic value, focus and the hook. It then added three fixes to this file: real Arabic reports as a non-circular test, a reasonable baseline, a second incident, and using only the areas both outlets agree on.

**What blocks 90 cannot be solved with research:**
- The team, mentor and dean's letter.
- One real quote from a resident or an operations manager.
- Working code.

Details are in `06-research-loop-log.md`.

**Hour 1 of the build:** test the Gemini free-tier limits and check whether OSM has the Fifth Settlement's streets.
