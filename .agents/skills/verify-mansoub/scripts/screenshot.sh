#!/usr/bin/env bash
# Screenshot a page of the running instance with headless Chrome.
set -euo pipefail
RUN_DIR="${1:?usage: screenshot.sh RUN_DIR EVIDENCE_DIR [path] [name] [WxH]}"; EVID="${2:?evidence dir}"; source "$RUN_DIR/env"
PAGE="${3:-/}"; NAME="${4:-home}"; SIZE="${5:-1440,900}"
CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
mkdir -p "$EVID"
"$CHROME" --headless=new --disable-gpu --hide-scrollbars --window-size="$SIZE" --virtual-time-budget=8000 \
  --screenshot="$EVID/$NAME.png" "$API$PAGE" >/dev/null 2>&1
test -s "$EVID/$NAME.png" && echo "$EVID/$NAME.png"
