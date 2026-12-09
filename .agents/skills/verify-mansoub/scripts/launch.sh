#!/usr/bin/env bash
# Start an isolated instance (per-run SQLite file + API port). Prints RUN_DIR on the last line.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../../../.." && pwd -P)"
API_PORT="${API_PORT:-8020}"
RUN_DIR="$(mktemp -d /tmp/verify-mansoub.XXXX)"

if lsof -nP -iTCP:"$API_PORT" -sTCP:LISTEN >/dev/null 2>&1; then
  echo "port $API_PORT already in use; set API_PORT to a free port" >&2; exit 1
fi

if [ ! -x "$ROOT/.venv/bin/uvicorn" ]; then
  uv venv --python 3.12 "$ROOT/.venv"
  uv pip install --python "$ROOT/.venv/bin/python" -r "$ROOT/backend/requirements.txt"
fi

# No GROQ_API_KEY on purpose: a missing key takes the deterministic fallback,
# so runs are reproducible. An unreachable Redis makes the API run simulations in-process.
# Set LIVE_LLM=1 (with GROQ_API_KEY exported) to exercise the live LLM path.
# NOTE: four slashes after the scheme — sqlite:///<relative> vs sqlite:////<absolute>.
cd "$ROOT/backend"
if [ "${LIVE_LLM:-0}" != "1" ]; then
  unset GROQ_API_KEY
fi
DATABASE_URL="${DATABASE_URL:-sqlite+aiosqlite:///$RUN_DIR/mansoub.db}" \
REDIS_URL="redis://127.0.0.1:1/0" \
  nohup "$ROOT/.venv/bin/uvicorn" main:app --host 127.0.0.1 --port "$API_PORT" >"$RUN_DIR/api.log" 2>&1 &
echo $! >"$RUN_DIR/api.pid"
printf 'API=http://127.0.0.1:%s\n' "$API_PORT" >"$RUN_DIR/env"

for _ in $(seq 1 60); do
  n=$(curl -s "http://127.0.0.1:$API_PORT/api/v1/topology" | python3 -c 'import sys,json;print(len(json.load(sys.stdin)["nodes"]))' 2>/dev/null || echo 0)
  [ "$n" -gt 0 ] && { echo "ready: $n nodes"; echo "$RUN_DIR"; exit 0; }
  sleep 1
done
echo "not ready after 60s; see $RUN_DIR/api.log" >&2; tail -20 "$RUN_DIR/api.log" >&2; exit 1
