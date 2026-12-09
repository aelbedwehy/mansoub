#!/usr/bin/env bash
# Stop only what launch.sh started, then delete RUN_DIR. Evidence lives elsewhere and is kept.
set -uo pipefail
RUN_DIR="${1:?usage: cleanup.sh RUN_DIR}"
case "$RUN_DIR" in /tmp/verify-mansoub.*) ;; *) echo "refusing: not a verify run dir" >&2; exit 1;; esac
[ -f "$RUN_DIR/api.pid" ] && kill "$(cat "$RUN_DIR/api.pid")" 2>/dev/null
# Wait for the API process to actually exit so the port is free for the next run.
for _ in $(seq 1 20); do
  [ -f "$RUN_DIR/api.pid" ] && kill -0 "$(cat "$RUN_DIR/api.pid")" 2>/dev/null || break
  sleep 0.5
done
rm -rf "$RUN_DIR"
echo "cleaned $RUN_DIR"
