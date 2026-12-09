# Proposal: report-eval

## Why

Judges will ask whether the AI is better than a few `if` statements. The honest answer needs a number measured on data we did not write: real resident posts about 2 Dec. We compare the LLM triage path with the deterministic rules path, which is the baseline, on the same posts. Two people label each post, and we report how much they agree.

## What Changes

- **Evaluation harness `backend/mansoub/eval.py`, run with `python -m`.**
  - It reads `data/eval/posts.csv`.
  - It runs `triage_rules` and the LLM `triage` on every post.
  - It writes `data/eval/results/<timestamp>.json` and `data/eval/results/latest.json`, containing:
    - **location accuracy:** the exact landmark, and the same catchment;
    - **severity accuracy** and **macro-F1**;
    - **per-class counts;**
    - **inter-annotator agreement:** Cohen's κ for place and for severity;
    - **coverage:** the share of posts where each method returns a location;
    - the list of disagreements.
- **`GET /api/v1/eval/latest`** returns `latest.json`, or 404 when there is none.
- **A results card on the ops-room page:** «دقة تحديد المكان: الوكيل X٪ مقابل القواعد Y٪ — على N بلاغ حقيقي». It shows a «بيانات غير كافية» state when N < 20.
- **`data/eval/README.md` and `posts.template.csv`** already exist. They tell the people collecting the posts what to collect and how to label it.

**Out of scope:**
- Collecting or labelling the posts. People do that.
- Diagnosis-level evaluation on a second incident. That comes later.
- Model fine-tuning.
- Any automated scraping of social media.

**Hackathon criteria served:**
- AI Methodology, through a non-circular measured comparison.
- Technical Excellence, through reproducible numbers.

## Capabilities

### New Capabilities
- `triage-evaluation`: measuring triage quality on human-labelled real reports, comparing the LLM path with the rules baseline, and exposing the latest result.

### Modified Capabilities
None.

## Impact

- **New:** `backend/mansoub/eval.py` and `backend/tests/test_eval.py`.
- **Changed:** `backend/mansoub/api.py`, one route; `frontend/ops.js` and `ops.css`, the results card.
- **Git:** `data/eval/posts.csv` is committed only after the anonymisation check. `data/eval/results/` is committed so the demo shows real numbers.
- **Depends on:** `incident-diagnosis` (triage functions) and `ops-room-ui` (the card).
