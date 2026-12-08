#!/usr/bin/env bash
# Start an isolated instance (own Postgres + API port). Prints RUN_DIR on the last line.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../../../.." && pwd -P)"
API_PORT="${API_PORT:-8020}"
PG_PORT="${PG_PORT:-5434}"
RUN_DIR="$(mktemp -d /tmp/verify-mansoub.XXXX)"

if lsof -nP -iTCP:"$API_PORT" -sTCP:LISTEN >/dev/null 2>&1 || lsof -nP -iTCP:"$PG_PORT" -sTCP:LISTEN >/dev/null 2>&1; then
  echo "port $API_PORT or $PG_PORT already in use; set API_PORT/PG_PORT to free ports" >&2; exit 1
fi

if [ ! -x "$ROOT/.venv/bin/uvicorn" ]; then
  uv venv --python 3.12 "$ROOT/.venv"
  uv pip install --python "$ROOT/.venv/bin/python" -r "$ROOT/backend/requirements.txt"
fi

initdb -D "$RUN_DIR/pg" -U weatherfall --auth=trust >"$RUN_DIR/initdb.log" 2>&1
pg_ctl -D "$RUN_DIR/pg" -o "-p $PG_PORT -k $RUN_DIR" -l "$RUN_DIR/pg.log" start >/dev/null
for _ in $(seq 1 20); do pg_isready -h "$RUN_DIR" -p "$PG_PORT" >/dev/null 2>&1 && break; sleep 0.5; done
createdb -h "$RUN_DIR" -p "$PG_PORT" -U weatherfall weatherfall_db

# Invalid key (not a missing one) makes every agent take its deterministic fallback;
# an unreachable Redis makes the API run simulations in-process.
cd "$ROOT/backend"
DATABASE_URL="postgresql://weatherfall@127.0.0.1:$PG_PORT/weatherfall_db?sslmode=disable" \
GROQ_API_KEY="${GROQ_API_KEY:-verify-invalid-key}" \
REDIS_URL="redis://127.0.0.1:1/0" \
  nohup "$ROOT/.venv/bin/uvicorn" main:app --host 127.0.0.1 --port "$API_PORT" >"$RUN_DIR/api.log" 2>&1 &
echo $! >"$RUN_DIR/api.pid"
printf 'API=http://127.0.0.1:%s\nPG_PORT=%s\n' "$API_PORT" "$PG_PORT" >"$RUN_DIR/env"

for _ in $(seq 1 60); do
  n=$(curl -s "http://127.0.0.1:$API_PORT/api/v1/topology" | python3 -c 'import sys,json;print(len(json.load(sys.stdin)["nodes"]))' 2>/dev/null || echo 0)
  [ "$n" -gt 0 ] && { echo "ready: $n nodes"; echo "$RUN_DIR"; exit 0; }
  sleep 1
done
echo "not ready after 60s; see $RUN_DIR/api.log" >&2; tail -20 "$RUN_DIR/api.log" >&2; exit 1
