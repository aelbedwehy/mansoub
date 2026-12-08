# Strategy rubric (100 points)

This rubric scores the **project strategy** in `05-strategy.md`, not the code. The loop stops once the strategy scores **≥ 90**. The first five criteria mirror the official judging weights, scaled to 70 points. The last four cover what the official sheet ignores but what decides whether we actually win: whether we can build it in time, whether the evidence holds up, whether it is original, and whether it is sharply focused.

| # | Criterion | Points | 100% means |
| --- | --- | --- | --- |
| 1 | Innovation | 14 | No judge has seen this combination before. There is a clear "wow" moment that is not just another chatbot or dashboard. |
| 2 | Technical excellence and AI methodology | 24 | Agents are *really* agentic: they plan, call real tools and data, and act. They are not a scripted LLM debate. There is a non-LLM backbone (simulation or optimization), and the design includes an evaluation method and failure handling. |
| 3 | Real-world impact | 12 | The user is named, the pain is quantified with sourced numbers, and a path to adoption is credible. |
| 4 | Scalability | 7 | The system clearly generalizes to other districts, cities and hazards without a rewrite. |
| 5 | UX and presentation | 13 | The 5-minute demo story is scripted, the visual payoff comes inside the first 30 seconds, and the experience is Arabic-first. |
| 6 | Feasibility | 12 | A working demo is realistic for 3–5 students by **10 Dec** (≈40 h), and a polished version by 28 Dec. Every data source is confirmed accessible and free. A cut list exists. |
| 7 | Evidence quality | 8 | Every factual claim and number has a source, and every data and API assumption has been checked. |
| 8 | Originality vs. WeatherFall | 5 | The differences are clear and defensible, and nothing reads as a copy. |
| 9 | Focus | 5 | There is one sharp thesis and one hero feature, plus an explicit "we do NOT build" list. |

## Scoring rules

- The judge is a separate agent. It is told to be harsh and to deduct points for any claim it cannot verify.
- For every criterion, the judge gives a score, a one-line reason, and the single change that would add the most points.
- The loop stops at **≥ 90**, or after the maximum number of rounds. In the second case, the best version and its score are reported honestly.
