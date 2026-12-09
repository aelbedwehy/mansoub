# Evaluation method: LLM triage vs the rules baseline

The ops-room card shows «دقة تحديد المكان: الوكيل X٪ مقابل القواعد Y٪ — على N بلاغ حقيقي».
This page explains where those numbers come from. It is the link target of that card.

## Data

- `data/eval/posts.csv` holds 40–80 real resident posts about the 2 Dec 2026 flood,
  collected and labelled by people (see `data/eval/README.md`). The code never
  generates or scrapes posts. The file may start with a UTF-8 BOM; the required
  headers are `id,text,label_place_a,label_severity_a,label_place_b,label_severity_b`.
  Ids must be non-blank and unique, otherwise the run fails naming the problem.
- Privacy is enforced twice: collectors replace names and phone numbers with
  `[اسم]`/`[رقم]`, and the harness refuses to score any row whose text still
  contains an `@handle` or a run of 10+ digits (Arabic-Indic digits included).
  It fails naming the row id, before scoring.
- `data/eval/results/latest.json` is committed so the demo shows real numbers.
  It contains only post ids, never post text.

## Labelling

- Two people label every post independently: a place (a `landmarks.json` id, or
  `none` for "no place"; a blank cell means "not labelled") and a severity
  (`ankle` / `tire` / `knee` / `car_seat` / `unknown`).
- A row is scored on the `gold_*` columns when either is filled: a blank gold
  field falls back to the agreed A/B value for that field. Without gold, the
  row needs all four A/B labels present and agreeing; an id outside the
  gazetteer excludes the row as `unknown_place`.
- Rows that stay unresolvable are listed under `excluded` with their reason
  (`missing_labels`, `labellers_disagree`, `unknown_place`), not silently dropped.
- We report Cohen's κ between labellers A and B, per field, over only the rows
  where both labellers gave a value for that field.

## Metrics (computed by hand in `backend/mansoub/eval.py`, no sklearn)

- **Location exact accuracy:** predicted landmark id equals the gold id.
  `none` is correct only when gold is also `none`.
- **Same-catchment accuracy:** the predicted catchment is non-None and equals
  the gold landmark's catchment (an exact hit counts too). A near miss in the
  same drainage area still counts here.
- **Severity accuracy** and **macro-F1** over the 5 severity classes. A class
  with neither true nor predicted members drops out of the mean instead of
  scoring a vacuous 1.0.
- **Coverage:** the share of scored posts where the method returns a location.
  LLM fallback rows contribute nothing here.
- **LLM honesty rule:** the harness counts an LLM answer only when
  `triage()` returns `method == "llm"`. A fallback to rules on a row counts as
  an LLM error under the `fallback` reason and is left out of macro-F1,
  coverage and the predicted per-class counts. Runs use `LLM_CACHE_MODE=record`,
  rules first, so a re-run is free and repeatable.
- With no LLM configured the run still completes; the `llm` section is
  `{"status": "not_configured"}` and the rules baseline is reported.

## Reading the card

- `n_scored < 20` shows «بيانات غير كافية»: the percentages would mislead, so
  the card says so and links here.
- No `latest.json` shows «لم يتم التقييم بعد».

## Limitations

- One incident (2 Dec), dozens of posts: the numbers compare two methods on
  the same small set, they do not certify production accuracy.
- The gazetteer aliases come from landmark names, never from the eval posts.
  A test fails on any alias that appears (normalised) in `posts.csv` without
  being derivable from its own landmark's names (leading قدام/عند/جنب/ورا/في
  stripped before comparing).
- Severity labels compress vague Arabic depth descriptions; κ shows where the
  labellers themselves disagreed.
