#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODEL_PORT="${PARTCRAFT_LIVE_MODEL_PORT:-8778}"
API_PORT="${PARTCRAFT_LIVE_API_PORT:-8779}"
BASE="http://127.0.0.1:${API_PORT}"
TIMEOUT_MS="${PARTCRAFT_LIVE_SMOKE_TIMEOUT_MS:-120000}"
TMP="$(mktemp -d)"
PIDS=()

cleanup() {
  for pid in "${PIDS[@]}"; do
    kill "${pid}" 2>/dev/null || true
    wait "${pid}" 2>/dev/null || true
  done
  rm -rf "${TMP}" 2>/dev/null || true
}
trap cleanup EXIT

cd "${ROOT}"
python3 scripts/fake-model-server.py --port "${MODEL_PORT}" >"${TMP}/model.log" 2>&1 &
PIDS+=("$!")

PARTCRAFT_RESULTS_DIR="${TMP}/results" \
PARTCRAFT_MODEL_BASE_URL="http://127.0.0.1:${MODEL_PORT}/v1" \
PARTCRAFT_MODEL="fake-cad-model" \
PARTCRAFT_MODEL_LABEL="Fake CAD Model" \
nix develop -c uv run uvicorn partcraft.web.app:create_app \
  --factory --host 127.0.0.1 --port "${API_PORT}" \
  >"${TMP}/api.log" 2>&1 &
PIDS+=("$!")

SERVER_READY=false
for _ in $(seq 1 300); do
  if curl --silent --fail "${BASE}/api/health" >/dev/null; then
    if ! kill -0 "${PIDS[1]}" 2>/dev/null; then
      cat "${TMP}/api.log" >&2
      printf '%s\n' 'live dashboard smoke failed: API exited during startup' >&2
      exit 1
    fi
    SERVER_READY=true
    break
  fi
  sleep 0.1
done
if [[ "${SERVER_READY}" != true ]]; then
  cat "${TMP}/model.log" "${TMP}/api.log" >&2
  printf '%s\n' 'live dashboard smoke failed: API did not start' >&2
  exit 1
fi

create_run() {
  local slice="false"
  if [[ "${2:-false}" == "true" ]]; then
    slice="true"
  fi
  curl --silent --fail -X POST "${BASE}/api/runs" \
    -H 'Content-Type: application/json' \
    --data "{\"messages\":[{\"role\":\"user\",\"content\":\"$1\"}],\"slice\":${slice}}" \
    | python3 -c 'import json,sys; print(json.load(sys.stdin)["run_id"])'
}

wait_for_status() {
  local run_id="$1"
  local status=""
  for _ in $(seq 1 300); do
    status="$(curl --silent --fail "${BASE}/api/runs/${run_id}" \
      | python3 -c 'import json,sys; print(json.load(sys.stdin)["status"])')"
    if [[ "${status}" == "completed" || "${status}" == "failed" ]]; then
      break
    fi
    sleep 0.1
  done
  if [[ "${status}" != "completed" ]]; then
    printf 'live dashboard smoke failed: run %s ended as %s\n' "${run_id}" "${status}" >&2
    cat "${TMP}/api.log" >&2
    exit 1
  fi
}

UNSLICED_RUN="$(create_run 'unsliced live cube')"
wait_for_status "${UNSLICED_RUN}"
OTHER_RUN="$(create_run 'other live cube')"
wait_for_status "${OTHER_RUN}"
READY_RUN="$(create_run 'print ready live cube')"
wait_for_status "${READY_RUN}"
INITIAL_SLICE_RUN="$(create_run 'initial slice live cube' true)"
wait_for_status "${INITIAL_SLICE_RUN}"
curl --silent --fail -X POST "${BASE}/api/runs/${READY_RUN}/slice" >/dev/null
wait_for_status "${READY_RUN}"

curl --silent --fail "${BASE}/api/runs/${UNSLICED_RUN}" >"${TMP}/unsliced.json"
curl --silent --fail "${BASE}/api/runs/${OTHER_RUN}" >"${TMP}/other.json"
curl --silent --fail "${BASE}/api/runs/${READY_RUN}" >"${TMP}/ready.json"

CORRUPT_RUN="cccccccccccccccccccccccccccccccc"
mkdir -p "${TMP}/results/runs/${CORRUPT_RUN}"
printf '%s\n' '{not json' >"${TMP}/results/runs/${CORRUPT_RUN}/receipt.json"
printf '%s\n' '{"id":1,"run_id":"cccccccccccccccccccccccccccccccc","stage":"queued","attempt":null,"message":"Run queued","created_at":"2026-01-01T00:00:00+00:00"}' \
  >"${TMP}/results/runs/${CORRUPT_RUN}/events.jsonl"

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
PIDS+=("$!")

if ! SMOKE_BASE="${BASE}" SMOKE_TIMEOUT_MS="${TIMEOUT_MS}" \
  SMOKE_PROFILE="${TMP}/chromium-profile" SMOKE_FIXTURES="${TMP}" \
  UNSLICED_RUN="${UNSLICED_RUN}" OTHER_RUN="${OTHER_RUN}" \
  READY_RUN="${READY_RUN}" INITIAL_SLICE_RUN="${INITIAL_SLICE_RUN}" \
  CORRUPT_RUN="${CORRUPT_RUN}" node <<'NODE'
const fs = require('node:fs');
const path = require('node:path');

const base = process.env.SMOKE_BASE;
const timeoutMs = Number(process.env.SMOKE_TIMEOUT_MS);
const profile = process.env.SMOKE_PROFILE;
const fixtures = process.env.SMOKE_FIXTURES;
const ids = {
  unsliced: process.env.UNSLICED_RUN,
  other: process.env.OTHER_RUN,
  ready: process.env.READY_RUN,
  initialSlice: process.env.INITIAL_SLICE_RUN,
  corrupt: process.env.CORRUPT_RUN,
};
const payloads = Object.fromEntries(
  ['unsliced', 'other', 'ready'].map((name) => [
    name,
    JSON.parse(fs.readFileSync(path.join(fixtures, `${name}.json`), 'utf8')),
  ]),
);
for (const name of ['unsliced', 'other', 'ready']) {
  assert(payloads[name].run_id === ids[name] && payloads[name].receipt.run_id === ids[name],
    `Live fixture ${name} has mismatched run identity`);
}
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

function deferred() {
  let resolve;
  const promise = new Promise((done) => { resolve = done; });
  return { promise, resolve };
}

async function waitFor(check, label, timeout = 30000) {
  const deadline = Date.now() + timeout;
  let lastError;
  while (Date.now() < deadline) {
    try {
      if (await check()) return;
    } catch (error) {
      if (!String(error.message).includes('context')) lastError = error;
    }
    await sleep(50);
  }
  throw new Error(`Timed out waiting for ${label}${lastError ? `: ${lastError.message}` : ''}`);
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
      for (const listener of this.listeners.get(message.method) || []) {
        listener(message.params, message.sessionId);
      }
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
      }, 30000);
      this.pending.set(id, { resolve, reject, timer });
      this.socket.send(JSON.stringify(payload));
    });
  }
}

async function devToolsEndpoint() {
  const portFile = path.join(profile, 'DevToolsActivePort');
  for (let attempt = 0; attempt < 200; attempt += 1) {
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

async function snapshot(cdp, sessionId) {
  return evaluate(cdp, sessionId, `(() => {
    if (!document.body || !['partName', 'partMeta', 'viewportStatus', 'partChecks', 'geometryFacts', 'chatScroll', 'sliceBtn', 'exportStepBtn', 'sessionList'].every((id) => document.getElementById(id))) return null;
    const slice = document.getElementById('sliceBtn');
    const exportStep = document.getElementById('exportStepBtn');
    return {
      mode: document.body.dataset.dashboardMode || '',
      brand: document.querySelector('.brand-name')?.textContent || '',
      modelLabel: document.getElementById('sidebarModel')?.textContent || '',
      subtitle: document.querySelector('.brand-subtitle')?.textContent || '',
      ready: document.body.dataset.dashboardReady === 'true' && window.__dashboardReady === true,
      partName: document.getElementById('partName').textContent,
      partMeta: document.getElementById('partMeta').textContent,
      status: document.getElementById('viewportStatus').textContent,
      checks: document.getElementById('partChecks').textContent,
      measuredBbox: document.getElementById('geometryFacts').dataset.measuredBbox || '',
      judgeMessage: document.getElementById('judgeMessage')?.textContent || [...document.querySelectorAll('#chatScroll .message.assistant .bubble')].at(-1)?.textContent || '',
      judgeSlicer: document.getElementById('judgeSlicerStatus')?.textContent || '',
      judgePrintTime: document.getElementById('judgePrintTime')?.textContent || '',
      printTime: document.getElementById('viewportPrintTime')?.textContent || '',
      viewerError: document.getElementById('viewerError')?.textContent || '',
      chat: [...document.querySelectorAll('#chatScroll .bubble')].map((node) => node.textContent).join('\\n'),
      assistantBubbles: document.querySelectorAll('#chatScroll .message.assistant .bubble').length,
      assistantLabels: [...document.querySelectorAll('#chatScroll .message.assistant .who')].map((node) => node.textContent),
      measuring: document.querySelectorAll('#chatScroll .measuring').length,
      sliceDisabled: slice.disabled,
      sliceLabel: slice.querySelector('span').textContent,
      exportHref: exportStep.getAttribute('href'),
      exportDisabled: exportStep.getAttribute('aria-disabled'),
      activeRun: document.querySelector('#sessionList .session.active')?.dataset.runId || '',
      activeRuns: document.querySelectorAll('#sessionList .session.active').length,
      sessions: [...document.querySelectorAll('#sessionList .session')].map((node) => node.dataset.runId),
      sidebarTitles: [...document.querySelectorAll('#sessionList .session .name')].map((node) => node.textContent),
      sidebarStatuses: [...document.querySelectorAll('#sessionList .session .sub span:last-child')].map((node) => node.textContent),
    };
  })()`);
}

async function createPass(cdp, { url, intercept = null, mockNetwork = true } = {}) {
  const { targetId } = await cdp.send('Target.createTarget', { url: 'about:blank' });
  const { sessionId } = await cdp.send('Target.attachToTarget', { targetId, flatten: true });
  const requests = [];
  const errors = [];
  const sseEvents = [];
  cdp.on('Runtime.exceptionThrown', (event) => {
    errors.push(event.exceptionDetails.exception?.description || event.exceptionDetails.text);
  }, sessionId);
  cdp.on('Network.requestWillBeSent', (event) => {
    requests.push({ url: event.request.url, method: event.request.method, postData: event.request.postData });
  }, sessionId);
  cdp.on('Network.eventSourceMessageReceived', (event) => {
    if (!event.data) return;
    try {
      sseEvents.push(JSON.parse(event.data));
    } catch {}
  }, sessionId);
  cdp.on('Fetch.requestPaused', async (event) => {
    try {
      if (intercept && await intercept(event, { requests, errors }, sessionId)) return;
      await cdp.send('Fetch.continueRequest', { requestId: event.requestId }, sessionId);
    } catch (error) {
      errors.push(`Request interception failed: ${error.message}`);
      try {
        await cdp.send('Fetch.continueRequest', { requestId: event.requestId }, sessionId);
      } catch {}
    }
  }, sessionId);
  await cdp.send('Page.enable', {}, sessionId);
  await cdp.send('Runtime.enable', {}, sessionId);
  await cdp.send('Network.enable', {}, sessionId);
  if (mockNetwork) {
    await cdp.send('Fetch.enable', { patterns: [{ urlPattern: '*', requestStage: 'Request' }] }, sessionId);
  }
  await cdp.send('Page.navigate', { url }, sessionId);
  return { targetId, sessionId, requests, errors, sseEvents };
}

async function fulfill(cdp, sessionId, requestId, payload, status = 200, contentType = 'application/json') {
  const body = typeof payload === 'string' ? payload : JSON.stringify(payload);
  await cdp.send('Fetch.fulfillRequest', {
    requestId,
    responseCode: status,
    responseHeaders: [{ name: 'Content-Type', value: contentType }],
    body: Buffer.from(body).toString('base64'),
  }, sessionId);
}

function throwIfErrors(pass) {
  assert(pass.errors.length === 0, pass.errors.join('\n'));
}

function requestCount(pass, fragment, method) {
  return pass.requests.filter((request) => request.url.includes(fragment)
    && (!method || request.method === method)).length;
}

async function waitForRun(cdp, pass, runId, label) {
  const deadline = Date.now() + timeoutMs;
  let lastState;
  while (Date.now() < deadline) {
    throwIfErrors(pass);
    lastState = await snapshot(cdp, pass.sessionId);
    if (!lastState) {
      lastState = await evaluate(cdp, pass.sessionId, `({
        readyState: document.readyState,
        url: location.href,
        body: Boolean(document.body),
        missing: ['partName', 'partMeta', 'viewportStatus', 'partChecks', 'geometryFacts', 'chatScroll', 'sliceBtn', 'exportStepBtn', 'sessionList'].filter((id) => !document.getElementById(id)),
      })`);
    }
    if (lastState?.mode === 'live' && lastState.ready && lastState.activeRun === runId
      && lastState.measuredBbox === '20.00 × 20.00 × 20.00') {
      throwIfErrors(pass);
      return;
    }
    await sleep(100);
  }
  throw new Error(`Timed out waiting for ${label}: ${JSON.stringify(lastState)}`);
}

async function modelSettingsPass(cdp) {
  const pass = await createPass(cdp, { url: `${base}/`, mockNetwork: false });
  await waitFor(async () => {
    throwIfErrors(pass);
    const state = await snapshot(cdp, pass.sessionId);
    return state?.mode === 'live';
  }, 'model settings dashboard startup', timeoutMs);
  const initial = await evaluate(cdp, pass.sessionId, `({
    brandMark: Boolean(document.querySelector('.brand-mark')),
    subtitle: Boolean(document.querySelector('.brand-subtitle')),
    settingsVisible: !document.getElementById('modelSettingsBtn').hidden,
  })`);
  assert(!initial.brandMark && !initial.subtitle && initial.settingsVisible,
    `Sidebar cleanup or settings entry failed: ${JSON.stringify(initial)}`);

  await click(cdp, pass.sessionId, '#modelSettingsBtn');
  await waitFor(() => evaluate(cdp, pass.sessionId, `document.getElementById('modelSettingsDialog').open`),
    'model settings dialog');
  await waitFor(() => evaluate(cdp, pass.sessionId,
    `document.getElementById('modelOptions').options.length > 0`), 'provider model list');
  await evaluate(cdp, pass.sessionId, `(() => {
    document.getElementById('modelApiKey').value = 'smoke-secret';
    document.getElementById('modelApiKey').dispatchEvent(new Event('input', { bubbles: true }));
    document.getElementById('modelSettingsForm').requestSubmit();
  })()`);
  await waitFor(() => evaluate(cdp, pass.sessionId,
    `!document.getElementById('modelSettingsDialog').open && document.getElementById('sidebarModel').textContent === 'fake-cad-model'`),
    'model settings save');
  const savedResponse = await fetch(`${base}/api/settings`);
  const savedText = await savedResponse.text();
  const saved = JSON.parse(savedText);
  assert(saved.model === 'fake-cad-model' && saved.api_key_configured === true,
    `Saved model settings were incorrect: ${savedText}`);
  assert(!savedText.includes('smoke-secret'), 'Settings API disclosed the API key');
  const settingsPath = path.join(fixtures, 'results', 'dashboard-settings.json');
  const stored = fs.readFileSync(settingsPath, 'utf8');
  assert(!stored.includes('smoke-secret'), 'API key was persisted to disk');
  assert((fs.statSync(settingsPath).mode & 0o777) === 0o600,
    'Model settings file permissions were not restricted');

  await click(cdp, pass.sessionId, '#modelSettingsBtn');
  await waitFor(() => evaluate(cdp, pass.sessionId, `document.getElementById('modelSettingsDialog').open`),
    'model settings reopen');
  await waitFor(() => evaluate(cdp, pass.sessionId,
    `document.getElementById('modelSettingsStatus').dataset.tone === 'ok' && !document.getElementById('refreshModels').disabled`),
    'reopened model settings refresh');
  await evaluate(cdp, pass.sessionId, `(() => {
    window.__modelEndpoint = document.getElementById('modelEndpoint').value;
    document.getElementById('modelEndpoint').value = 'http://127.0.0.1:1/v1';
    document.getElementById('refreshModels').click();
  })()`);
  await waitFor(() => evaluate(cdp, pass.sessionId,
    `document.getElementById('modelSettingsStatus').dataset.tone === 'fail' && document.getElementById('modelSettingsStatus').textContent.includes('manually')`),
    'manual model fallback');
  await evaluate(cdp, pass.sessionId, `(() => {
    document.getElementById('modelEndpoint').value = window.__modelEndpoint;
    document.getElementById('modelId').value = 'fake-cad-model';
    document.getElementById('clearApiKey').click();
    document.getElementById('modelSettingsForm').requestSubmit();
  })()`);
  await waitFor(() => evaluate(cdp, pass.sessionId, `!document.getElementById('modelSettingsDialog').open`),
    'API key clear save');
  const clearedResponse = await fetch(`${base}/api/settings`);
  const cleared = await clearedResponse.json();
  assert(cleared.api_key_configured === false, 'Clear key did not remove the in-memory key');
  assert(!fs.readFileSync(settingsPath, 'utf8').includes('smoke-secret'),
    'Clearing the key left it on disk');
  throwIfErrors(pass);
  console.log('CDP model settings pass: sidebar cleanup, provider selector, memory-only key, persistence, and manual fallback verified');
  await cdp.send('Target.closeTarget', { targetId: pass.targetId });
}

async function unmockedSubmissionPass(cdp) {
  const content = 'unmocked browser cube submission';
  const pass = await createPass(cdp, { url: `${base}/`, mockNetwork: false });
  await waitFor(async () => {
    throwIfErrors(pass);
    const state = await snapshot(cdp, pass.sessionId);
    return state?.mode === 'live';
  }, 'unmocked live dashboard startup', timeoutMs);
  await evaluate(cdp, pass.sessionId, `(() => {
    window.__streamSnapshots = [];
    const chat = document.getElementById('chatScroll');
    window.__streamObserver?.disconnect();
    window.__streamObserver = new MutationObserver(() => {
      const tokens = chat.querySelector('.stream-tokens');
      if (tokens?.textContent) {
        window.__streamSnapshots.push({
          text: tokens.textContent,
          assistants: chat.querySelectorAll('.message.assistant .bubble').length,
        });
      }
    });
    window.__streamObserver.observe(chat, { childList: true, subtree: true, characterData: true });
  })()`);
  await evaluate(cdp, pass.sessionId,
    `document.getElementById('composerInput').value = ${JSON.stringify(content)}`);
  await click(cdp, pass.sessionId, '#sendBtn');
  await waitFor(() => requestCount(pass, '/api/runs', 'POST') === 1,
    'real browser POST /api/runs', timeoutMs);
  const createRequest = pass.requests.find((request) => request.url === `${base}/api/runs`
    && request.method === 'POST');
  const createBody = JSON.parse(createRequest.postData);
  assert(createBody.parent_run_id === null && createBody.slice === false,
    `Unmocked submission sent unexpected run options: ${createRequest.postData}`);
  assert(JSON.stringify(createBody.messages) === JSON.stringify([{ role: 'user', content }]),
    `Unmocked submission sent an unexpected transcript: ${createRequest.postData}`);
  await waitFor(() => pass.sseEvents.some((event) => event.stage === 'completed'),
    'real SSE completion', timeoutMs);
  const runId = pass.sseEvents.find((event) => event.run_id)?.run_id;
  assert(runId, 'Real SSE events did not identify the browser-created run');
  const stages = pass.sseEvents.filter((event) => event.run_id === runId).map((event) => event.stage);
  for (const stage of ['queued', 'generating', 'delta', 'executing', 'completed']) {
    assert(stages.includes(stage), `Real SSE omitted ${stage}: ${stages.join(', ')}`);
  }
  assert(stages.indexOf('generating') < stages.indexOf('executing')
    && stages.indexOf('executing') < stages.indexOf('completed'),
    `Real SSE stages were out of order: ${stages.join(', ')}`);
  await waitForRun(cdp, pass, runId, 'unmocked browser-created geometry');
  const state = await snapshot(cdp, pass.sessionId);
  assert(state.brand === 'PartCraft', `Wrong dashboard brand: ${state.brand}`);
  assert(state.modelLabel === 'Fake CAD Model', `Model label did not come from health: ${state.modelLabel}`);
  assert(state.subtitle === '', `Sidebar subtitle should be removed: ${state.subtitle}`);
  assert(state.chat.includes(content) && state.chat.includes('Generated part.step'),
    `Real submission did not update chat through completion: ${JSON.stringify(state)}`);
  assert(state.measuring === 0 && state.sliceLabel === 'Slice' && !state.sliceDisabled,
    'Real submission did not finish measuring with Slice available');
  assert(state.assistantBubbles === 1,
    `Completed turn rendered duplicate assistant bubbles: ${JSON.stringify(state)}`);
  assert(state.assistantLabels.length === 1 && state.assistantLabels[0] === 'Fake CAD Model',
    `Assistant label did not use the model name: ${JSON.stringify(state.assistantLabels)}`);
  const streamSnapshots = await evaluate(cdp, pass.sessionId, `window.__streamSnapshots`);
  assert(streamSnapshots.length > 0 && streamSnapshots.every((entry) => entry.assistants === 1),
    `Model tokens did not stream into one assistant bubble: ${JSON.stringify(streamSnapshots)}`);
  await waitFor(async () => {
    const current = await snapshot(cdp, pass.sessionId);
    return current?.sidebarTitles.includes('20 mm cube');
  }, 'async session naming sidebar update', timeoutMs);
  const namedState = await snapshot(cdp, pass.sessionId);
  assert(namedState.sidebarTitles.includes('20 mm cube'),
    `Async session naming did not update the sidebar: ${JSON.stringify(namedState.sidebarTitles)}`);
  assert(state.exportHref === `/api/runs/${runId}/artifacts/part.step`,
    'Real completion did not expose the run-scoped STEP export');
  const detail = await (await fetch(`${base}/api/runs/${runId}`)).json();
  assert(detail.status === 'completed' && detail.receipt.execution.ok === true,
    `Unmocked browser run did not complete successfully: ${JSON.stringify(detail)}`);
  throwIfErrors(pass);
  console.log(`CDP unmocked submission pass: real POST and SSE ${stages.join(' → ')} updated chat and loaded measured geometry`);
  await cdp.send('Target.closeTarget', { targetId: pass.targetId });
}

async function unmockedModelFailurePass(cdp) {
  const content = '[fake-model-failure] unmocked browser failure';
  const pass = await createPass(cdp, { url: `${base}/`, mockNetwork: false });
  await waitFor(async () => {
    throwIfErrors(pass);
    const state = await snapshot(cdp, pass.sessionId);
    return state?.mode === 'live';
  }, 'unmocked failure dashboard startup', timeoutMs);
  await evaluate(cdp, pass.sessionId,
    `document.getElementById('composerInput').value = ${JSON.stringify(content)}`);
  await click(cdp, pass.sessionId, '#sendBtn');
  await waitFor(() => requestCount(pass, '/api/runs', 'POST') === 1,
    'real failing browser POST /api/runs', timeoutMs);
  await waitFor(() => pass.sseEvents.some((event) => event.stage === 'failed'),
    'real SSE model failure', timeoutMs);
  const runId = pass.sseEvents.find((event) => event.run_id)?.run_id;
  assert(runId, 'Real failure SSE events did not identify the browser-created run');
  const stages = pass.sseEvents.filter((event) => event.run_id === runId).map((event) => event.stage);
  assert(stages.includes('generating') && stages.includes('failed') && !stages.includes('completed'),
    `Fake-model failure produced unexpected SSE stages: ${stages.join(', ')}`);
  assert(stages.indexOf('generating') < stages.indexOf('failed'),
    `Fake-model failure stages were out of order: ${stages.join(', ')}`);
  const failureDeadline = Date.now() + timeoutMs;
  let failureState;
  while (Date.now() < failureDeadline) {
    throwIfErrors(pass);
    failureState = await snapshot(cdp, pass.sessionId);
    if (failureState?.status === 'run failed' && failureState.checks.includes('model_empty_response')) break;
    await sleep(100);
  }
  assert(failureState?.status === 'run failed' && failureState.checks.includes('model_empty_response'),
    `Real failed receipt did not render: ${JSON.stringify(failureState)}`);
  const state = await snapshot(cdp, pass.sessionId);
  assert(state.checks.includes('model_empty_response') && state.checks.includes('generate'),
    `Failed receipt omitted its real code/stage: ${JSON.stringify(state)}`);
  assert(state.judgeMessage === 'model_empty_response · generate: model returned no assistant content',
    `Failed receipt omitted its real code/stage/message: ${JSON.stringify(state)}`);
  assert(state.chat.includes('model_empty_response') && state.chat.includes('generate')
    && state.chat.includes('model returned no assistant content'),
    `Failed chat omitted the real error: ${JSON.stringify(state.chat)}`);
  assert(!state.ready && state.sliceDisabled && state.sliceLabel === 'Slice',
    'Model failure presented dashboard or Slice readiness');
  assert(!state.measuredBbox && !state.exportHref && state.exportDisabled === 'true',
    'Model failure presented geometry or STEP export');
  assert(!state.judgeSlicer && !state.chat.includes('Generated part.step'),
    'Model failure fabricated geometry or slice success');
  assert(requestCount(pass, `/api/runs/${runId}/artifacts/part.step`) === 0
    && requestCount(pass, '/part.gcode') === 0 && requestCount(pass, '/slice', 'POST') === 0,
    'Model failure requested geometry, G-code, or slicing');
  const detail = await (await fetch(`${base}/api/runs/${runId}`)).json();
  const error = detail.receipt?.execution?.error;
  assert(detail.status === 'failed' && detail.receipt.execution.ok === false
    && error?.code === 'model_empty_response' && error?.stage === 'generate'
    && error?.message === 'model returned no assistant content',
    `Fake model did not produce the expected real failure receipt: ${JSON.stringify(error)}`);
  throwIfErrors(pass);
  console.log('CDP unmocked failure pass: real POST/SSE rendered model_empty_response at generate with no geometry/export/readiness/Slice success');
  await cdp.send('Target.closeTarget', { targetId: pass.targetId });
}

async function initialSliceFinalityPass(cdp) {
  const runId = ids.initialSlice;
  let initialDetailSeen = false;
  const pass = await createPass(cdp, {
    url: `${base}/?run=${runId}`,
    intercept: async (event, { errors }, sessionId) => {
      const url = new URL(event.request.url);
      if (url.pathname === `/api/runs/${runId}` && event.request.method === 'GET'
        && !initialDetailSeen) {
        initialDetailSeen = true;
        await fulfill(cdp, sessionId, event.requestId, {
          run_id: runId,
          status: 'generating',
          receipt: null,
          last_event_id: 0,
        });
        return true;
      }
      assert(!errors.length, errors.join('\n'));
      return false;
    },
  });
  await waitFor(() => pass.sseEvents.some((event) => event.stage === 'completed'
    && event.terminal === false), 'non-terminal generation completion', timeoutMs);
  await waitFor(() => pass.sseEvents.some((event) => event.stage === 'slicing'),
    'slicing after non-terminal generation completion', timeoutMs);
  await waitFor(() => pass.sseEvents.filter((event) => event.stage === 'completed').length === 2,
    'terminal slice completion', timeoutMs);
  await waitForRun(cdp, pass, runId, 'initial slice final outcome');
  throwIfErrors(pass);

  const events = pass.sseEvents.filter((event) => event.run_id === runId);
  const stages = events.filter((event) => event.stage !== 'delta').map((event) => event.stage);
  assert(events.some((event) => event.stage === 'delta'),
    'Initial slice SSE omitted streamed model output');
  assert(JSON.stringify(stages) === JSON.stringify([
    'queued', 'generating', 'executing', 'completed', 'slicing', 'completed',
  ]), `Initial slice SSE stages were out of order: ${stages.join(', ')}`);
  const finalityEvents = events.filter((event) => event.stage !== 'delta');
  assert(finalityEvents[3].terminal === false && finalityEvents[5].terminal === true,
    `Initial slice SSE had incorrect finality: ${JSON.stringify(events)}`);
  assert(requestCount(pass, `/api/runs/${runId}/events`) === 1,
    'Initial slice SSE closed or reconnected after non-terminal generation completion');
  const state = await snapshot(cdp, pass.sessionId);
  assert(state.ready && state.sliceLabel === 'Download G-code' && !state.sliceDisabled
    && state.judgeSlicer === 'slicer ✓',
    `Initial slice final outcome did not render print readiness: ${JSON.stringify(state)}`);
  console.log('CDP initial-slice pass: non-terminal generation completed kept one SSE stream open through slicing and terminal completion');
  await cdp.send('Target.closeTarget', { targetId: pass.targetId });
}

async function sliceThroughSsePass(cdp) {
  const runId = ids.unsliced;
  const initialCursor = payloads.unsliced.last_event_id;
  const slicingCursor = initialCursor + 1;
  const releaseSlicingView = deferred();
  let initialDetailSeen = false;
  let slicingInjected = false;
  let completionHeld = false;
  const pass = await createPass(cdp, {
    url: `${base}/?run=${runId}`,
    intercept: async (event, { errors }, sessionId) => {
      const url = new URL(event.request.url);
      if (url.pathname === `/api/runs/${runId}` && event.request.method === 'GET') {
        if (!initialDetailSeen) {
          initialDetailSeen = true;
          return false;
        }
        if (!slicingInjected) {
          slicingInjected = true;
          await fulfill(cdp, sessionId, event.requestId, {
            ...payloads.unsliced,
            status: 'slicing',
            last_event_id: slicingCursor,
          });
          return true;
        }
      }
      if (url.pathname === `/api/runs/${runId}/events`
        && url.searchParams.get('after') === String(slicingCursor)
        && slicingInjected && !completionHeld) {
        completionHeld = true;
        await releaseSlicingView.promise;
      }
      assert(!errors.length, errors.join('\n'));
      return false;
    },
  });
  await waitForRun(cdp, pass, runId, 'completed not-ready run');
  let state = await snapshot(cdp, pass.sessionId);
  assert(state.sliceLabel === 'Slice' && !state.sliceDisabled, 'Not-ready run did not enable Slice');

  await click(cdp, pass.sessionId, '#sliceBtn');
  await waitFor(() => completionHeld, 'slice terminal followed by a held slicing-state render', timeoutMs);
  throwIfErrors(pass);
  assert(requestCount(pass, `/api/runs/${runId}/events?after=${initialCursor}`) > 0,
    'Slice SSE did not start after the generation terminal cursor');
  state = await snapshot(cdp, pass.sessionId);
  assert(state.ready && state.measuredBbox === '20.00 × 20.00 × 20.00',
    'Slicing status hid otherwise valid geometry');
  assert(state.sliceDisabled && state.sliceLabel === 'Slicing…',
    'Slicing status presented the existing receipt as slice-complete');
  assert(state.judgeSlicer === 'slicer · not sliced' && state.judgePrintTime === 'slicing…',
    `Slicing status retained slice-complete judge evidence: ${JSON.stringify(state)}`);
  assert(state.exportHref === `/api/runs/${runId}/artifacts/part.step`,
    'Slicing status removed the valid STEP export');

  releaseSlicingView.resolve();
  await waitFor(async () => {
    throwIfErrors(pass);
    state = await snapshot(cdp, pass.sessionId);
    return state.ready && state.sliceLabel === 'Download G-code' && !state.sliceDisabled;
  }, 'actual slice SSE completion and Download G-code', timeoutMs);
  assert(state.judgeSlicer === 'slicer ✓' && state.judgePrintTime !== 'slicing…'
    && state.judgePrintTime !== 'not sliced', 'Slice completion did not render print evidence');
  assert(requestCount(pass, `/api/runs/${runId}/events?after=${slicingCursor}`) > 0,
    'Held slicing-state render did not resume from the slicing event cursor');
  throwIfErrors(pass);
  console.log('CDP live slice pass: actual SSE completion after the generation cursor reached Download G-code; slicing state stayed non-complete');
  await cdp.send('Target.closeTarget', { targetId: pass.targetId });
}

async function readyResliceEvidencePass(cdp) {
  const runId = ids.ready;
  const releaseSlicingView = deferred();
  const releaseStaleSidebar = deferred();
  let detailRequests = 0;
  let slicingCursor = null;
  let slicingInjected = false;
  let slicingViewActive = false;
  let completionHeld = false;
  let staleSidebarHeld = false;
  let staleSidebarReleased = false;
  const pass = await createPass(cdp, {
    url: `${base}/?run=${runId}`,
    intercept: async (event, { errors }, sessionId) => {
      const url = new URL(event.request.url);
      if (url.pathname === `/api/runs/${runId}` && event.request.method === 'GET') {
        detailRequests += 1;
        if (detailRequests > 2) slicingViewActive = false;
        if (detailRequests === 2 && slicingCursor !== null) {
          slicingInjected = true;
          slicingViewActive = true;
          await fulfill(cdp, sessionId, event.requestId, {
            ...payloads.ready,
            status: 'slicing',
            last_event_id: slicingCursor,
          });
          return true;
        }
        return false;
      }
      if (url.pathname === '/api/runs' && event.request.method === 'GET' && slicingViewActive) {
        staleSidebarHeld = true;
        await releaseStaleSidebar.promise;
        await fulfill(cdp, sessionId, event.requestId, {
          runs: [{
            run_id: runId,
            title: payloads.ready.receipt.metadata.title,
            status: 'completed',
            execution_ok: true,
            print_ready: true,
            bbox_mm: payloads.ready.receipt.execution.measurement.bbox_mm,
          }],
        });
        staleSidebarReleased = true;
        return true;
      }
      if (url.pathname === `/api/runs/${runId}/events`
        && url.searchParams.get('after') === String(slicingCursor)
        && slicingInjected && !completionHeld) {
        completionHeld = true;
        await releaseSlicingView.promise;
      }
      assert(!errors.length, errors.join('\n'));
      return false;
    },
  });
  await waitForRun(cdp, pass, runId, 'previously print-ready run');
  let state = await snapshot(cdp, pass.sessionId);
  const oldPrintTime = state.printTime;
  assert(state.sliceLabel === 'Download G-code' && !state.sliceDisabled,
    'Previously print-ready run did not render Download G-code');
  assert(state.judgeSlicer === 'slicer ✓' && oldPrintTime !== 'slicing…'
    && oldPrintTime !== 'not sliced', 'Previously print-ready run omitted completed time evidence');
  assert(state.sidebarStatuses.some((text) => text.includes('print ready')),
    'Previously print-ready sidebar item omitted its ready label');

  const response = await fetch(`${base}/api/runs/${runId}/slice`, { method: 'POST' });
  assert(response.ok, `Re-slice request failed: ${response.status}`);
  const slicePayload = await response.json();
  slicingCursor = slicePayload.last_event_id + 1;
  await cdp.send('Page.navigate', { url: `${base}/?run=${runId}&reslice=${Date.now()}` }, pass.sessionId);
  await waitFor(() => completionHeld, 'held re-slice SSE completion', timeoutMs);
  await waitFor(() => staleSidebarHeld, 'held stale completed sidebar response', timeoutMs);
  await waitFor(async () => {
    state = await snapshot(cdp, pass.sessionId);
    const readySidebarText = state.sidebarStatuses[state.sessions.indexOf(runId)] || '';
    return state.sliceDisabled && state.sliceLabel === 'Slicing…'
      && readySidebarText.includes('slicing') && !readySidebarText.includes('print ready');
  }, 'held re-slicing evidence render', timeoutMs);
  throwIfErrors(pass);
  assert(state.ready && state.measuredBbox === '20.00 × 20.00 × 20.00',
    'Re-slicing hid valid measured geometry');
  assert(state.printTime === 'slicing…' && state.judgePrintTime === 'slicing…',
    `Re-slicing retained old viewport or judge print time: ${JSON.stringify(state)}`);
  assert(state.printTime !== oldPrintTime && state.judgePrintTime !== oldPrintTime,
    'Re-slicing reused the previous print duration');
  assert(state.judgeSlicer === 'slicer · not sliced' && !state.checks.includes('All checks passed'),
    `Re-slicing retained print-complete evidence: ${JSON.stringify(state)}`);
  const readySidebarText = state.sidebarStatuses[state.sessions.indexOf(runId)] || '';
  assert(readySidebarText.includes('slicing') && !readySidebarText.includes('print ready'),
    `Re-slicing sidebar item was not pending: ${readySidebarText}`);
  assert(state.exportHref === `/api/runs/${runId}/artifacts/part.step`,
    'Re-slicing removed the valid STEP export');

  releaseStaleSidebar.resolve();
  await waitFor(() => staleSidebarReleased, 'stale completed sidebar response release', timeoutMs);
  await sleep(200);
  state = await snapshot(cdp, pass.sessionId);
  const overlaidSidebarText = state.sidebarStatuses[state.sessions.indexOf(runId)] || '';
  assert(overlaidSidebarText.includes('slicing') && !overlaidSidebarText.includes('print ready'),
    `Held stale completed sidebar response restored print-ready status: ${overlaidSidebarText}`);
  assert(state.printTime === 'slicing…' && state.judgePrintTime === 'slicing…'
    && state.judgeSlicer === 'slicer · not sliced' && state.ready,
    `Held stale completed sidebar response corrupted slicing evidence: ${JSON.stringify(state)}`);

  releaseSlicingView.resolve();
  await waitFor(async () => {
    throwIfErrors(pass);
    state = await snapshot(cdp, pass.sessionId);
    return state.ready && state.sliceLabel === 'Download G-code' && !state.sliceDisabled;
  }, 'actual re-slice SSE completion', timeoutMs);
  assert(state.judgeSlicer === 'slicer ✓' && state.printTime !== 'slicing…'
    && state.judgePrintTime !== 'slicing…', 'Re-slice completion did not restore print evidence');
  assert(requestCount(pass, `/api/runs/${runId}/events?after=${slicingCursor}`) > 0,
    'Re-slice SSE did not resume after the slicing event cursor');
  throwIfErrors(pass);
  console.log('CDP re-slice pass: pending time/sidebar evidence survived a held stale completed sidebar response while Slice showed Slicing…');
  await cdp.send('Target.closeTarget', { targetId: pass.targetId });
}

async function rejectedSlicePass(cdp) {
  const runId = ids.other;
  let sliceAttempts = 0;
  let conflict = false;
  const pass = await createPass(cdp, {
    url: `${base}/?run=${runId}`,
    intercept: async (event, { errors }, sessionId) => {
      const url = new URL(event.request.url);
      if (url.pathname === `/api/runs/${runId}` && event.request.method === 'GET' && conflict) {
        await fulfill(cdp, sessionId, event.requestId, {
          ...payloads.other,
          status: 'slicing',
          last_event_id: payloads.other.last_event_id + 1,
        });
        return true;
      }
      if (url.pathname === `/api/runs/${runId}/events` && conflict) {
        await fulfill(cdp, sessionId, event.requestId, '', 200, 'text/event-stream');
        return true;
      }
      if (url.pathname === `/api/runs/${runId}/slice` && event.request.method === 'POST') {
        sliceAttempts += 1;
        if (sliceAttempts === 1) {
          await fulfill(cdp, sessionId, event.requestId, { detail: 'rejected for smoke' }, 500);
          return true;
        }
        if (sliceAttempts === 2) {
          await cdp.send('Fetch.failRequest', {
            requestId: event.requestId,
            errorReason: 'ConnectionFailed',
          }, sessionId);
          return true;
        }
        conflict = true;
        await fulfill(cdp, sessionId, event.requestId, { detail: 'run is already active' }, 409);
        return true;
      }
      assert(!errors.length, errors.join('\n'));
      return false;
    },
  });
  await waitForRun(cdp, pass, runId, 'rejected-slice valid geometry');
  for (const expectedError of ['Slice request failed: 500', 'Failed to fetch']) {
    await click(cdp, pass.sessionId, '#sliceBtn');
    await waitFor(async () => {
      throwIfErrors(pass);
      const state = await snapshot(cdp, pass.sessionId);
      return state.viewerError.includes(expectedError);
    }, `slice action error ${expectedError}`, timeoutMs);
    const state = await snapshot(cdp, pass.sessionId);
    assert(state.ready && state.measuredBbox === '20.00 × 20.00 × 20.00',
      `Slice action error invalidated valid geometry/readiness: ${JSON.stringify(state)}`);
    assert(state.status !== 'viewer error' && state.sliceLabel === 'Slice' && !state.sliceDisabled,
      `Slice action error was misclassified as a viewer failure: ${JSON.stringify(state)}`);
    assert(state.exportHref === `/api/runs/${runId}/artifacts/part.step`,
      'Slice action error removed the valid STEP export');
    assert(state.judgeSlicer === 'slicer · not sliced' && state.checks !== 'All checks passed',
      'Slice action error fabricated slice success');
  }

  await click(cdp, pass.sessionId, '#sliceBtn');
  await waitFor(() => requestCount(pass, `/api/runs/${runId}/events`) > 0,
    '409 slice status refresh and SSE subscription', timeoutMs);
  await waitFor(async () => {
    throwIfErrors(pass);
    const state = await snapshot(cdp, pass.sessionId);
    return state.activeRun === runId && state.sliceDisabled && state.sliceLabel === 'Slicing…'
      && state.exportHref === `/api/runs/${runId}/artifacts/part.step`;
  }, '409 actual slicing status render', timeoutMs);
  const state = await snapshot(cdp, pass.sessionId);
  assert(sliceAttempts === 3 && requestCount(pass, `/api/runs/${runId}`, 'GET') > 1,
    'Rejected slice did not exercise HTTP, network, and 409 refresh paths');
  assert(state.ready && state.measuredBbox === '20.00 × 20.00 × 20.00',
    '409 status refresh invalidated valid geometry/readiness');
  assert(state.exportHref === `/api/runs/${runId}/artifacts/part.step`
    && state.judgeSlicer === 'slicer · not sliced' && state.judgePrintTime === 'slicing…',
    `409 status refresh rendered untruthful slice evidence for ${runId}: ${JSON.stringify(state)}`);
  throwIfErrors(pass);
  console.log('CDP rejected-slice pass: HTTP/network errors preserved valid geometry and Slice; 409 refreshed and subscribed to slicing status');
  await cdp.send('Target.closeTarget', { targetId: pass.targetId });
}

async function newRunInvalidationPass(cdp) {
  const runId = ids.ready;
  const newRunId = 'f'.repeat(32);
  const releaseCreate = deferred();
  let createPaused = false;
  let createReleased = false;
  const pass = await createPass(cdp, {
    url: `${base}/?run=${runId}`,
    intercept: async (event, { errors }, sessionId) => {
      const url = new URL(event.request.url);
      if (url.pathname === '/api/runs' && event.request.method === 'POST' && !createReleased) {
        createReleased = true;
        createPaused = true;
        await releaseCreate.promise;
        await fulfill(cdp, sessionId, event.requestId, {
          run_id: newRunId,
          status: 'queued',
          events_url: `/api/runs/${newRunId}/events`,
        }, 202);
        return true;
      }
      if (url.pathname === `/api/runs/${newRunId}` && event.request.method === 'GET') {
        await fulfill(cdp, sessionId, event.requestId, {
          run_id: newRunId,
          status: 'generating',
          receipt: null,
          last_event_id: 0,
        });
        return true;
      }
      if (url.pathname === `/api/runs/${newRunId}/events`) {
        await fulfill(cdp, sessionId, event.requestId, '', 200, 'text/event-stream');
        return true;
      }
      assert(!errors.length, errors.join('\n'));
      return false;
    },
  });
  await waitForRun(cdp, pass, runId, 'print-ready prior run');
  let state = await snapshot(cdp, pass.sessionId);
  assert(state.sliceLabel === 'Download G-code' && state.exportHref?.endsWith('/part.step'),
    'Prior run was not print-ready with STEP export');

  await evaluate(cdp, pass.sessionId, `document.getElementById('composerInput').value = 'new run while old receipt is visible'`);
  await click(cdp, pass.sessionId, '#sendBtn');
  await waitFor(() => createPaused, 'held new-run creation');
  state = await snapshot(cdp, pass.sessionId);
  assert(!state.ready && state.sliceDisabled && state.sliceLabel === 'Slice',
    'New-run submission retained prior dashboard/Slice readiness');
  assert(!state.exportHref && state.exportDisabled === 'true',
    'New-run submission retained the prior STEP export');
  assert(!state.measuredBbox && !state.judgeSlicer && !state.chat.includes('All checks passed'),
    'New-run submission retained prior measured/slice evidence');
  await evaluate(cdp, pass.sessionId, `document.getElementById('sliceBtn').dispatchEvent(new MouseEvent('click', { bubbles: true }))`);
  await sleep(200);
  assert(requestCount(pass, '/slice', 'POST') === 0 && requestCount(pass, '/part.gcode') === 0,
    'Old print-ready receipt attached Slice/G-code to the pending new run');
  const createRequest = pass.requests.find((request) => request.url === `${base}/api/runs`
    && request.method === 'POST');
  assert(JSON.parse(createRequest.postData).parent_run_id === runId,
    'New run did not preserve the prior run as its parent');

  releaseCreate.resolve();
  await waitFor(() => requestCount(pass, `/api/runs/${newRunId}/events`) > 0,
    'new-run SSE subscription');
  await sleep(300);
  state = await snapshot(cdp, pass.sessionId);
  assert(!state.ready && state.sliceDisabled && !state.exportHref && !state.measuredBbox,
    `Old export/slice/readiness attached to the new run: ${JSON.stringify(state)}`);
  assert(requestCount(pass, '/slice', 'POST') === 0 && requestCount(pass, '/part.gcode') === 0,
    'New-run selection requested an old-run slice or G-code artifact');
  throwIfErrors(pass);
  console.log('CDP transition pass: new-run submission invalidated prior export, Slice, readiness, and measured evidence');
  await cdp.send('Target.closeTarget', { targetId: pass.targetId });
}

async function pendingSelectionPass(cdp) {
  const priorRunId = ids.ready;
  const pendingRunId = 'd'.repeat(32);
  const followupRunId = 'e'.repeat(32);
  const followupContent = 'follow up only the pending run';
  const priorUserMessage = payloads.ready.receipt.metadata.messages
    .find((message) => message.role === 'user')?.content;
  const releaseDetail = deferred();
  let pendingDetailPaused = false;
  let followupCreated = false;
  const pass = await createPass(cdp, {
    url: `${base}/?run=${priorRunId}`,
    intercept: async (event, { errors }, sessionId) => {
      const url = new URL(event.request.url);
      if (url.pathname === '/api/runs' && event.request.method === 'GET') {
        const response = await fetch(`${base}/api/runs?limit=20`);
        const payload = await response.json();
        await fulfill(cdp, sessionId, event.requestId, {
          ...payload,
          runs: [{
            run_id: pendingRunId,
            title: 'Pending receipt-less run',
            status: 'queued',
            execution_ok: null,
            print_ready: null,
            bbox_mm: null,
          }, ...(followupCreated ? [{
            run_id: followupRunId,
            title: followupContent,
            status: 'generating',
            execution_ok: null,
            print_ready: null,
            bbox_mm: null,
          }] : []), ...payload.runs],
        });
        return true;
      }
      if (url.pathname === `/api/runs/${pendingRunId}` && event.request.method === 'GET') {
        pendingDetailPaused = true;
        await releaseDetail.promise;
        await fulfill(cdp, sessionId, event.requestId, {
          run_id: pendingRunId,
          status: 'generating',
          receipt: null,
          last_event_id: 0,
        });
        return true;
      }
      if (url.pathname === `/api/runs/${pendingRunId}/events`) {
        await fulfill(cdp, sessionId, event.requestId, '', 200, 'text/event-stream');
        return true;
      }
      if (url.pathname === '/api/runs' && event.request.method === 'POST') {
        followupCreated = true;
        await fulfill(cdp, sessionId, event.requestId, {
          run_id: followupRunId,
          status: 'queued',
          events_url: `/api/runs/${followupRunId}/events`,
        }, 202);
        return true;
      }
      if (url.pathname === `/api/runs/${followupRunId}` && event.request.method === 'GET') {
        await fulfill(cdp, sessionId, event.requestId, {
          run_id: followupRunId,
          status: 'generating',
          receipt: null,
          last_event_id: 0,
        });
        return true;
      }
      if (url.pathname === `/api/runs/${followupRunId}/events`) {
        await fulfill(cdp, sessionId, event.requestId, '', 200, 'text/event-stream');
        return true;
      }
      assert(!errors.length, errors.join('\n'));
      return false;
    },
  });
  await waitForRun(cdp, pass, priorRunId, 'prior run before pending selection');
  let state = await snapshot(cdp, pass.sessionId);
  assert(state.activeRun === priorRunId && state.activeRuns === 1,
    'Prior run was not the sole highlighted sidebar item');

  await click(cdp, pass.sessionId, `#sessionList .session[data-run-id="${pendingRunId}"]`);
  await waitFor(() => pendingDetailPaused, 'held receipt-less run detail', timeoutMs);
  state = await snapshot(cdp, pass.sessionId);
  assert(state.activeRun === pendingRunId && state.activeRuns === 1,
    `Pending selection did not immediately move the sidebar highlight: ${JSON.stringify(state)}`);
  const priorStillActive = await evaluate(cdp, pass.sessionId,
    `document.querySelector('#sessionList .session[data-run-id="${priorRunId}"]')?.classList.contains('active') === true`);
  assert(!priorStillActive, 'Previous sidebar item retained its active class during pending detail loading');
  assert(!state.chat.includes(priorUserMessage) && !state.chat.includes('Generated part.step'),
    `Pending selection retained the prior transcript while detail was loading: ${JSON.stringify(state.chat)}`);

  releaseDetail.resolve();
  await waitFor(() => requestCount(pass, `/api/runs/${pendingRunId}/events`) > 0,
    'pending receipt-less SSE subscription', timeoutMs);
  await sleep(200);
  state = await snapshot(cdp, pass.sessionId);
  assert(state.activeRun === pendingRunId && state.activeRuns === 1,
    `Pending receipt-less run lost its sidebar highlight: ${JSON.stringify(state)}`);
  assert(!state.ready && state.sliceDisabled && !state.exportHref && !state.measuredBbox,
    'Pending receipt-less selection retained prior run evidence');
  assert(!state.chat.includes(priorUserMessage) && !state.chat.includes('Generated part.step'),
    `Pending receipt-less run retained the prior transcript: ${JSON.stringify(state.chat)}`);

  await evaluate(cdp, pass.sessionId,
    `document.getElementById('composerInput').value = ${JSON.stringify(followupContent)}`);
  await click(cdp, pass.sessionId, '#sendBtn');
  await waitFor(() => requestCount(pass, '/api/runs', 'POST') === 1,
    'receipt-less follow-up POST', timeoutMs);
  const followupRequest = pass.requests.find((request) => request.url === `${base}/api/runs`
    && request.method === 'POST');
  const followupBody = JSON.parse(followupRequest.postData);
  assert(followupBody.parent_run_id === pendingRunId,
    `Receipt-less follow-up did not use the selected run as parent: ${followupRequest.postData}`);
  assert(JSON.stringify(followupBody.messages) === JSON.stringify([{ role: 'user', content: followupContent }]),
    `Receipt-less follow-up contaminated its POST transcript: ${followupRequest.postData}`);
  await waitFor(() => requestCount(pass, `/api/runs/${followupRunId}/events`) > 0,
    'receipt-less follow-up SSE subscription', timeoutMs);
  await sleep(200);
  state = await snapshot(cdp, pass.sessionId);
  assert(state.activeRun === followupRunId && state.chat.includes(followupContent),
    `Receipt-less follow-up did not become active with its own chat: ${JSON.stringify(state)}`);
  assert(!state.chat.includes(priorUserMessage) && !state.chat.includes('Generated part.step'),
    `Receipt-less follow-up rendered the prior transcript: ${JSON.stringify(state.chat)}`);
  throwIfErrors(pass);
  console.log('CDP pending-selection pass: prior chat disappeared and a receipt-less follow-up POST contained only its own user message under the selected parent');
  await cdp.send('Target.closeTarget', { targetId: pass.targetId });
}

async function staleReconnectPass(cdp) {
  const staleRunId = 'a'.repeat(32);
  const selectedRunId = ids.other;
  const releaseStatus = deferred();
  let detailRequests = 0;
  let statusPaused = false;
  const staleTerminal = {
    ...payloads.ready,
    run_id: staleRunId,
    metadata: { ...payloads.ready.receipt.metadata, title: 'Stale reconnect run' },
    receipt: { ...payloads.ready.receipt, run_id: staleRunId },
    last_event_id: 99,
  };
  const pass = await createPass(cdp, {
    url: `${base}/?run=${staleRunId}`,
    intercept: async (event, { errors }, sessionId) => {
      const url = new URL(event.request.url);
      if (url.pathname === `/api/runs/${staleRunId}/events`) {
        await cdp.send('Fetch.failRequest', {
          requestId: event.requestId,
          errorReason: 'ConnectionFailed',
        }, sessionId);
        return true;
      }
      if (url.pathname === `/api/runs/${staleRunId}` && event.request.method === 'GET') {
        detailRequests += 1;
        if (detailRequests === 1) {
          await fulfill(cdp, sessionId, event.requestId, {
            run_id: staleRunId,
            status: 'generating',
            receipt: null,
            last_event_id: 1,
          });
        } else {
          statusPaused = true;
          await releaseStatus.promise;
          await fulfill(cdp, sessionId, event.requestId, staleTerminal);
        }
        return true;
      }
      assert(!errors.length, errors.join('\n'));
      return false;
    },
  });
  await waitFor(() => statusPaused, 'pending stale reconnect-status request', timeoutMs);
  await waitFor(async () => {
    throwIfErrors(pass);
    const state = await snapshot(cdp, pass.sessionId);
    return state?.sessions.includes(selectedRunId);
  }, 'sidebar containing the replacement run');
  await click(cdp, pass.sessionId, `#sessionList .session[data-run-id="${selectedRunId}"]`);
  await waitForRun(cdp, pass, selectedRunId, 'newly selected run');
  releaseStatus.resolve();
  await sleep(700);
  const state = await snapshot(cdp, pass.sessionId);
  assert(state.activeRun === selectedRunId && state.partName === payloads.other.receipt.metadata.title,
    `Stale reconnect status replaced the selected run: ${JSON.stringify(state)}`);
  assert(state.exportHref === `/api/runs/${selectedRunId}/artifacts/part.step`,
    'Stale reconnect status changed the selected STEP export');
  assert(requestCount(pass, `/api/runs/${staleRunId}/artifacts/part.step`) === 0,
    'Stale reconnect status loaded the old run geometry');
  throwIfErrors(pass);
  console.log('CDP reconnect pass: a stale terminal status response could not replace the newly selected run');
  await cdp.send('Target.closeTarget', { targetId: pass.targetId });
}

async function newPartDuringLoadPass(cdp) {
  const runId = ids.ready;
  const releaseLoad = deferred();
  let loadPaused = false;
  const pass = await createPass(cdp, {
    url: `${base}/?run=${runId}`,
    intercept: async (event, { errors }, sessionId) => {
      const url = new URL(event.request.url);
      if (url.pathname === `/api/runs/${runId}` && event.request.method === 'GET' && !loadPaused) {
        loadPaused = true;
        await releaseLoad.promise;
      }
      assert(!errors.length, errors.join('\n'));
      return false;
    },
  });
  await waitFor(() => loadPaused, 'in-flight loadRun request', timeoutMs);
  await click(cdp, pass.sessionId, '.new-part');
  let state = await snapshot(cdp, pass.sessionId);
  assert(!state.ready && state.sliceDisabled && !state.exportHref && !state.measuredBbox,
    'New Part did not immediately invalidate the loading run');
  releaseLoad.resolve();
  await sleep(700);
  state = await snapshot(cdp, pass.sessionId);
  assert(!state.ready && state.sliceDisabled && !state.exportHref && !state.measuredBbox,
    `Superseded loadRun rendered after New Part: ${JSON.stringify(state)}`);
  assert(!state.activeRun && state.measuring === 0 && state.judgeSlicer === '',
    'Superseded loadRun attached run identity or evidence after New Part');
  assert(requestCount(pass, `/api/runs/${runId}/artifacts/part.step`) === 0,
    'Superseded loadRun requested STEP after New Part');
  throwIfErrors(pass);
  console.log('CDP New Part pass: an in-flight load could not render or attach evidence after New Part');
  await cdp.send('Target.closeTarget', { targetId: pass.targetId });
}

async function detailErrorIsolationPass(cdp) {
  const priorRunId = ids.ready;
  const errorRunId = 'b'.repeat(32);
  const priorUserMessage = payloads.ready.receipt.metadata.messages
    .find((message) => message.role === 'user')?.content;
  const pass = await createPass(cdp, {
    url: `${base}/?run=${priorRunId}`,
    intercept: async (event, { errors }, sessionId) => {
      const url = new URL(event.request.url);
      if (url.pathname === '/api/runs' && event.request.method === 'GET') {
        const response = await fetch(`${base}/api/runs?limit=20`);
        const payload = await response.json();
        await fulfill(cdp, sessionId, event.requestId, {
          ...payload,
          runs: [{
            run_id: errorRunId,
            title: 'Detail request failure',
            status: 'generating',
            execution_ok: null,
            print_ready: null,
            bbox_mm: null,
          }, ...payload.runs],
        });
        return true;
      }
      if (url.pathname === `/api/runs/${errorRunId}` && event.request.method === 'GET') {
        await fulfill(cdp, sessionId, event.requestId, { detail: 'held detail failure' }, 503);
        return true;
      }
      assert(!errors.length, errors.join('\n'));
      return false;
    },
  });
  await waitForRun(cdp, pass, priorRunId, 'prior run before detail error');
  await click(cdp, pass.sessionId, `#sessionList .session[data-run-id="${errorRunId}"]`);
  await waitFor(async () => {
    throwIfErrors(pass);
    const state = await snapshot(cdp, pass.sessionId);
    return state.viewerError === 'Run request failed: 503';
  }, 'selected-run detail error', timeoutMs);
  const state = await snapshot(cdp, pass.sessionId);
  assert(!state.chat.includes(priorUserMessage) && !state.chat.includes('Generated part.step'),
    `Detail-error selection retained the prior transcript: ${JSON.stringify(state.chat)}`);
  assert(!state.ready && state.sliceDisabled && !state.exportHref && !state.measuredBbox,
    'Detail-error selection retained prior geometry/readiness');
  throwIfErrors(pass);
  console.log('CDP detail-error pass: a failed selected-run request could not retain the prior transcript');
  await cdp.send('Target.closeTarget', { targetId: pass.targetId });
}

async function receiptlessFailurePass(cdp) {
  const runId = ids.corrupt;
  const priorRunId = ids.ready;
  const priorUserMessage = payloads.ready.receipt.metadata.messages
    .find((message) => message.role === 'user')?.content;
  const pass = await createPass(cdp, {
    url: `${base}/?run=${priorRunId}`,
    intercept: async (event, { errors }, sessionId) => {
      const url = new URL(event.request.url);
      if (url.pathname === '/api/runs' && event.request.method === 'GET') {
        const response = await fetch(`${base}/api/runs?limit=20`);
        const payload = await response.json();
        await fulfill(cdp, sessionId, event.requestId, {
          ...payload,
          runs: [{
            run_id: runId,
            title: 'Corrupt receipt-less run',
            status: 'failed',
            execution_ok: null,
            print_ready: null,
            bbox_mm: null,
          }, ...payload.runs],
        });
        return true;
      }
      assert(!errors.length, errors.join('\n'));
      return false;
    },
  });
  await waitForRun(cdp, pass, priorRunId, 'prior run before receipt-less failure');
  await click(cdp, pass.sessionId, `#sessionList .session[data-run-id="${runId}"]`);
  await waitFor(async () => {
    throwIfErrors(pass);
    const state = await snapshot(cdp, pass.sessionId);
    return state?.mode === 'live' && state.status === 'run failed' && state.judgeMessage === 'corrupt receipt';
  }, 'receipt-less corrupt run failure', timeoutMs);
  const state = await snapshot(cdp, pass.sessionId);
  assert(state.measuring === 0 && state.chat.includes('corrupt receipt'),
    'Receipt-less failure left measuring UI or omitted its failure message');
  assert(!state.ready && state.sliceDisabled && state.sliceLabel === 'Slice',
    'Receipt-less failure enabled dashboard or Slice readiness');
  assert(!state.exportHref && state.exportDisabled === 'true' && !state.measuredBbox,
    'Receipt-less failure retained STEP export or measured evidence');
  assert(!state.judgeSlicer && !state.chat.includes('Generated part.step')
    && !state.chat.includes(priorUserMessage),
    'Receipt-less failure retained or fabricated prior transcript/slice success');
  assert(requestCount(pass, `/api/runs/${runId}/artifacts/part.step`) === 0,
    'Receipt-less failure requested STEP geometry');
  throwIfErrors(pass);
  console.log('CDP failure pass: selecting a receipt-less corrupt run removed the prior transcript and kept export/Slice/readiness disabled');
  await cdp.send('Target.closeTarget', { targetId: pass.targetId });
}

async function runAll() {
  const cdp = await CdpClient.connect(await devToolsEndpoint());
  await unmockedSubmissionPass(cdp);
  await unmockedModelFailurePass(cdp);
  await initialSliceFinalityPass(cdp);
  await sliceThroughSsePass(cdp);
  await readyResliceEvidencePass(cdp);
  await rejectedSlicePass(cdp);
  await newRunInvalidationPass(cdp);
  await pendingSelectionPass(cdp);
  await staleReconnectPass(cdp);
  await newPartDuringLoadPass(cdp);
  await detailErrorIsolationPass(cdp);
  await receiptlessFailurePass(cdp);
  await modelSettingsPass(cdp);
  cdp.socket.close();
}

runAll().catch((error) => {
  console.error(error.stack || error);
  process.exit(1);
});
NODE
then
  cat "${TMP}/api.log" "${TMP}/chromium.log" >&2 || true
  exit 1
fi

if rg -q 'Uncaught (TypeError|ReferenceError|SyntaxError)|Uncaught Error:' "${TMP}/chromium.log"; then
  rg 'Uncaught (TypeError|ReferenceError|SyntaxError)|Uncaught Error:' "${TMP}/chromium.log" >&2
  exit 1
fi

printf '%s\n' 'live dashboard smoke passed (unmocked POST/SSE success and model failure, initial-slice finality, cursor-aware slicing, stale-sidebar truthfulness, rejected-slice recovery, transcript isolation, and stale-load guards)'
