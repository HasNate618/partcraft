import { createCadViewer } from '/prototypes/cad-viewer/viewer.js';

const $ = (id) => document.getElementById(id);
const SAMPLE_BASE = '/prototypes/cad-viewer/samples/';
const state = {
  viewer: null,
  receipt: null,
  gridVisible: true,
  factsVisible: true,
  mockSliced: false,
  loadGeneration: 0,
  lastError: '',
  disposed: false,
};

function formatNumber(value, digits = 2) {
  return Number.isFinite(value)
    ? value.toLocaleString(undefined, { minimumFractionDigits: digits, maximumFractionDigits: digits })
    : '—';
}

function bboxText(measurement) {
  const box = measurement?.bbox_mm;
  if (!box) return '— × — × —';
  return `${formatNumber(box.x)} × ${formatNumber(box.y)} × ${formatNumber(box.z)}`;
}

function formatDuration(seconds) {
  if (!Number.isFinite(seconds)) return 'not sliced';
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return `${minutes} min`;
  const hours = Math.floor(minutes / 60);
  return `${hours} h ${minutes % 60} min`;
}

function receiptEvidence(receipt) {
  const execution = receipt?.execution;
  const measurement = execution?.measurement;
  const dfam = execution?.dfam ?? receipt?.print_verdict?.dfam;
  const verdict = receipt?.print_verdict;
  const kernelValid = execution?.ok === true
    && measurement?.valid === true
    && measurement?.watertight === true
    && Number.isFinite(measurement?.solid_count)
    && measurement.solid_count > 0;
  const dfamValid = dfam?.dfam_pass === true
    && dfam?.fits_bed === true
    && (dfam.hard_warnings?.length ?? 0) === 0;
  const sliced = verdict?.slicer?.returncode === 0
    && Number.isFinite(verdict?.print_time_seconds)
    && Boolean(verdict?.slicer?.stl_sha256)
    && Boolean(verdict?.slicer?.gcode_sha256);
  const printValid = verdict?.print_ready === true && sliced;

  if (execution?.ok !== true) return { label: 'Execution failed', tone: 'fail', kernelValid, sliced, printValid };
  if (!kernelValid) return { label: 'Measurement failed', tone: 'fail', kernelValid, sliced, printValid };
  if (!dfamValid) return { label: 'DfAM checks failed', tone: 'fail', kernelValid, sliced, printValid };
  if (!verdict) return { label: 'Solid valid · not sliced', tone: 'pending', kernelValid, sliced, printValid };
  if (printValid) return { label: 'All checks passed', tone: 'pass', kernelValid, sliced, printValid };
  return { label: 'Print checks failed', tone: 'fail', kernelValid, sliced, printValid };
}

function setDashboardReady(ready) {
  if (ready) document.body.dataset.dashboardReady = 'true';
  else delete document.body.dataset.dashboardReady;
  window.__dashboardReady = Boolean(ready);
}

function assertCurrentLoad(generation) {
  if (state.disposed || generation !== state.loadGeneration) {
    throw new DOMException('The dashboard load was superseded or disposed.', 'AbortError');
  }
}

function renderSidebar(receipt) {
  const list = $('sessionList');
  list.replaceChildren();
  if (receipt) {
    const title = receipt.metadata?.title || 'Mounting plate';
    const evidence = receiptEvidence(receipt);
    const item = document.createElement('div');
    item.className = 'session active';
    item.innerHTML = `
      <div class="name"></div>
      <div class="sub"><span class="dot"></span><span></span></div>
    `;
    item.querySelector('.name').textContent = title;
    item.querySelector('.dot').classList.add(evidence.kernelValid ? 'ok' : 'bad');
    item.querySelector('.sub span:last-child').textContent = evidence.kernelValid
      ? 'valid solid · measured'
      : 'geometry loaded · checks failed';
    list.append(item);
  }
  $('sessionCount').textContent = String(list.children.length);
}

function renderJudgeReceipt(receipt, evidence) {
  const message = $('judgeMessage');
  message.textContent = 'Generated part.step. Geometry and judge evidence are measured locally.';

  const details = document.createElement('details');
  details.className = 'receipt';
  details.innerHTML = `
    <summary>
      <svg class="icon" viewBox="0 0 24 24"><path d="M6 3h9l4 4v14H6zM14 3v5h5M9 12h7M9 16h5"/></svg>
      Judge receipt
      <span class="receipt-summary"><span id="judgeKernelStatus"></span><span id="judgeSlicerStatus"></span></span>
      <svg class="icon chevron" viewBox="0 0 24 24"><path d="m7 10 5 5 5-5"/></svg>
    </summary>
    <div class="receipt-code"></div>
  `;
  const kernelStatus = details.querySelector('#judgeKernelStatus');
  const slicerStatus = details.querySelector('#judgeSlicerStatus');
  kernelStatus.textContent = evidence.kernelValid ? 'kernel ✓' : 'kernel ✕';
  slicerStatus.textContent = evidence.printValid
    ? 'slicer ✓'
    : evidence.sliced ? 'slicer ✕' : 'slicer · not sliced';
  kernelStatus.classList.toggle('pass', evidence.kernelValid);
  slicerStatus.classList.toggle('pass', evidence.printValid);

  const measurement = receipt.execution?.measurement;
  const volume = formatNumber(measurement?.volume_mm3 / 1000);
  const duration = formatDuration(receipt.print_verdict?.print_time_seconds);
  const code = details.querySelector('.receipt-code');
  code.innerHTML = `
    <div><span class="k">{</span></div>
    <div>&nbsp; <span class="k">"artifact":</span> <span class="v">part.step</span>,</div>
    <div>&nbsp; <span class="k">"kernel":</span> { <span class="k">"valid_solid":</span> <span class="v">${evidence.kernelValid}</span>, <span class="k">"volume_cm3":</span> <span class="v" id="judgeVolume">${volume} cm³</span> },</div>
    <div>&nbsp; <span class="k">"slicer":</span> { <span class="k">"printable":</span> <span class="v">${evidence.printValid}</span>, <span class="k">"est_time_min":</span> <span class="v" id="judgePrintTime">${duration}</span> }</div>
    <div><span class="k">}</span></div>
  `;
  $('judgeReceipt').replaceChildren(details);
}

function renderReceipt(receipt) {
  state.receipt = receipt;
  const measurement = receipt.execution?.measurement;
  const evidence = receiptEvidence(receipt);
  const title = receipt.metadata?.title || 'Untitled part';
  const box = bboxText(measurement);

  $('partName').textContent = title;
  $('partMeta').textContent = 'part.step · measured geometry';
  $('revPill').textContent = 'rev 1';
  $('viewportStatus').textContent = evidence.kernelValid ? 'measured solid' : 'geometry loaded · checks failed';
  $('viewportStatus').parentElement.dataset.tone = evidence.kernelValid ? 'pass' : 'fail';
  $('partChecks').replaceChildren();
  const dot = document.createElement('span');
  dot.className = 'dot';
  $('partChecks').append(dot, document.createTextNode(evidence.label));
  $('partChecks').dataset.tone = evidence.tone;

  $('factSolid').textContent = `solid ${formatNumber(measurement?.solid_count, 0)}`;
  $('factFaces').textContent = `faces ${formatNumber(measurement?.face_count, 0)}`;
  $('factHoles').textContent = `holes ${formatNumber(measurement?.hole_count, 0)}`;
  $('factBbox').textContent = `${box} mm`;
  $('factVolume').textContent = `volume ${formatNumber(measurement?.volume_mm3)} mm³`;
  $('geometryFacts').dataset.measuredBbox = box;
  $('viewportBbox').textContent = `${box} mm`;
  $('viewportVolume').textContent = `${formatNumber(measurement?.volume_mm3 / 1000)} cm³`;
  $('viewportPrintTime').textContent = formatDuration(receipt.print_verdict?.print_time_seconds);

  $('exportStepBtn').href = `${SAMPLE_BASE}part.step`;
  renderSidebar(receipt);
  renderJudgeReceipt(receipt, evidence);
}

function clearEvidence() {
  state.receipt = null;
  $('partName').textContent = 'Mounting plate';
  $('partMeta').textContent = 'part.step · awaiting evidence';
  $('partChecks').replaceChildren();
  const dot = document.createElement('span');
  dot.className = 'dot';
  $('partChecks').append(dot, document.createTextNode('Waiting for checks'));
  $('partChecks').dataset.tone = 'pending';
  $('viewportStatus').textContent = 'waiting for geometry…';
  $('viewportStatus').parentElement.dataset.tone = 'pending';
  for (const id of ['factSolid', 'factFaces', 'factHoles', 'factBbox', 'factVolume']) {
    $(id).textContent = `${id.slice(4).toLowerCase()} —`;
  }
  $('factBbox').textContent = '— × — × — mm';
  $('factVolume').textContent = 'volume —';
  delete $('geometryFacts').dataset.measuredBbox;
  $('viewportBbox').textContent = '— × — × — mm';
  $('viewportVolume').textContent = '—';
  $('viewportPrintTime').textContent = 'not sliced';
  $('judgeMessage').textContent = 'Waiting for measured geometry and judge evidence…';
  $('judgeReceipt').replaceChildren();
  renderSidebar(null);
}

function clearViewerError() {
  state.lastError = '';
  $('viewerError').textContent = '';
  $('viewerError').classList.remove('visible');
}

async function loadSample() {
  const generation = ++state.loadGeneration;
  clearEvidence();
  clearViewerError();
  setDashboardReady(false);
  $('viewportStatus').textContent = 'loading STEP…';
  try {
    const response = await fetch(`${SAMPLE_BASE}receipt.json`);
    assertCurrentLoad(generation);
    if (!response.ok) throw new Error(`Receipt request failed: ${response.status}`);
    const receipt = await response.json();
    assertCurrentLoad(generation);
    if (!state.viewer) throw new Error('The CAD viewer is unavailable.');
    await state.viewer.loadStep(`${SAMPLE_BASE}part.step`);
    assertCurrentLoad(generation);
    renderReceipt(receipt);
    clearViewerError();
    setDashboardReady(true);
    return true;
  } catch (error) {
    if (state.disposed || error?.name === 'AbortError' || generation !== state.loadGeneration) return null;
    setDashboardReady(false);
    showViewerError(error?.message || 'The sample could not be loaded.');
    return false;
  }
}

function showViewerError(message) {
  state.lastError = message;
  $('viewerError').textContent = message;
  $('viewerError').classList.add('visible');
  $('viewportStatus').textContent = 'viewer error';
  $('viewportStatus').parentElement.dataset.tone = 'fail';
  setDashboardReady(false);
}

function disableViewerControls() {
  document.querySelectorAll('[data-view-mode], [data-viewer-action], #sliceBtn, #sendBtn, #composerInput')
    .forEach((control) => {
      control.disabled = true;
      control.setAttribute('aria-disabled', 'true');
    });
  $('exportStepBtn').removeAttribute('href');
  $('exportStepBtn').setAttribute('aria-disabled', 'true');
}

function setupViewerControls() {
  document.querySelectorAll('[data-view-mode]').forEach((button) => {
    button.addEventListener('click', () => {
      if (!state.viewer) return;
      state.viewer.setMode(button.dataset.viewMode);
      document.querySelectorAll('[data-view-mode]').forEach((item) => {
        item.classList.toggle('active', item === button);
      });
    });
  });

  document.querySelectorAll('[data-viewer-action]').forEach((button) => {
    button.addEventListener('click', () => {
      if (!state.viewer) return;
      const action = button.dataset.viewerAction;
      if (action === 'zoom-in') state.viewer.zoom(0.82);
      if (action === 'zoom-out') state.viewer.zoom(1.22);
      if (action === 'fit') state.viewer.fit();
      if (action === 'grid') {
        state.gridVisible = !state.gridVisible;
        state.viewer.setGridVisible(state.gridVisible);
        button.classList.toggle('active', state.gridVisible);
      }
      if (action === 'dimensions') {
        state.factsVisible = !state.factsVisible;
        $('geometryFacts').hidden = !state.factsVisible;
        button.classList.toggle('active', state.factsVisible);
      }
      if (action === 'measure') {
        state.factsVisible = true;
        $('geometryFacts').hidden = false;
        document.querySelector('[data-viewer-action="dimensions"]').classList.add('active');
      }
    });
  });

  window.addEventListener('keydown', (event) => {
    if (!state.viewer || event.target instanceof HTMLInputElement || event.target instanceof HTMLTextAreaElement) return;
    if (event.key.toLowerCase() === 'f') state.viewer.fit();
    if (event.key.toLowerCase() === 'g') document.querySelector('[data-viewer-action="grid"]').click();
  });
}

function appendMessage(role, content) {
  const message = document.createElement('div');
  message.className = `message ${role}`;
  const body = document.createElement('div');
  body.className = 'message-body';
  const who = document.createElement('div');
  who.className = 'who';
  who.textContent = role === 'user' ? 'You' : 'stark';
  const bubble = document.createElement('div');
  bubble.className = 'bubble';
  bubble.textContent = content;
  body.append(who, bubble);
  message.append(body);
  $('chatScroll').append(message);
  $('chatScroll').scrollTop = $('chatScroll').scrollHeight;
  return message;
}

function appendMeasuring() {
  const message = document.createElement('div');
  message.className = 'message stark';
  message.innerHTML = `
    <div class="message-body">
      <div class="who">stark</div>
      <div class="bubble">
        <div class="measuring">
          <svg width="96" height="13" viewBox="0 0 96 13">
            <line x1="6" y1="3" x2="6" y2="10" stroke="#626974" stroke-width="1"/>
            <line x1="90" y1="3" x2="90" y2="10" stroke="#626974" stroke-width="1"/>
            <line class="dim-line" x1="6" y1="6.5" x2="90" y2="6.5" stroke="#C8A54A" stroke-width="1"/>
          </svg>
          <span class="t">measuring the revision…</span>
        </div>
      </div>
    </div>
  `;
  $('chatScroll').append(message);
  $('chatScroll').scrollTop = $('chatScroll').scrollHeight;
  return message;
}

function setupMockChat() {
  const send = async () => {
    if (state.disposed || !state.viewer) return;
    const input = $('composerInput');
    const content = input.value.trim();
    if (!content) return;
    input.value = '';
    appendMessage('user', content);
    const measuring = appendMeasuring();
    await new Promise((resolve) => setTimeout(resolve, 900));
    if (state.disposed) return;
    measuring.remove();
    const loaded = await loadSample();
    if (loaded === null) return;
    appendMessage('stark', loaded
      ? 'Generated part.step. Geometry and judge evidence are measured locally.'
      : `Generation failed: ${state.lastError || 'the STEP model could not be loaded.'}`);
  };

  $('sendBtn').addEventListener('click', send);
  $('composerInput').addEventListener('keydown', (event) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      send();
    }
  });
}

function downloadGcode() {
  const link = document.createElement('a');
  link.href = `${SAMPLE_BASE}part.gcode`;
  link.download = 'part.gcode';
  link.click();
}

function setupActions() {
  $('sliceBtn').addEventListener('click', async () => {
    if (state.mockSliced) {
      downloadGcode();
      return;
    }
    $('sliceBtn').disabled = true;
    $('sliceBtn').querySelector('span').textContent = 'Slicing…';
    await new Promise((resolve) => setTimeout(resolve, 900));
    if (state.disposed) return;
    state.mockSliced = true;
    $('sliceBtn').disabled = false;
    $('sliceBtn').querySelector('span').textContent = 'Download G-code';
  });

  document.querySelector('.new-part').addEventListener('click', () => {
    $('chatScroll').replaceChildren();
    $('composerInput').value = '';
    $('composerInput').focus();
  });
}

export function disposeDashboard() {
  state.disposed = true;
  state.loadGeneration += 1;
  state.viewer?.dispose();
  state.viewer = null;
  setDashboardReady(false);
}

export async function initDashboard() {
  if (state.disposed) return false;
  clearEvidence();
  clearViewerError();
  setDashboardReady(false);
  try {
    state.viewer = createCadViewer($('cadViewport'));
    setupViewerControls();
    setupMockChat();
    setupActions();
    window.addEventListener('pagehide', (event) => {
      if (!event.persisted) disposeDashboard();
    });
    return await loadSample();
  } catch (error) {
    state.loadGeneration += 1;
    state.viewer?.dispose();
    state.viewer = null;
    showViewerError(error?.message || 'The CAD viewer could not be initialized.');
    disableViewerControls();
    return false;
  }
}
