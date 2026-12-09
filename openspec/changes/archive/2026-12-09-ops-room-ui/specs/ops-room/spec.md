# Spec Delta: ops-room

## Purpose
Defines what an operator (and a judge) sees and can do on the Arabic operations-room screen.

## ADDED Requirements

### Requirement: Arabic RTL operations room at the root URL
`GET /` SHALL serve an Arabic page with `lang="ar"` and `dir="rtl"`. It SHALL show:
- a map of New Cairo with catchments, stations and landmarks from `GET /api/v1/network`;
- a reports panel;
- a trace panel;
- a plan panel.

The previous command center SHALL remain reachable at `/cascade`.

#### Scenario: First load
- **WHEN** a browser opens `/`
- **THEN** the map is centred on New Cairo, catchments and stations are drawn, and all visible UI text is Arabic. Proper nouns and units are the only exception.
- **AND** the browser console shows no errors

#### Scenario: Old page kept
- **WHEN** a browser opens `/cascade`
- **THEN** the previous command center loads as before

### Requirement: Replay the 2 Dec incident
A «تشغيل إعادة ٢ ديسمبر» control SHALL call `POST /api/v1/incidents/replay` and animate the result in this order:
1. Each report appears in the feed and as a map pin, at `t_offset_min` scaled to 1 simulated minute = 0.5 s.
2. Then the affected catchments highlight.
3. Then the diagnosed station is marked as faulty, with its confidence.
4. Then the plan panel lists the truck allocation, and the map shows truck counts at the locations.

The whole replay SHALL finish in under 20 seconds and SHALL be restartable.

#### Scenario: Replay with no LLM
- **WHEN** the API runs without an LLM key and the operator clicks the replay control
- **THEN** within 20 seconds the City Center station is shown as faulty, the trace panel lists the tool steps, and the mode badge reads «قواعد» (rules)

#### Scenario: Unlocated report
- **WHEN** a replayed report has no location
- **THEN** it appears in the feed with a «بدون موقع» tag and no map pin

### Requirement: Live report entry
The operator SHALL be able to type a report (1–1000 characters) and submit it. The page SHALL:
- show its triage result;
- pin it if it was located;
- re-run diagnosis over all reports currently on screen through `POST /api/v1/incidents/diagnose`.

#### Scenario: Typing a report
- **WHEN** the operator submits `المية لحد الكاوتش قدام الأمريكية`
- **THEN** a pin appears at the AUC landmark with severity «لحد الكاوتش», and the diagnosis panel updates

#### Scenario: API error
- **WHEN** the triage request fails or returns 429
- **THEN** the page shows an Arabic error message in the panel, and keeps the existing state

### Requirement: Provenance is visible
Every station, catchment and landmark popup, and every number in the plan panel, SHALL show a provenance chip: `مصدر` (with a link to the source), `مشتق`, `افتراض`, or `معاد بناؤه`.

A legend SHALL explain the four chips. Reconstructed reports SHALL be labelled «بلاغ مُعاد بناؤه من الأخبار».

#### Scenario: Inspect the faulty station
- **WHEN** the operator clicks the City Center station after a replay
- **THEN** the popup shows its name, its pump count (12) with a `مصدر` chip linking to the source, and its location with an `افتراض` or `مشتق` chip

### Requirement: Accessible and readable
- Text SHALL meet WCAG AA contrast.
- All controls SHALL be keyboard-reachable, with visible focus.
- Animations SHALL respect `prefers-reduced-motion`: instead of animating, the replay shows the final state step by step.

#### Scenario: Reduced motion
- **WHEN** the OS requests reduced motion and the operator clicks replay
- **THEN** each step appears without movement transitions, and the final state is identical
