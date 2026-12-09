# Spec Delta: report-triage

## Purpose
Turns one free-text citizen report (Egyptian Arabic, Arabizi or English) into a structured observation that later steps can place on the drainage network.

## ADDED Requirements

### Requirement: Structured triage output
`POST /api/v1/triage` with `{"text": "<report>"}` SHALL return:
- `landmark_id` (string or null)
- `lat` and `lon` (numbers or null)
- `catchment_id` (string or null)
- `severity`: one of `ankle`, `tire`, `knee`, `car_seat`, `unknown`
- `confidence`: between 0 and 1
- `method`: `llm` or `rules`
- `evidence`: the matched words or the LLM rationale, at most 200 characters

The response SHALL never include an API key or the raw LLM request.

#### Scenario: Known landmark with depth wording
- **WHEN** the text is `المية لحد الكاوتش قدام الأمريكية`
- **THEN** `landmark_id` is the AUC landmark, `severity` is `tire`, and `catchment_id` is the catchment that contains the AUC landmark

#### Scenario: No recognisable place
- **WHEN** the text is `الدنيا بتمطر جامد`
- **THEN** `landmark_id`, `lat`, `lon` and `catchment_id` are null, and `confidence` is at most 0.3

#### Scenario: Input validation
- **WHEN** `text` is empty or longer than 1000 characters
- **THEN** the endpoint returns 422 and makes no LLM call

### Requirement: Deterministic path always available
The system SHALL triage with gazetteer aliases and keyword rules when the LLM is not configured, times out, errors, or returns output that fails validation. In that case it SHALL report `method: rules`.

#### Scenario: No LLM key
- **WHEN** `LLM_API_KEY` is unset and a report is triaged
- **THEN** the response has `method: rules` and the request succeeds within 1 second

#### Scenario: LLM names a place that is not in the gazetteer
- **WHEN** the LLM returns a `landmark_id` that does not exist
- **THEN** the system discards the LLM output and uses the rules result

### Requirement: Arabic text normalisation
Rule matching SHALL normalise Arabic before comparing:
- alef forms (أ إ آ → ا)
- taa marbuta (ة → ه)
- alef maqsura (ى → ي)
- tatweel and diacritics are removed

#### Scenario: Spelling variants
- **WHEN** the text contains `الجامعه الامريكيه`
- **THEN** it matches the same landmark as `الجامعة الأمريكية`
