#!/usr/bin/env bash
# Stop only what launch.sh started, then delete RUN_DIR. Evidence lives elsewhere and is kept.
set -uo pipefail
RUN_DIR="${1:?usage: cleanup.sh RUN_DIR}"
case "$RUN_DIR" in /tmp/verify-mansoub.*) ;; *) echo "refusing: not a verify run dir" >&2; exit 1;; esac
[ -f "$RUN_DIR/api.pid" ] && kill "$(cat "$RUN_DIR/api.pid")" 2>/dev/null
[ -d "$RUN_DIR/pg" ] && pg_ctl -D "$RUN_DIR/pg" stop -m fast >/dev/null 2>&1
rm -rf "$RUN_DIR"
echo "cleaned $RUN_DIR"
