# Topology API and integrity validator

## Sub-features
- `GET /api/v1/topology` returns nodes and edges for the map
- `GET /api/v1/topology/validate` reports cycles, orphaned lifelines and capacity bottlenecks
- Critical issues lock Start Simulation (`POST /api/v1/simulate` returns 400)

## How to get to it (user POV)
The map loads it automatically. The "Run Network Diagnostics" button calls validate.

## Driving it with curl
`scripts/doctor.sh "$RUN_DIR"`. Save the responses with `curl -s "$API/api/v1/topology/validate" > "$EVID/validate.json"`.
Proof: the node count is > 0, and validate returns 0 `critical` entries. The Miami seed currently gives 1 bottleneck warning.

## Gotchas
- The validator rules are Miami-specific (health needs energy + water + comms). They change with the drainage graph.
