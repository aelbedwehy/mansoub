#!/usr/bin/env bash
# Run one simulation through the public API and save request+result as evidence.
set -euo pipefail
RUN_DIR="${1:?usage: simulate.sh RUN_DIR EVIDENCE_DIR [payload-json]}"; EVID="${2:?evidence dir}"; source "$RUN_DIR/env"
DEFAULT='{"disaster_type":"Hurricane","magnitude":"L4","disaster_direction":"Coastal","emergency_budget":2000000,"active_repair_crews":4}'
PAYLOAD="${3:-$DEFAULT}"
mkdir -p "$EVID"; echo "$PAYLOAD" >"$EVID/simulate-request.json"
TID=$(curl -sf -X POST "$API/api/v1/simulate" -H 'content-type: application/json' -d "$PAYLOAD" | python3 -c 'import sys,json;print(json.load(sys.stdin)["task_id"])')
for _ in $(seq 1 60); do
  curl -sf "$API/api/v1/simulate/$TID" >"$EVID/simulate-result.json"
  S=$(python3 -c 'import sys,json;print(json.load(open(sys.argv[1])).get("status"))' "$EVID/simulate-result.json")
  [ "$S" != "processing" ] && break; sleep 2
done
python3 - "$EVID/simulate-result.json" <<'PY'
import json,sys,collections
d=json.load(open(sys.argv[1])); ev=d.get("result") or []
print("status", d.get("status"), "events", len(ev), dict(collections.Counter(e["event_type"] for e in ev)))
print("events with agent debate:", sum(1 for e in ev if e.get("agent_debate_log")))
sys.exit(0 if d.get("status")=="completed" and ev else 1)
PY
