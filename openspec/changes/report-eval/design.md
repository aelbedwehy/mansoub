# Design: report-eval

## Context

- **Triage functions:** these come from `incident-diagnosis`: `triage_rules(text)` and `triage(text)`, which return `method: llm|rules`.
- **No ML dependencies:** no scikit-learn (dropped in `clean-base`). The metrics are small enough to write by hand.
- **Data:** people collect it. The harness must give useful output on 0, a few, or 80 rows.

## Decisions

### 1. Metrics, written by hand in `eval.py`
- **Accuracy:** correct predictions divided by scored rows.
- **Macro-F1:** computed over the 5 severity classes, with the following rules:
  - per-class F1 is 0 when the class has neither true nor predicted members;
  - such a class is excluded from the mean.
- **Cohen's κ:** `(p_o - p_e) / (1 - p_e)`, with `p_e` taken from the marginal label frequencies. When `p_e == 1`, κ = 1.
- **"Same catchment":** map both the predicted landmark and the gold landmark through `catchment_of`. A prediction of `none` is correct only if the gold label is also `none`.

### 2. The LLM path in the evaluation
- The harness calls `triage(text)`. It counts the result as LLM **only** when `method == "llm"`.
- When the LLM falls back to rules on a row, that row counts as an LLM error under the `fallback` reason. This keeps the comparison honest.
- **Run order:** the rules first, then the LLM, with `LLM_CACHE_MODE=record`, so a re-run is free and repeatable.

### 3. Personal data guard
Before scoring, reject any row whose text matches either pattern:
- `@[A-Za-z0-9_]{3,}`
- `\d{10,}`, after converting Arabic-Indic digits to ASCII.

### 4. The card
- It is a small section in the plan panel of `ops.html`, built with `textContent`.
- Percentages use `toLocaleString('ar-EG', {style: 'percent'})`.
- It links to `docs/13-eval-method.md`, which this change writes as one page: data, labelling, metrics and limitations.

## Risks

- **[Too few posts are collected]:** the card shows «بيانات غير كافية». The video then describes the method honestly instead of showing numbers.
- **[The LLM overfits the gazetteer aliases]:** the aliases come from the landmark names, not from the evaluation posts. A task makes sure no alias is added *from* `posts.csv`.
