# Spec Delta: triage-evaluation

## Purpose
Measures how well report triage works on real, human-labelled posts. The LLM path is compared against the rules baseline.

## ADDED Requirements

### Requirement: Reproducible evaluation run
Running `python -m mansoub.eval` (or the module path the repo uses) SHALL do the following:
- Read `data/eval/posts.csv`.
- Use `gold_*` labels when present. Otherwise use the A labels, but only on rows where A and B agree.
- Report:
  - each method's location accuracy (exact landmark, and same catchment);
  - each method's severity accuracy and macro-F1;
  - each method's coverage;
  - Cohen's κ between labellers A and B, for place and for severity;
  - `n_rows`, `n_scored` and the list of excluded rows.
- Write `latest.json` atomically.

The output SHALL contain no post text, only post ids.

#### Scenario: Rules-only run
- **WHEN** no LLM is configured
- **THEN** the run completes, the `llm` section is `{"status": "not_configured"}`, and the rules metrics are present

#### Scenario: Known small set
- **WHEN** the input is a 4-row fixture with known labels and predictions
- **THEN** the accuracies and κ equal hand-computed values to 3 decimal places

#### Scenario: Personal data guard
- **WHEN** a row's text contains an `@handle` or a run of 10 or more digits
- **THEN** the run fails before scoring and names the row id, so the data can be cleaned

### Requirement: Latest result endpoint and card
`GET /api/v1/eval/latest` SHALL return `latest.json`, or 404 when there is none.

The ops-room page SHALL show a card with the location accuracy of each method, N, and a link to the method note. When `n_scored < 20` it SHALL show «بيانات غير كافية» instead of percentages.

#### Scenario: No evaluation yet
- **WHEN** `data/eval/results/latest.json` does not exist
- **THEN** the endpoint returns 404 and the card shows «لم يتم التقييم بعد»
