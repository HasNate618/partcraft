#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PORT="${PARTCRAFT_SMOKE_PORT:-8766}"
BASE="http://127.0.0.1:${PORT}"
TIMEOUT_MS="${PARTCRAFT_SMOKE_TIMEOUT_MS:-120000}"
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
    if ! kill -0 "${SERVER_PID}" 2>/dev/null; then
      cat "${TMP}/server.log" >&2
      printf '%s\n' 'dashboard smoke failed: port is owned by another server' >&2
      exit 1
    fi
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

async function waitFor(check, label, timeout = 5000) {
  const deadline = Date.now() + timeout;
  while (Date.now() < deadline) {
    if (await check()) return;
    await sleep(50);
  }
  throw new Error(`Timed out waiting for ${label}`);
}

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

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
      for (const listener of this.listeners.get(message.method) || []) listener(message.params, message.sessionId);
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

  on(method, listener, sessionId) {
    const listeners = this.listeners.get(method) || [];
    listeners.push((params, eventSessionId) => {
      if (sessionId && eventSessionId !== sessionId) return;
      listener(params);
    });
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

async function click(cdp, sessionId, selector) {
  const point = await evaluate(cdp, sessionId, `(() => {
    const element = document.querySelector(${JSON.stringify(selector)});
    if (!element) throw new Error('Missing control: ${selector}');
    if (element.disabled) throw new Error('Disabled control: ${selector}');
    const rect = element.getBoundingClientRect();
    if (!rect.width || !rect.height) throw new Error('Hidden control: ${selector}');
    return { x: rect.x + rect.width / 2, y: rect.y + rect.height / 2 };
  })()`);
  await cdp.send('Input.dispatchMouseEvent', { type: 'mousePressed', ...point, button: 'left', clickCount: 1 }, sessionId);
  await cdp.send('Input.dispatchMouseEvent', { type: 'mouseReleased', ...point, button: 'left', clickCount: 1 }, sessionId);
}

async function drag(cdp, sessionId, selector, delta) {
  const point = await evaluate(cdp, sessionId, `(() => {
    const rect = document.querySelector(${JSON.stringify(selector)}).getBoundingClientRect();
    return { x: rect.x + rect.width / 2, y: rect.y + rect.height / 2 };
  })()`);
  await cdp.send('Input.dispatchMouseEvent', { type: 'mousePressed', ...point, button: 'left', clickCount: 1 }, sessionId);
  await cdp.send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: point.x + delta.x / 2, y: point.y + delta.y / 2, button: 'left', buttons: 1 }, sessionId);
  await cdp.send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: point.x + delta.x, y: point.y + delta.y, button: 'left', buttons: 1 }, sessionId);
  await cdp.send('Input.dispatchMouseEvent', { type: 'mouseReleased', x: point.x + delta.x, y: point.y + delta.y, button: 'left', clickCount: 1 }, sessionId);
}

async function frame(cdp, sessionId) {
  await sleep(350);
  return evaluate(cdp, sessionId, `(() => {
    const source = document.querySelector('#cadViewport canvas');
    const gl = source.getContext('webgl2') || source.getContext('webgl');
    if (!gl) throw new Error('Canvas has no WebGL context');
    const pixels = new Uint8Array(source.width * source.height * 4);
    gl.readPixels(0, 0, source.width, source.height, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
    let hash = 2166136261;
    let brightModelPixels = 0;
    for (let index = 0; index < pixels.length; index += 4) {
      if (pixels[index] > 90 && pixels[index + 1] > 90 && pixels[index + 2] > 90) {
        brightModelPixels += 1;
      }
      if (index % 16 === 0) {
        hash ^= pixels[index];
        hash = Math.imul(hash, 16777619);
        hash ^= pixels[index + 1];
        hash = Math.imul(hash, 16777619);
        hash ^= pixels[index + 2];
        hash = Math.imul(hash, 16777619);
      }
    }
    return { hash: (hash >>> 0).toString(16), brightModelPixels };
  })()`);
}

async function watchLoadStatus(cdp, sessionId) {
  await evaluate(cdp, sessionId, `(() => {
    window.__loadStatusObserver?.disconnect();
    window.__sawLoading = false;
    window.__loadingSliceState = null;
    const status = document.getElementById('viewportStatus');
    window.__loadStatusObserver = new MutationObserver(() => {
      if (status.textContent === 'loading STEP…') {
        window.__sawLoading = true;
        window.__loadingSliceState = {
          disabled: document.getElementById('sliceBtn').disabled,
          label: document.getElementById('sliceBtn').querySelector('span').textContent,
          ready: document.body.getAttribute('data-dashboard-ready')
        };
      }
    });
    window.__loadStatusObserver.observe(status, { childList: true, subtree: true, characterData: true });
  })()`);
}

async function createPass(cdp, { blockStep = false, malformedReceipt = null, url = `${base}/docs/design-directions/dashboard.html?mock=1` } = {}) {
  const { targetId } = await cdp.send('Target.createTarget', { url: 'about:blank' });
  const { sessionId } = await cdp.send('Target.attachToTarget', { targetId, flatten: true });
  const errors = [];
  const failedStepRequests = [];
  const requests = new Map();
  const blockedStepRequestIds = new Set();
  let blockedStepRequests = 0;
  let stepRequests = 0;
  cdp.on('Runtime.exceptionThrown', (event) => {
    errors.push(`Uncaught JavaScript: ${event.exceptionDetails.exception?.description || event.exceptionDetails.text}`);
  }, sessionId);
  cdp.on('Runtime.consoleAPICalled', (event) => {
    if (event.type === 'error') {
      errors.push(`Console error: ${event.args.map((arg) => arg.value ?? arg.description).join(' ')}`);
    }
  }, sessionId);
  cdp.on('Log.entryAdded', (event) => {
    const entry = event.entry;
    if (entry.level !== 'error') return;
    const requestId = entry.networkRequestId ?? entry.requestId;
    if (blockedStepRequestIds.has(requestId)) return;
    errors.push(`Browser log error: ${entry.text}`);
  }, sessionId);
  cdp.on('Network.requestWillBeSent', (event) => {
    requests.set(event.requestId, event.request.url);
    if (event.request.url.endsWith('/part.step')) {
      stepRequests += 1;
      if (blockStep) blockedStepRequestIds.add(event.requestId);
    }
  }, sessionId);
  cdp.on('Network.responseReceived', (event) => {
    if (event.response.url.endsWith('/part.step') && event.response.status >= 400) {
      failedStepRequests.push(`${event.response.url}: HTTP ${event.response.status}`);
    }
  }, sessionId);
  cdp.on('Network.loadingFailed', (event) => {
    const url = requests.get(event.requestId) || '';
    if (blockedStepRequestIds.has(event.requestId)) return;
    if (url.endsWith('/part.step') && !blockStep) {
      failedStepRequests.push(`${url}: ${event.errorText}`);
    }
  }, sessionId);
  cdp.on('Fetch.requestPaused', async (event) => {
    try {
      if (blockStep && event.request.url.endsWith('/part.step')) {
        blockedStepRequestIds.add(event.requestId);
        blockedStepRequests += 1;
        await cdp.send('Fetch.failRequest', { requestId: event.requestId, errorReason: 'BlockedByClient' }, sessionId);
      } else {
        await cdp.send('Fetch.continueRequest', { requestId: event.requestId }, sessionId);
      }
    } catch (error) {
      errors.push(`Request interception failed: ${error.message}`);
    }
  }, sessionId);

  await cdp.send('Page.enable', {}, sessionId);
  await cdp.send('Runtime.enable', {}, sessionId);
  await cdp.send('Network.enable', {}, sessionId);
  await cdp.send('Log.enable', {}, sessionId);
  if (blockStep) {
    await cdp.send('Fetch.enable', { patterns: [{ urlPattern: '*part.step', requestStage: 'Request' }] }, sessionId);
  }
  if (malformedReceipt) {
    await cdp.send('Page.addScriptToEvaluateOnNewDocument', {
      source: `(() => {
        const nativeFetch = window.fetch.bind(window);
        window.fetch = async (...args) => {
          const response = await nativeFetch(...args);
          if (!String(args[0]).endsWith('/receipt.json')) return response;
          let receipt = await response.json();
          ${malformedReceipt}
          return new Response(JSON.stringify(receipt), { status: 200, headers: { 'content-type': 'application/json' } });
        };
      })();`,
    }, sessionId);
  }
  await cdp.send('Page.navigate', { url }, sessionId);
  return {
    targetId,
    sessionId,
    errors,
    failedStepRequests,
    blockedStepRequests: () => blockedStepRequests,
    stepRequests: () => stepRequests,
  };
}

function throwIfErrors(pass) {
  if (pass.errors.length) throw new Error(pass.errors.join('\n'));
}

async function positivePass(cdp) {
  const pass = await createPass(cdp);
  const { targetId, sessionId } = pass;
  const deadline = Date.now() + timeoutMs;
  let lastState;
  while (Date.now() < deadline) {
    throwIfErrors(pass);
    if (pass.failedStepRequests.length) throw new Error(`STEP loading failed: ${pass.failedStepRequests.join('\n')}`);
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
          status: document.getElementById('viewportStatus')?.textContent || '',
          judgeVolume: document.getElementById('judgeVolume')?.textContent || '',
          judgePrintTime: document.getElementById('judgePrintTime')?.textContent || '',
          judgeMessage: document.getElementById('judgeMessage')?.textContent || '',
          sessionCount: document.getElementById('sessionCount')?.textContent || '',
          brand: document.querySelector('.brand-name')?.textContent || '',
          brandMark: Boolean(document.querySelector('.brand-mark')),
          modelLabel: document.getElementById('sidebarModel')?.textContent || '',
          subtitle: document.querySelector('.brand-subtitle')?.textContent || '',
          settingsHidden: document.getElementById('modelSettingsBtn')?.hidden !== false,
          renderedRuns: document.querySelectorAll('#sessionList .session').length,
          unsupportedTools: document.querySelectorAll('[data-viewer-action="select"], [data-viewer-action="orbit"]').length,
          sliceDisabled: document.getElementById('sliceBtn')?.disabled ?? true,
          sliceLabel: document.getElementById('sliceBtn')?.querySelector('span')?.textContent || ''
        };
      })()`);
    } catch (error) {
      if (!String(error.message).includes('context')) throw error;
      await sleep(100);
      continue;
    }
    if (lastState.viewerErrorVisible) throw new Error(`Dashboard load failed: ${lastState.viewerError || lastState.status}`);
    if (lastState.readyAttribute !== 'true') assert(lastState.sliceDisabled, 'Slice became enabled before dashboard readiness');
    if (
      lastState.readyAttribute === 'true'
      && lastState.windowReady
      && lastState.canvasPresent
      && lastState.measuredBbox === expectedBbox
      && lastState.judgeVolume === '9.16 cm³'
      && lastState.judgePrintTime === '27 min'
    ) break;
    await sleep(200);
  }

  assert(lastState?.readyAttribute === 'true', `Timed out waiting for full dashboard readiness: ${JSON.stringify(lastState)}`);
  assert(lastState.windowReady && lastState.canvasPresent, `Incomplete readiness: ${JSON.stringify(lastState)}`);
  assert(lastState.measuredBbox === expectedBbox, `Wrong measured bbox: ${lastState.measuredBbox}`);
  assert(lastState.judgeVolume === '9.16 cm³', `Wrong judge volume: ${lastState.judgeVolume}`);
  assert(lastState.judgePrintTime === '27 min', `Wrong judge print time: ${lastState.judgePrintTime}`);
  assert(lastState.judgeMessage.includes('part.step'), 'Judge receipt does not name part.step');
  assert(lastState.brand === 'PartCraft', `Wrong dashboard brand: ${lastState.brand}`);
  assert(!lastState.brandMark && lastState.subtitle === '' && lastState.settingsHidden,
    `Sidebar cleanup regressed: ${JSON.stringify(lastState)}`);
  assert(Number(lastState.sessionCount) === lastState.renderedRuns && lastState.renderedRuns === 1, 'Sidebar count does not match rendered runs');
  assert(lastState.unsupportedTools === 0, 'Unsupported Select/Orbit controls are still present');
  assert(!lastState.sliceDisabled && lastState.sliceLabel === 'Slice', 'Slice was not enabled by current measured evidence');

  const baseline = await frame(cdp, sessionId);
  assert(baseline.brightModelPixels >= 500, `STEP model did not render enough geometry pixels: ${baseline.brightModelPixels}`);

  await click(cdp, sessionId, '[data-view-mode="wireframe"]');
  const wireframe = await frame(cdp, sessionId);
  assert(await evaluate(cdp, sessionId, `document.querySelector('[data-view-mode="wireframe"]').classList.contains('active')`), 'Wireframe control is not active');
  assert(await evaluate(cdp, sessionId, `!document.querySelector('[data-view-mode="shaded"]').classList.contains('active')`), 'Shaded control remained active');
  assert(wireframe.hash !== baseline.hash, 'Wireframe did not change rendered output');
  await click(cdp, sessionId, '[data-view-mode="shaded"]');
  assert((await frame(cdp, sessionId)).hash === baseline.hash, 'Shaded mode did not restore rendered output');

  await click(cdp, sessionId, '[data-viewer-action="grid"]');
  const noGrid = await frame(cdp, sessionId);
  assert(await evaluate(cdp, sessionId, `!document.querySelector('[data-viewer-action="grid"]').classList.contains('active')`), 'Grid control did not become inactive');
  assert(noGrid.hash !== baseline.hash, 'Grid toggle did not change rendered output');
  await click(cdp, sessionId, '[data-viewer-action="grid"]');
  assert((await frame(cdp, sessionId)).hash === baseline.hash, 'Grid did not return to its initial visible state');

  await click(cdp, sessionId, '[data-viewer-action="dimensions"]');
  assert(await evaluate(cdp, sessionId, `document.getElementById('geometryFacts').hidden`), 'Dimensions remained visible');
  assert(await evaluate(cdp, sessionId, `!document.querySelector('[data-viewer-action="dimensions"]').classList.contains('active')`), 'Dimensions control remained active');
  await click(cdp, sessionId, '[data-viewer-action="dimensions"]');
  assert(await evaluate(cdp, sessionId, `!document.getElementById('geometryFacts').hidden`), 'Dimensions did not become visible');
  assert(await evaluate(cdp, sessionId, `document.querySelector('[data-viewer-action="dimensions"]').classList.contains('active')`), 'Dimensions control did not become active');

  await click(cdp, sessionId, '[data-viewer-action="zoom-in"]');
  const zoomedIn = await frame(cdp, sessionId);
  assert(zoomedIn.hash !== baseline.hash, 'Zoom-in did not change rendered output');
  await click(cdp, sessionId, '[data-viewer-action="zoom-out"]');
  const zoomedOut = await frame(cdp, sessionId);
  assert(zoomedOut.hash !== zoomedIn.hash, 'Zoom-out did not change rendered output');
  await click(cdp, sessionId, '[data-viewer-action="fit"][title="Fit model"]');
  assert((await frame(cdp, sessionId)).hash === baseline.hash, 'Fit did not restore the initial camera framing');

  await drag(cdp, sessionId, '#cadViewport canvas', { x: 120, y: 55 });
  await sleep(800);
  const orbited = await frame(cdp, sessionId);
  assert(orbited.hash !== baseline.hash, 'Orbit drag did not change rendered output');
  await click(cdp, sessionId, '[data-viewer-action="fit"][title="Fit model"]');
  assert((await frame(cdp, sessionId)).hash === baseline.hash, 'Fit did not restore the baseline after orbit');

  await click(cdp, sessionId, '#sliceBtn');
  const sliceDeadline = Date.now() + 5000;
  while (Date.now() < sliceDeadline) {
    if (await evaluate(cdp, sessionId, `document.getElementById('sliceBtn').querySelector('span').textContent === 'Download G-code'`)) break;
    await sleep(100);
  }
  assert(await evaluate(cdp, sessionId, `document.getElementById('sliceBtn').querySelector('span').textContent === 'Download G-code'`), 'Slice did not reach mock G-code readiness');
  await evaluate(cdp, sessionId, `document.getElementById('composerInput').value = 'Reload this plate'`);
  await watchLoadStatus(cdp, sessionId);
  await click(cdp, sessionId, '#sendBtn');
  const resetDeadline = Date.now() + 5000;
  while (Date.now() < resetDeadline) {
    if (await evaluate(cdp, sessionId, `window.__sawLoading`)) break;
    await sleep(100);
  }
  assert(await evaluate(cdp, sessionId, `window.__sawLoading`), 'Reload did not begin');
  const loadingSliceState = await evaluate(cdp, sessionId, `window.__loadingSliceState`);
  assert(loadingSliceState?.disabled && loadingSliceState.label === 'Slice' && loadingSliceState.ready !== 'true', `clearEvidence did not reset Slice state: ${JSON.stringify(loadingSliceState)}`);
  const reloadDeadline = Date.now() + timeoutMs;
  while (Date.now() < reloadDeadline) {
    if (await evaluate(cdp, sessionId, `window.__dashboardReady === true`)) break;
    await sleep(100);
  }
  assert(await evaluate(cdp, sessionId, `window.__dashboardReady === true && !document.getElementById('sliceBtn').disabled && document.getElementById('sliceBtn').querySelector('span').textContent === 'Slice'`), 'Reload did not restore current-generation Slice readiness');

  await click(cdp, sessionId, '#sliceBtn');
  await evaluate(cdp, sessionId, `document.getElementById('composerInput').value = 'Supersede pending slice'`);
  await watchLoadStatus(cdp, sessionId);
  await click(cdp, sessionId, '#sendBtn');
  const supersedeDeadline = Date.now() + 5000;
  while (Date.now() < supersedeDeadline) {
    if (await evaluate(cdp, sessionId, `window.__sawLoading`)) break;
    await sleep(100);
  }
  assert(await evaluate(cdp, sessionId, `window.__sawLoading`), 'Superseding load did not begin');
  await sleep(1100);
  assert(await evaluate(cdp, sessionId, `document.getElementById('sliceBtn').querySelector('span').textContent !== 'Download G-code'`), 'A stale slice completion fabricated G-code readiness');

  throwIfErrors(pass);
  assert(pass.failedStepRequests.length === 0, `STEP loading failed: ${pass.failedStepRequests.join('\n')}`);
  console.log(`CDP positive pass: receipt values, ${baseline.brightModelPixels} model pixels, orbit/controls, and generation-safe Slice verified`);
  await cdp.send('Target.closeTarget', { targetId });
}

async function negativePass(cdp) {
  const pass = await createPass(cdp, { blockStep: true });
  const { sessionId } = pass;
  const deadline = Date.now() + timeoutMs;
  let lastState;
  while (Date.now() < deadline) {
    throwIfErrors(pass);
    lastState = await evaluate(cdp, sessionId, `(() => {
      const error = document.getElementById('viewerError');
      return {
        readyAttribute: document.body?.getAttribute('data-dashboard-ready'),
        windowReady: window.__dashboardReady === true,
        errorVisible: error?.classList.contains('visible') || false,
        errorText: error?.textContent || '',
        status: document.getElementById('viewportStatus')?.textContent || '',
        checks: document.getElementById('partChecks')?.textContent || '',
        measuredBbox: document.getElementById('geometryFacts')?.dataset.measuredBbox || '',
        bbox: document.getElementById('viewportBbox')?.textContent || '',
        volume: document.getElementById('viewportVolume')?.textContent || '',
        judgeMessage: document.getElementById('judgeMessage')?.textContent || '',
        receiptPresent: Boolean(document.getElementById('judgeReceipt')?.children.length),
        successChat: [...document.querySelectorAll('.message.assistant .bubble')].some((node) => node.textContent.includes('Generated')),
        sliceDisabled: document.getElementById('sliceBtn')?.disabled ?? true,
        sliceLabel: document.getElementById('sliceBtn')?.querySelector('span')?.textContent || ''
      };
    })()`);
    if (lastState.errorVisible && pass.blockedStepRequests() > 0) break;
    await sleep(100);
  }
  assert(lastState?.errorVisible, `Timed out waiting for STEP failure UI: ${JSON.stringify(lastState)}`);
  assert(lastState.readyAttribute !== 'true' && !lastState.windowReady, 'Failed STEP load set readiness');
  assert(lastState.status === 'viewer error' && lastState.errorText.length > 0, 'STEP failure did not show the viewer error');
  assert(!lastState.checks.includes('All checks passed') && !lastState.status.includes('measured solid'), 'Failed STEP load fabricated success status');
  assert(!lastState.measuredBbox && lastState.bbox === '— × — × — mm' && lastState.volume === '—', 'Failed STEP load displayed measured facts');
  assert(!lastState.receiptPresent && !lastState.successChat && !lastState.judgeMessage.includes('Generated'), 'Failed STEP load fabricated judge/chat success');
  assert(lastState.sliceDisabled && lastState.sliceLabel === 'Slice', 'Failed STEP load left Slice enabled or fabricated G-code readiness');
  await evaluate(cdp, sessionId, `document.getElementById('sliceBtn').dispatchEvent(new MouseEvent('click', { bubbles: true }))`);
  await sleep(1100);
  assert(await evaluate(cdp, sessionId, `(() => {
    const button = document.getElementById('sliceBtn');
    return button.disabled && button.querySelector('span').textContent === 'Slice';
  })()`), 'A blocked STEP load fabricated G-code readiness after a Slice click');

  await evaluate(cdp, sessionId, `document.getElementById('composerInput').value = 'Retry this plate'`);
  await click(cdp, sessionId, '#sendBtn');
  const chatDeadline = Date.now() + 10000;
  let failureMessage = '';
  while (Date.now() < chatDeadline) {
    failureMessage = await evaluate(cdp, sessionId, `[...document.querySelectorAll('.message.assistant .bubble')].map((node) => node.textContent).find((text) => text.startsWith('Generation failed:')) || ''`);
    if (failureMessage) break;
    await sleep(100);
  }
  assert(failureMessage.includes(lastState.errorText), `Mock chat failure does not match viewer error: ${failureMessage}`);
  assert(!await evaluate(cdp, sessionId, `[...document.querySelectorAll('.message.assistant .bubble')].some((node) => node.textContent.includes('Generated'))`), 'Mock chat fabricated success after STEP failure');
  throwIfErrors(pass);
  console.log('CDP negative pass: only the blocked STEP error was accepted; Slice stayed disabled and fabricated no G-code readiness');
}

async function malformedReceiptPasses(cdp) {
  const cases = [
    ['empty object', 'receipt = {};', 'schema_version must be 3'],
    ['wrong schema', 'receipt.schema_version = 2;', 'schema_version must be 3'],
    ['failed execution', 'receipt.execution.ok = false;', 'execution was not successful'],
    ['multiple solids', 'receipt.execution.measurement.solid_count = 2;', 'one valid watertight solid'],
    ['non-watertight solid', 'receipt.execution.measurement.watertight = false;', 'one valid watertight solid'],
    ['non-finite bbox', 'receipt.execution.measurement.bbox_mm.x = null;', 'bbox_mm.x'],
    ['malformed DfAM', 'receipt.execution.dfam.hard_warnings = "none";', 'hard_warnings'],
    ['malformed print verdict', 'receipt.print_verdict.print_ready = "yes";', 'print_ready must be a boolean'],
  ];
  for (const [label, mutation, expectedError] of cases) {
    const pass = await createPass(cdp, { malformedReceipt: mutation });
    const { targetId, sessionId } = pass;
    await waitFor(async () => {
      throwIfErrors(pass);
      return evaluate(cdp, sessionId, `document.getElementById('viewerError')?.classList.contains('visible') === true`);
    }, `${label} receipt rejection`);
    throwIfErrors(pass);
    const state = await evaluate(cdp, sessionId, `(() => ({
      ready: document.body.getAttribute('data-dashboard-ready') === 'true' || window.__dashboardReady === true,
      error: document.getElementById('viewerError').textContent,
      meta: document.getElementById('partMeta').textContent,
      measuredBbox: document.getElementById('geometryFacts').dataset.measuredBbox || '',
      receiptCount: document.getElementById('judgeReceipt').children.length,
      judgeMessage: document.getElementById('judgeMessage').textContent,
      successChat: [...document.querySelectorAll('.message.assistant .bubble')].some((node) => node.textContent.includes('Generated')),
      sliceDisabled: document.getElementById('sliceBtn').disabled,
      sliceLabel: document.getElementById('sliceBtn').querySelector('span').textContent,
    }))()`);
    assert(!state.ready, `${label}: malformed receipt set readiness`);
    assert(state.error.startsWith('Invalid receipt:') && state.error.includes(expectedError), `${label}: wrong receipt error: ${state.error}`);
    assert(state.meta.includes('awaiting evidence') && !state.measuredBbox, `${label}: malformed receipt rendered measured facts`);
    assert(!state.receiptCount && !state.successChat && !state.judgeMessage.includes('Generated'), `${label}: malformed receipt rendered success copy`);
    assert(state.sliceDisabled && state.sliceLabel === 'Slice', `${label}: malformed receipt enabled Slice`);
    assert(pass.stepRequests() === 0, `${label}: receipt was not rejected before STEP loading`);
    await cdp.send('Target.closeTarget', { targetId });
  }
  console.log(`CDP malformed-receipt passes: ${cases.length} corrupt receipts rejected before geometry or success rendering`);
}

async function standalonePass(cdp) {
  const pass = await createPass(cdp, { url: `${base}/prototypes/cad-viewer/index.html` });
  const { targetId, sessionId } = pass;
  await waitFor(() => evaluate(cdp, sessionId, `window.__viewerReady === true`), 'standalone viewer initialization');
  await evaluate(cdp, sessionId, `(() => {
    const makeStl = (triangles) => {
      const buffer = new ArrayBuffer(84 + triangles.length * 50);
      const view = new DataView(buffer);
      view.setUint32(80, triangles.length, true);
      triangles.forEach((triangle, index) => {
        const offset = 84 + index * 50 + 12;
        triangle.forEach((value, component) => view.setFloat32(offset + component * 4, value, true));
      });
      return buffer;
    };
    window.__standaloneTriangle = [[0, 0, 0, 10, 0, 0, 0, 10, 0]];
    window.__standaloneFastTriangles = [
      [0, 0, 0, 10, 0, 0, 0, 10, 0],
      [20, 0, 0, 30, 0, 0, 20, 10, 0],
    ];
    window.__readOrder = [];
    const nativeRead = File.prototype.arrayBuffer;
    File.prototype.arrayBuffer = function () {
      window.__readOrder.push(this.name);
      if (this.name === 'slow-planar.stl') {
        return new Promise((resolve) => setTimeout(resolve, 600)).then(() => nativeRead.call(this));
      }
      return nativeRead.call(this);
    };
    window.__loadStandaloneStl = (name, triangles) => {
      const transfer = new DataTransfer();
      transfer.items.add(new File([makeStl(triangles)], name, { type: 'model/stl' }));
      const input = document.getElementById('fileInput');
      Object.defineProperty(input, 'files', { configurable: true, value: transfer.files });
      input.dispatchEvent(new Event('change', { bubbles: true }));
    };
  })()`);

  await evaluate(cdp, sessionId, `window.__loadStandaloneStl('slow-planar.stl', window.__standaloneTriangle)`);
  await waitFor(() => evaluate(cdp, sessionId, `window.__readOrder.includes('slow-planar.stl')`), 'delayed standalone read');
  await evaluate(cdp, sessionId, `window.__loadStandaloneStl('fast-planar.stl', window.__standaloneFastTriangles)`);
  await waitFor(async () => {
    throwIfErrors(pass);
    return evaluate(cdp, sessionId, `document.getElementById('fileName').textContent === 'fast-planar.stl' && document.getElementById('fileState').textContent.includes('Ready to inspect')`);
  }, 'latest standalone load');
  await sleep(800);
  throwIfErrors(pass);
  const state = await evaluate(cdp, sessionId, `(() => ({
    name: document.getElementById('fileName').textContent,
    state: document.getElementById('fileState').textContent,
    size: document.getElementById('statSize').textContent,
    triangles: document.getElementById('statTriangles').textContent,
    loading: document.getElementById('loadingState').classList.contains('visible'),
    error: document.getElementById('errorBanner').classList.contains('visible'),
    inputCleared: document.getElementById('fileInput').value === '',
    readOrder: window.__readOrder,
  }))()`);
  assert(state.name === 'fast-planar.stl' && state.state.includes('Ready to inspect'), `Wrong standalone latest-load state: ${JSON.stringify(state)}`);
  assert(state.size === '30.00 × 10.00 × 0.00', `Planar STL bounds were rejected or formatted incorrectly: ${state.size}`);
  assert(state.triangles === '2', `Planar STL triangle count is wrong: ${state.triangles}`);
  assert(!state.loading && !state.error && state.inputCleared, 'Superseded standalone load corrupted loading/error/file-input state');
  assert(state.readOrder.join(',') === 'slow-planar.stl,fast-planar.stl', `Unexpected standalone read order: ${state.readOrder}`);
  await cdp.send('Target.closeTarget', { targetId });
  console.log('CDP standalone pass: planar STL, fixed precision, and delayed latest-request-wins loading verified');
}

async function viewerLifecyclePass(cdp) {
  const pass = await createPass(cdp, { url: `${base}/prototypes/cad-viewer/index.html` });
  const { targetId, sessionId } = pass;
  await waitFor(() => evaluate(cdp, sessionId, `window.__viewerReady === true`), 'lifecycle viewer initialization');
  const result = await evaluate(cdp, sessionId, `(async () => {
    const { createCadViewer } = await import('/prototypes/cad-viewer/viewer.js');
    const ok = (condition, message) => { if (!condition) throw new Error(message); };
    const makeStl = (triangles) => {
      const buffer = new ArrayBuffer(84 + triangles.length * 50);
      const view = new DataView(buffer);
      view.setUint32(80, triangles.length, true);
      triangles.forEach((triangle, index) => {
        const offset = 84 + index * 50 + 12;
        triangle.forEach((value, component) => view.setFloat32(offset + component * 4, value, true));
      });
      return buffer;
    };
    const triangle = [0, 0, 0, 10, 0, 0, 0, 10, 0];
    const secondTriangle = [20, 0, 0, 30, 0, 0, 20, 10, 0];
    const makeContainer = () => {
      const container = document.createElement('div');
      container.style.width = '400px';
      container.style.height = '300px';
      document.body.append(container);
      return container;
    };
    const fakeOcct = {
      ReadStepFile: () => ({
        success: true,
        meshes: [{
          attributes: { position: { array: new Float32Array(triangle) } },
          index: { array: new Uint32Array([0, 1, 2]) },
          brep_faces: [{}],
        }],
      }),
    };
    window.fetch = async () => new Response(new Uint8Array([1]), { status: 200 });
    let loaderAppends = 0;
    let initAttempts = 0;
    const nativeAppend = document.head.appendChild.bind(document.head);
    document.head.appendChild = (node) => {
      if (node.tagName === 'SCRIPT' && node.src.includes('occt-import-js.js')) {
        loaderAppends += 1;
        queueMicrotask(() => {
          if (loaderAppends === 1) node.onerror();
          else node.onload();
        });
        return node;
      }
      return nativeAppend(node);
    };
    window.occtimportjs = () => {
      initAttempts += 1;
      return initAttempts === 1
        ? Promise.reject(new Error('mock WASM initialization failure'))
        : Promise.resolve(fakeOcct);
    };
    const statuses = [];
    const retryViewer = createCadViewer(makeContainer(), { onStatus: (status) => statuses.push(status) });
    const failureNames = [];
    for (let attempt = 0; attempt < 2; attempt += 1) {
      try {
        await retryViewer.loadStep('/mock.step');
      } catch (error) {
        failureNames.push(error.message);
      }
    }
    const retryStats = await retryViewer.loadStep('/mock.step');
    ok(loaderAppends === 3 && initAttempts === 2, 'OpenCascade retries did not create fresh loader/init attempts');
    ok(failureNames[0].includes('Could not download') && failureNames[1].includes('mock WASM'), 'OpenCascade failures were not surfaced');
    ok(retryStats.triangleCount === 1 && statuses.at(-1) === 'Ready to inspect', 'OpenCascade retry did not recover');

    const validReadStep = fakeOcct.ReadStepFile;
    const malformedErrors = [];
    for (const indices of [[0, 1, 3], [0, 0, 0]]) {
      fakeOcct.ReadStepFile = () => ({
        success: true,
        meshes: [{
          attributes: { position: { array: new Float32Array(triangle) } },
          index: { array: new Uint32Array(indices) },
          brep_faces: [{}],
        }],
      });
      try {
        await retryViewer.loadStep('/malformed.step');
      } catch (error) {
        malformedErrors.push(error.message);
      }
    }
    fakeOcct.ReadStepFile = validReadStep;
    ok(malformedErrors[0]?.includes('invalid triangle index'), 'Out-of-range STEP indices were not rejected');
    ok(malformedErrors[1]?.includes('no complete non-zero-area triangles'), 'Degenerate STEP indices were not rejected');
    ok(retryViewer.getStats() === null, 'Malformed STEP geometry left readiness statistics');
    ok(statuses.filter((status) => status === 'Ready to inspect').length === 1, 'Malformed STEP geometry emitted readiness');

    let resolveSlow;
    let resolveFast;
    window.fetch = (url) => new Promise((resolve) => {
      if (url.endsWith('/slow.stl')) resolveSlow = resolve;
      else resolveFast = resolve;
    });
    const latestStatuses = [];
    const latestViewer = createCadViewer(makeContainer(), { onStatus: (status) => latestStatuses.push(status) });
    const slowLoad = latestViewer.loadStl('/slow.stl').then(() => 'resolved', (error) => error.name);
    const fastLoad = latestViewer.loadStl('/fast.stl');
    resolveFast(new Response(makeStl([triangle])));
    const fastStats = await fastLoad;
    const statusCount = latestStatuses.length;
    resolveSlow(new Response(makeStl([triangle, secondTriangle])));
    const slowOutcome = await slowLoad;
    ok(slowOutcome === 'AbortError', 'Out-of-order slow load did not abort');
    ok(fastStats.triangleCount === 1 && latestViewer.getStats() === fastStats, 'Stale load replaced latest statistics');
    ok(latestStatuses.length === statusCount && latestStatuses.at(-1) === 'Ready to inspect', 'Stale load emitted a status commit');

    const nativeRaf = window.requestAnimationFrame.bind(window);
    const nativeCancel = window.cancelAnimationFrame.bind(window);
    const heldFrames = [];
    let holdFrames = false;
    window.requestAnimationFrame = (callback) => {
      const source = Function.prototype.toString.call(callback);
      if (source.includes('function animate(')) return nativeRaf(callback);
      if (holdFrames) {
        heldFrames.push(callback);
        return -heldFrames.length;
      }
      return nativeRaf(callback);
    };
    window.cancelAnimationFrame = (id) => {
      if (id < 0) return;
      nativeCancel(id);
    };
    window.fetch = async () => new Response(new Uint8Array([1]), { status: 200 });
    let postDisposeReadCalls = 0;
    fakeOcct.ReadStepFile = () => {
      postDisposeReadCalls += 1;
      return validReadStep();
    };
    holdFrames = true;
    const disposeStatuses = [];
    const disposeContainer = makeContainer();
    const disposeViewer = createCadViewer(disposeContainer, { onStatus: (status) => disposeStatuses.push(status) });
    const pendingLoad = disposeViewer.loadStep('/pending.step').then(() => 'resolved', (error) => error.name);
    for (let attempt = 0; attempt < 100 && heldFrames.length < 1; attempt += 1) {
      await new Promise((resolve) => setTimeout(resolve, 5));
    }
    ok(heldFrames.length >= 1, 'STEP load did not reach a pending tessellation frame');
    const disposeStatusCount = disposeStatuses.length;
    disposeViewer.dispose();
    while (heldFrames.length) heldFrames.shift()(performance.now());
    holdFrames = false;
    const disposeOutcome = await pendingLoad;
    ok(disposeOutcome === 'AbortError', 'Disposed STEP load did not abort');
    ok(disposeViewer.getStats() === null, 'Disposed viewer committed statistics');
    ok(postDisposeReadCalls === 0, 'Disposed viewer started a post-dispose model parse/commit');
    ok(disposeStatuses.length === disposeStatusCount, 'Disposed viewer emitted a post-dispose status');
    ok(!disposeContainer.querySelector('canvas'), 'Disposed viewer retained its canvas');
    const latestTriangleCount = latestViewer.getStats().triangleCount;
    retryViewer.dispose();
    latestViewer.dispose();
    return {
      loaderAppends,
      initAttempts,
      retryTriangles: retryStats.triangleCount,
      malformedGeometryRejections: malformedErrors.length,
      slowOutcome,
      latestTriangles: latestTriangleCount,
      disposeOutcome,
      postDisposeReadCalls,
      disposeStatusCount,
      finalDisposeStatusCount: disposeStatuses.length,
    };
  })()`);
  assert(result.loaderAppends === 3 && result.initAttempts === 2, `OpenCascade retry counts are wrong: ${JSON.stringify(result)}`);
  assert(result.retryTriangles === 1 && result.malformedGeometryRejections === 2 && result.slowOutcome === 'AbortError', `Viewer retry/geometry/out-of-order behavior is wrong: ${JSON.stringify(result)}`);
  assert(result.latestTriangles === 1 && result.disposeOutcome === 'AbortError' && result.postDisposeReadCalls === 0, `Latest/disposed load behavior is wrong: ${JSON.stringify(result)}`);
  assert(result.finalDisposeStatusCount === result.disposeStatusCount, 'Disposed viewer emitted status after disposal');
  throwIfErrors(pass);
  await cdp.send('Target.closeTarget', { targetId });
  console.log('CDP lifecycle pass: malformed STEP geometry, OpenCascade rejection/retry, out-of-order loads, and no post-dispose commits verified');
}

async function main() {
  const cdp = await CdpClient.connect(await devToolsEndpoint());
  await positivePass(cdp);
  await negativePass(cdp);
  await malformedReceiptPasses(cdp);
  await standalonePass(cdp);
  await viewerLifecyclePass(cdp);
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

if ! kill -0 "${SERVER_PID}" 2>/dev/null; then
  printf '%s\n' 'dashboard smoke failed: launched server exited during validation' >&2
  exit 1
fi

kill "${CHROMIUM_PID}" 2>/dev/null || true
wait "${CHROMIUM_PID}" 2>/dev/null || true
CHROMIUM_PID=""

if rg -q 'Uncaught (TypeError|ReferenceError|SyntaxError)|Uncaught Error:' "${TMP}/chromium.log"; then
  rg 'Uncaught (TypeError|ReferenceError|SyntaxError)|Uncaught Error:' "${TMP}/chromium.log" >&2
  exit 1
fi

printf '%s\n' 'dashboard smoke passed (positive rendering/orbit/Slice, blocked STEP, malformed receipts, standalone concurrency, and viewer lifecycle)'
