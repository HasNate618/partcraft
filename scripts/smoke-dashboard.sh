#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PORT="${STARK_SMOKE_PORT:-8766}"
BASE="http://127.0.0.1:${PORT}"
TMP="$(mktemp -d)"
SERVER_PID=""

cleanup() {
  if [[ -n "${SERVER_PID}" ]]; then
    kill "${SERVER_PID}" 2>/dev/null || true
    wait "${SERVER_PID}" 2>/dev/null || true
  fi
  rm -rf "${TMP}"
}
trap cleanup EXIT

python3 -m http.server "${PORT}" --bind 127.0.0.1 --directory "${ROOT}" \
  >"${TMP}/server.log" 2>&1 &
SERVER_PID=$!

for _ in $(seq 1 50); do
  if curl --silent --fail "${BASE}/docs/design-directions/dashboard.html" >/dev/null; then
    break
  fi
  sleep 0.1
done

chromium \
  --headless \
  --no-sandbox \
  --disable-gpu \
  --enable-unsafe-swiftshader \
  --hide-scrollbars \
  --window-size=1440,960 \
  --virtual-time-budget=20000 \
  --enable-logging=stderr \
  --v=0 \
  --dump-dom "${BASE}/docs/design-directions/dashboard.html?mock=1" \
  >"${TMP}/dom.html" 2>"${TMP}/chromium.log"

rg -q 'id="cadViewport"' "${TMP}/dom.html"
rg -q '<canvas' "${TMP}/dom.html"
rg -q 'data-measured-bbox="40\.00 × 40\.00 × 6\.00"' "${TMP}/dom.html"
rg -q 'data-dashboard-ready="true"' "${TMP}/dom.html"

if rg -q 'Uncaught (TypeError|ReferenceError|SyntaxError)|Uncaught Error:' "${TMP}/chromium.log"; then
  rg 'Uncaught (TypeError|ReferenceError|SyntaxError)|Uncaught Error:' "${TMP}/chromium.log" >&2
  exit 1
fi

printf '%s\n' 'dashboard smoke passed'
