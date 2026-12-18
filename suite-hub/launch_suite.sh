#!/usr/bin/env bash
set -euo pipefail

SUITE_DIR="/opt/suite-hub"
URL="http://127.0.0.1:8700"
LOG_DIR="${HOME}/.local/share/suite-hub/logs"
mkdir -p "$LOG_DIR"

if ! curl -fsS "${URL}/api/health" >/dev/null 2>&1; then
  nohup python3 "${SUITE_DIR}/suite_hub.py" --host 127.0.0.1 --port 8700 \
    >> "${LOG_DIR}/suite-hub.log" 2>&1 &
  for _ in $(seq 1 30); do
    if curl -fsS "${URL}/api/health" >/dev/null 2>&1; then
      break
    fi
    sleep 0.3
  done
fi

if command -v firefox >/dev/null 2>&1; then
  nohup firefox "${URL}" >/dev/null 2>&1 &
else
  xdg-open "${URL}" >/dev/null 2>&1 &
fi
