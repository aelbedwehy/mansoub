#!/usr/bin/env bash
# Read-only: is the instance in RUN_DIR worth driving?
set -euo pipefail
RUN_DIR="${1:?usage: doctor.sh RUN_DIR}"; source "$RUN_DIR/env"
PID=$(cat "$RUN_DIR/api.pid")
kill -0 "$PID" 2>/dev/null || { echo "FAIL api process $PID not running"; exit 1; }
PORT="${API##*:}"
lsof -nP -a -p "$PID" -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1 || { echo "FAIL port $PORT not owned by pid $PID"; exit 1; }
curl -sf "$API/api/v1/topology" | python3 -c 'import sys,json;d=json.load(sys.stdin);print("OK topology", len(d["nodes"]), "nodes", len(d.get("edges",[])), "edges")'
curl -sf "$API/api/v1/topology/validate" | python3 -c 'import sys,json;d=json.load(sys.stdin);c=[i for i in d if i["level"]=="critical"];print("OK validate", len(d), "issues,", len(c), "critical"); sys.exit(1 if c else 0)'
grep -q "rejected SSL upgrade" "$RUN_DIR/api.log" && echo "WARN DB SSL errors in api.log" || true
