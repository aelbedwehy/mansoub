# Data contract: New Cairo network and incident data

Shared by two OpenSpec changes:
- `new-cairo-network` **produces** these files. It is the offline generator plus the app seed.
- `incident-diagnosis` **consumes** them, as triage, diagnosis and dispatch.

Either change can be built first. Until the generator has run, the consumer uses the small fixture in `backend/tests/fixtures/new_cairo/`, which has the same shape.

All files live in `data/new_cairo/` and are committed. They are small, so we don't need the internet at demo time.

## Provenance (every record)

Every feature or record carries `provenance`:
- **`sourced`:** taken from a published source. `source` must be a URL.
- **`derived`:** computed by our generator from open data. `source` names the method and its inputs.
- **`assumed`:** our own choice, which the UI must label as an assumption.
- **`calibrated`:** geometry from the generator, but routing set by data assimilation
  of the official 2 Dec 2026 account (the City Center blockage). The UI labels this
  «معاير على الرواية الرسمية».

## Files

### `stations.geojson`
A FeatureCollection of Point features. Properties:

| Field | Type | Notes |
| --- | --- | --- |
| `id` | string | Stable id, e.g. `LS-CITY-CENTER` |
| `name_ar`, `name_en` | string | |
| `kind` | `lift_station` \| `treatment_plant` | |
| `pumps` | int \| null | `12` for City Center (sourced) |
| `downstream_id` | string \| null | The station or plant this one pumps to |
| `provenance`, `source` | | Location is usually `derived` or `assumed`; the City Center name and pump count are `sourced` |

### `catchments.geojson`
A FeatureCollection of Polygon features. Each catchment drains to exactly one station. Properties:

| Field | Type | Notes |
| --- | --- | --- |
| `id` | string | e.g. `C-CITY-CENTER` |
| `station_id` | string | Must exist in `stations.geojson` |
| `name_ar` | string | |
| `provenance`, `source` | | |

### `pipes.geojson`
A FeatureCollection of LineString features. It is only used for display and for computing the catchments. Properties: `id`, `from_node`, `to_node`, `kind` (`gravity` \| `force_main`), `diameter_mm`, `slope`, `provenance` (`derived`), `source`.

### `landmarks.json`
The gazetteer used by triage. It is an array of:

```json
{
  "id": "LM-AUC",
  "name_ar": "الجامعة الأمريكية",
  "aliases": ["الامريكية", "قدام الأمريكية", "AUC", "الجامعه الامريكيه"],
  "lat": 30.0,
  "lon": 31.0,
  "critical": false,
  "provenance": "sourced",
  "source": "https://www.openstreetmap.org/..."
}
```

`critical: true` marks hospitals and similar sites that get priority in dispatch.

### `manifest.json`
Generator name and version, input URLs with their download dates, the parameter values used, and counts of each file. It is written by the generator; the app ignores it.

## Incident files

### `data/incidents/2026-12-02.json`
A replay of the 2 Dec event. It holds an array of reports:

```json
{
  "id": "R-001",
  "t_offset_min": 0,
  "text": "المية لحد الكاوتش قدام الأمريكية",
  "provenance": "reconstructed",
  "source": "https://... (news article the wording is based on)"
}
```

`provenance` is one of:
- **`real`:** a public post. Anonymized, with no names or handles.
- **`reconstructed`:** written by us from a news account.

The file never contains personal data.

## Invariants (checked by the validator)

1. Every catchment's `station_id` exists.
2. Every lift station has a downstream path to a treatment plant, with no cycles.
3. Every landmark lies inside exactly one catchment, or is flagged `outside_network: true`.
4. The confirmed flooded areas (AUC, south of the Police Academy, Public Prosecutor area) all fall in the City Center station's catchment.
   - **Why this is allowed:** the official account says these areas flooded *because* that station was blocked. The generator may therefore use this observation as a **calibration constraint**, for example when placing that station or setting its service boundary.
   - **How it is recorded:** `manifest.json` records the constraint as `calibrated_to: "Youm7 + Masrawy 2026-12-02"`, and the UI labels it as such.
   - **What is never allowed:** moving the areas themselves, or hand-drawing a polygon around them.

## Detailed engineering files (new-cairo-network revision)

In addition to the files above, the generator also writes two detailed files.
They are synthetic like everything else, and documented here only (no consumer
reads them yet).

### `pipes_detail.geojson`
A FeatureCollection of LineString features of gravity sewer **runs**: maximal
collinear consecutive segments sharing diameter, station and kind (manhole
spacing cap 120 m for ≤ 375 mm, 150 m above). Each run keeps its intermediate
shape points and reports the downstream-most segment's slope, inverts and flow.
Properties: `id`, `from_node`, `to_node`, `kind` (`gravity`), `diameter_mm`,
`slope` (always ≥ the code minimum for the diameter), `invert_up_m`,
`invert_down_m`, `depth_m` (max cover along the run), `flow_lps` (sanitary peak
Q: `PF * area-shared average + infiltration`), `station_id` (where it drains),
`provenance` (`derived`, or `calibrated` for re-routed force mains in
`pipes.geojson`), `source`. Pumped inter-catchment spills additionally carry
`pumped_spill: true`. Compaction (runs instead of raw ≤ 60 m segments) is
deliberate: it keeps display files small while every model check still passes.

### `manholes.geojson`
A FeatureCollection of Point features: every street-graph junction plus every
`pipes_detail` run endpoint, so each pipe's `from_node`/`to_node` has a manhole.
Properties: `id` (`M-<node>`), `ground_m`, `invert_m`, `depth_m`, `station_id`,
`provenance` (`derived`), `source`. Covered manholes sit at the minimum bury
(`MIN_COVER_M` + local diameter for crown cover ≥ 1.0 m); deeper arrivals are
lift-station wet wells.
