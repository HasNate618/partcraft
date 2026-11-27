#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PORT="${STARK_SMOKE_PORT:-8766}"
BASE="http://127.0.0.1:${PORT}"
TIMEOUT_MS="${STARK_SMOKE_TIMEOUT_MS:-120000}"
TMP="$(mktemp -d)"
SERVER_PID=""
CHROMIUM_PID=""

cleanup() {
  if [[ -n "${CHROMIUM_PID}" ]]; then
    kill "${CHROMIUM_PID}" 2>/dev/null || true
    wait "${CHROMIUM_PID}" 2>/dev/null || true
  fi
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

SERVER_READY=false
for _ in $(seq 1 50); do
  if curl --silent --fail "${BASE}/docs/design-directions/dashboard.html" >/dev/null; then
    SERVER_READY=true
    break
  fi
  sleep 0.1
done
if [[ "${SERVER_READY}" != true ]]; then
  cat "${TMP}/server.log" >&2
  printf '%s\n' 'dashboard smoke failed: local server did not start' >&2
  exit 1
fi

chromium \
  --headless \
  --no-sandbox \
  --disable-gpu \
  --disable-dev-shm-usage \
  --enable-unsafe-swiftshader \
  --hide-scrollbars \
  --no-first-run \
  --no-default-browser-check \
  --window-size=1440,960 \
  --remote-debugging-port=0 \
  --user-data-dir="${TMP}/chromium-profile" \
  about:blank \
  >"${TMP}/chromium.log" 2>&1 &
CHROMIUM_PID=$!

if ! SMOKE_BASE="${BASE}" SMOKE_TIMEOUT_MS="${TIMEOUT_MS}" SMOKE_PROFILE="${TMP}/chromium-profile" node <<'NODE'
const fs = require('node:fs');
const path = require('node:path');

const base = process.env.SMOKE_BASE;
const timeoutMs = Number(process.env.SMOKE_TIMEOUT_MS);
const profile = process.env.SMOKE_PROFILE;
const expectedBbox = '40.00 × 40.00 × 6.00';
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

class CdpClient {
  constructor(socket) {
    this.socket = socket;
    this.nextId = 1;
    this.pending = new Map();
    this.listeners = new Map();
    socket.addEventListener('message', (event) => {
      const message = JSON.parse(event.data);
      if (message.id) {
        const pending = this.pending.get(message.id);
        if (!pending) return;
        this.pending.delete(message.id);
        clearTimeout(pending.timer);
        if (message.error) pending.reject(new Error(`${message.error.message} (${message.error.code})`));
        else pending.resolve(message.result);
        return;
      }
      for (const listener of this.listeners.get(message.method) || []) listener(message.params);
    });
    socket.addEventListener('close', () => {
      for (const pending of this.pending.values()) {
        clearTimeout(pending.timer);
        pending.reject(new Error('Chromium DevTools socket closed'));
      }
      this.pending.clear();
    });
  }

  static async connect(url) {
    const socket = new WebSocket(url);
    await new Promise((resolve, reject) => {
      socket.addEventListener('open', resolve, { once: true });
      socket.addEventListener('error', () => reject(new Error(`Could not connect to ${url}`)), { once: true });
    });
    return new CdpClient(socket);
  }

  on(method, listener) {
    const listeners = this.listeners.get(method) || [];
    listeners.push(listener);
    this.listeners.set(method, listeners);
  }

  send(method, params = {}, sessionId) {
    const id = this.nextId++;
    const payload = { id, method, params };
    if (sessionId) payload.sessionId = sessionId;
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        this.pending.delete(id);
        reject(new Error(`CDP command timed out: ${method}`));
      }, 10000);
      this.pending.set(id, { resolve, reject, timer });
      this.socket.send(JSON.stringify(payload));
    });
  }
}

async function devToolsEndpoint() {
  const portFile = path.join(profile, 'DevToolsActivePort');
  for (let attempt = 0; attempt < 100; attempt += 1) {
    try {
      const [port, browserPath] = fs.readFileSync(portFile, 'utf8').trim().split('\n');
      if (port && browserPath) return `ws://127.0.0.1:${port}${browserPath}`;
    } catch {}
    await sleep(50);
  }
  throw new Error('Chromium did not expose a DevTools endpoint');
}

async function evaluate(cdp, sessionId, expression) {
  const result = await cdp.send('Runtime.evaluate', {
    expression,
    returnByValue: true,
    awaitPromise: true,
  }, sessionId);
  if (result.exceptionDetails) {
    throw new Error(result.exceptionDetails.exception?.description || result.exceptionDetails.text);
  }
  return result.result.value;
}

async function main() {
  const cdp = await CdpClient.connect(await devToolsEndpoint());
  const { targetId } = await cdp.send('Target.createTarget', { url: 'about:blank' });
  const { sessionId } = await cdp.send('Target.attachToTarget', { targetId, flatten: true });
  const exceptions = [];
  const failedStepRequests = [];
  const requests = new Map();
  cdp.on('Runtime.exceptionThrown', (event) => {
    exceptions.push(event.exceptionDetails.exception?.description || event.exceptionDetails.text);
  });
  cdp.on('Network.requestWillBeSent', (event) => requests.set(event.requestId, event.request.url));
  cdp.on('Network.responseReceived', (event) => {
    const url = requests.get(event.requestId) || event.response.url;
    if (url.endsWith('/part.step') && event.response.status >= 400) {
      failedStepRequests.push(`${url}: HTTP ${event.response.status}`);
    }
  });
  cdp.on('Network.loadingFailed', (event) => {
    const url = requests.get(event.requestId) || '';
    if (url.endsWith('/part.step')) failedStepRequests.push(`${url}: ${event.errorText}`);
  });

  await cdp.send('Page.enable', {}, sessionId);
  await cdp.send('Runtime.enable', {}, sessionId);
  await cdp.send('Network.enable', {}, sessionId);
  await cdp.send('Page.navigate', { url: `${base}/docs/design-directions/dashboard.html?mock=1` }, sessionId);

  const deadline = Date.now() + timeoutMs;
  let lastState;
  while (Date.now() < deadline) {
    if (exceptions.length) throw new Error(`Uncaught JavaScript: ${exceptions.join('\n')}`);
    if (failedStepRequests.length) throw new Error(`STEP loading failed: ${failedStepRequests.join('\n')}`);
    try {
      lastState = await evaluate(cdp, sessionId, `(() => {
        const error = document.getElementById('viewerError');
        return {
          readyAttribute: document.body?.getAttribute('data-dashboard-ready'),
          windowReady: window.__dashboardReady === true,
          canvasPresent: Boolean(document.querySelector('#cadViewport canvas')),
          measuredBbox: document.getElementById('geometryFacts')?.dataset.measuredBbox,
          viewerError: error?.textContent || '',
          viewerErrorVisible: error?.classList.contains('visible') || false,
          status: document.getElementById('viewportStatus')?.textContent || ''
        };
      })()`);
    } catch (error) {
      if (!String(error.message).includes('context')) throw error;
      await sleep(100);
      continue;
    }
    if (lastState.viewerErrorVisible) {
      throw new Error(`Dashboard load failed: ${lastState.viewerError || lastState.status}`);
    }
    if (
      lastState.readyAttribute === 'true'
      && lastState.windowReady
      && lastState.canvasPresent
      && lastState.measuredBbox === expectedBbox
    ) break;
    await sleep(200);
  }

  if (
    lastState?.readyAttribute !== 'true'
    || !lastState.windowReady
    || !lastState.canvasPresent
    || lastState.measuredBbox !== expectedBbox
  ) {
    throw new Error(`Timed out waiting for full dashboard readiness: ${JSON.stringify(lastState)}`);
  }

  const modelPixels = await evaluate(cdp, sessionId, `(() => {
    const source = document.querySelector('#cadViewport canvas');
    const gl = source.getContext('webgl2') || source.getContext('webgl');
    if (!gl) throw new Error('Canvas has no WebGL context');
    const pixels = new Uint8Array(source.width * source.height * 4);
    gl.readPixels(0, 0, source.width, source.height, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
    let brightModelPixels = 0;
    for (let index = 0; index < pixels.length; index += 4) {
      if (pixels[index] > 90 && pixels[index + 1] > 90 && pixels[index + 2] > 90) {
        brightModelPixels += 1;
      }
    }
    return brightModelPixels;
  })()`);
  if (modelPixels < 500) {
    throw new Error(`STEP model did not render enough geometry pixels: ${modelPixels}`);
  }
  if (exceptions.length) throw new Error(`Uncaught JavaScript: ${exceptions.join('\n')}`);
  if (failedStepRequests.length) throw new Error(`STEP loading failed: ${failedStepRequests.join('\n')}`);
  console.log(`CDP verified readiness, ${expectedBbox}, and ${modelPixels} rendered model pixels`);
  cdp.socket.close();
}

main().catch((error) => {
  console.error(error.stack || error);
  process.exit(1);
});
NODE
then
  cat "${TMP}/server.log" >&2 || true
  cat "${TMP}/chromium.log" >&2 || true
  exit 1
fi

kill "${CHROMIUM_PID}" 2>/dev/null || true
wait "${CHROMIUM_PID}" 2>/dev/null || true
CHROMIUM_PID=""

if rg -q 'Uncaught (TypeError|ReferenceError|SyntaxError)|Uncaught Error:' "${TMP}/chromium.log"; then
  rg 'Uncaught (TypeError|ReferenceError|SyntaxError)|Uncaught Error:' "${TMP}/chromium.log" >&2
  exit 1
fi

printf '%s\n' 'dashboard smoke passed'
