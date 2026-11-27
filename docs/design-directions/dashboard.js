import { createCadViewer } from '/prototypes/cad-viewer/viewer.js';

const $ = (id) => document.getElementById(id);
const SAMPLE_BASE = '/prototypes/cad-viewer/samples/';
const state = {
  viewer: null,
  receipt: null,
  mode: 'mock',
  gridVisible: true,
  factsVisible: true,
  mockSliced: false,
  loadGeneration: 0,
  geometryGeneration: null,
  lastError: '',
  disposed: false,
  activeRunId: null,
  eventSource: null,
  messages: [],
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

function artifactUrl(runId, name) {
  return state.mode === 'live'
    ? `/api/runs/${runId}/artifacts/${name}`
    : `${SAMPLE_BASE}${name}`;
}

function isRecord(value) {
  return Boolean(value) && typeof value === 'object' && !Array.isArray(value);
}

function requireRecord(value, label) {
  if (!isRecord(value)) throw new Error(`Invalid receipt: ${label} must be an object.`);
  return value;
}

function requireBoolean(value, label) {
  if (typeof value !== 'boolean') throw new Error(`Invalid receipt: ${label} must be a boolean.`);
  return value;
}

function requireFinite(value, label, { positive = false, signed = false } = {}) {
  if (!Number.isFinite(value) || (!signed && !positive && value < 0) || (positive && value <= 0)) {
    const expectation = signed ? 'finite' : positive ? 'finite positive' : 'finite non-negative';
    throw new Error(`Invalid receipt: ${label} must be a ${expectation} number.`);
  }
  return value;
}

function requireVector(value, label, { positive = false, signed = false } = {}) {
  if (!Array.isArray(value) || value.length !== 3) {
    throw new Error(`Invalid receipt: ${label} must contain three numbers.`);
  }
  value.forEach((entry) => requireFinite(entry, label, { positive, signed }));
  return value;
}

function requireWarnings(value, label) {
  if (!Array.isArray(value) || value.some((warning) => typeof warning !== 'string')) {
    throw new Error(`Invalid receipt: ${label} must be an array of strings.`);
  }
  return value;
}

function validateDfam(dfam, label) {
  requireRecord(dfam, label);
  if (typeof dfam.profile !== 'string' || !dfam.profile.trim()) {
    throw new Error(`Invalid receipt: ${label}.profile must be a non-empty string.`);
  }
  const bbox = requireVector(dfam.bbox_mm, `${label}.bbox_mm`, { positive: true });
  const bed = requireVector(dfam.bed_mm, `${label}.bed_mm`, { positive: true });
  const fitsBed = requireBoolean(dfam.fits_bed, `${label}.fits_bed`);
  const passed = requireBoolean(dfam.dfam_pass, `${label}.dfam_pass`);
  const warnings = requireWarnings(dfam.hard_warnings, `${label}.hard_warnings`);
  requireFinite(dfam.minimum_wall_threshold_mm, `${label}.minimum_wall_threshold_mm`, { positive: true });
  requireFinite(dfam.minimum_hole_threshold_mm, `${label}.minimum_hole_threshold_mm`, { positive: true });
  for (const field of ['min_wall_mm', 'min_hole_diameter_mm']) {
    if (dfam[field] != null) requireFinite(dfam[field], `${label}.${field}`);
  }
  if (passed !== (warnings.length === 0)) {
    throw new Error(`Invalid receipt: ${label}.dfam_pass conflicts with its warnings.`);
  }
  if (fitsBed !== bbox.every((extent, axis) => extent <= bed[axis] + 1e-6)) {
    throw new Error(`Invalid receipt: ${label}.fits_bed conflicts with its bounds.`);
  }
  return dfam;
}

function validatePrintVerdict(verdict, dfam) {
  if (verdict == null) return;
  requireRecord(verdict, 'print_verdict');
  const printReady = requireBoolean(verdict.print_ready, 'print_verdict.print_ready');
  const warnings = requireWarnings(verdict.hard_warnings, 'print_verdict.hard_warnings');
  validateDfam(verdict.dfam, 'print_verdict.dfam');
  if (!isRecord(verdict.metrics)) {
    throw new Error('Invalid receipt: print_verdict.metrics must be an object.');
  }
  if (!Number.isInteger(verdict.gcode_bytes) || verdict.gcode_bytes < 0) {
    throw new Error('Invalid receipt: print_verdict.gcode_bytes must be a non-negative integer.');
  }
  if (verdict.print_time_seconds != null) {
    requireFinite(verdict.print_time_seconds, 'print_verdict.print_time_seconds');
  }
  for (const field of ['filament_volume_mm3', 'support_overhead']) {
    if (verdict[field] != null) requireFinite(verdict[field], `print_verdict.${field}`);
  }

  const slicer = requireRecord(verdict.slicer, 'print_verdict.slicer');
  if (!Number.isInteger(slicer.returncode)) {
    throw new Error('Invalid receipt: print_verdict.slicer.returncode must be an integer.');
  }
  for (const field of ['version', 'stdout', 'stderr']) {
    if (typeof slicer[field] !== 'string') {
      throw new Error(`Invalid receipt: print_verdict.slicer.${field} must be a string.`);
    }
  }
  for (const field of ['profile_sha256', 'stl_sha256', 'gcode_sha256']) {
    const hash = slicer[field];
    if (hash != null && (typeof hash !== 'string' || !/^[0-9a-f]{64}$/.test(hash))) {
      throw new Error(`Invalid receipt: print_verdict.slicer.${field} must be a SHA-256 hash or null.`);
    }
  }
  if (verdict.gcode_bytes > 0 && !slicer.gcode_sha256) {
    throw new Error('Invalid receipt: non-empty G-code requires a G-code SHA-256 hash.');
  }
  if (printReady && (
    !dfam.dfam_pass || !dfam.fits_bed || warnings.length > 0
    || !verdict.dfam.dfam_pass || !verdict.dfam.fits_bed || verdict.dfam.hard_warnings.length > 0
    || slicer.returncode !== 0 || verdict.gcode_bytes === 0
    || !slicer.stl_sha256 || !slicer.gcode_sha256
    || !Number.isFinite(verdict.print_time_seconds)
  )) {
    throw new Error('Invalid receipt: print_ready conflicts with the print evidence.');
  }
}

function validateReceipt(receipt) {
  requireRecord(receipt, 'root');
  if (receipt.schema_version !== 3) {
    throw new Error('Invalid receipt: schema_version must be 3.');
  }
  const execution = requireRecord(receipt.execution, 'execution');
  if (execution.ok !== true) {
    throw new Error('Invalid receipt: execution was not successful.');
  }
  if (typeof execution.step_path !== 'string' || !execution.step_path.trim()) {
    throw new Error('Invalid receipt: execution.step_path must be a non-empty string.');
  }
  const measurement = requireRecord(execution.measurement, 'execution.measurement');
  if (measurement.valid !== true || measurement.watertight !== true || measurement.solid_count !== 1) {
    throw new Error('Invalid receipt: execution must contain one valid watertight solid.');
  }
  if (measurement.units !== 'mm') {
    throw new Error('Invalid receipt: measurement units must be millimetres.');
  }
  requireFinite(measurement.volume_mm3, 'execution.measurement.volume_mm3', { positive: true });
  requireFinite(measurement.area_mm2, 'execution.measurement.area_mm2', { positive: true });
  for (const field of ['face_count', 'hole_count', 'cylinder_count']) {
    if (!Number.isInteger(measurement[field]) || measurement[field] < 0) {
      throw new Error(`Invalid receipt: execution.measurement.${field} must be a non-negative integer.`);
    }
  }
  const bbox = requireRecord(measurement.bbox_mm, 'execution.measurement.bbox_mm');
  const dimensions = ['x', 'y', 'z'].map((axis) =>
    requireFinite(bbox[axis], `execution.measurement.bbox_mm.${axis}`, { positive: true }));
  const min = requireVector(bbox.min, 'execution.measurement.bbox_mm.min', { signed: true });
  const max = requireVector(bbox.max, 'execution.measurement.bbox_mm.max', { signed: true });
  dimensions.forEach((extent, axis) => {
    if (Math.abs((max[axis] - min[axis]) - extent) > Math.max(1e-6, extent * 1e-6)) {
      throw new Error('Invalid receipt: bounding-box dimensions conflict with its limits.');
    }
  });
  if (receipt.metadata != null) {
    requireRecord(receipt.metadata, 'metadata');
    if (receipt.metadata.title != null && typeof receipt.metadata.title !== 'string') {
      throw new Error('Invalid receipt: metadata.title must be a string.');
    }
  }
  const dfam = validateDfam(execution.dfam, 'execution.dfam');
  if (!Object.hasOwn(receipt, 'print_verdict')) {
    throw new Error('Invalid receipt: print_verdict is required.');
  }
  validatePrintVerdict(receipt.print_verdict, dfam);
  return receipt;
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

function mockRunSummary(receipt) {
  return {
    run_id: receipt.run_id,
    title: receipt.metadata?.title || 'Mounting plate',
    execution_ok: receipt.execution?.ok === true,
    print_ready: receipt.print_verdict?.print_ready === true,
    status: receipt.execution?.ok === true ? 'completed' : 'failed',
  };
}

function renderSidebar(runs) {
  const list = $('sessionList');
  list.replaceChildren();
  for (const run of runs) {
    const item = document.createElement('div');
    item.className = `session${run.run_id === state.activeRunId ? ' active' : ''}`;
    item.dataset.runId = run.run_id;
    const ok = run.execution_ok === true;
    item.innerHTML = `
      <div class="name"></div>
      <div class="sub"><span class="dot"></span><span></span></div>
    `;
    item.querySelector('.name').textContent = run.title || 'Untitled part';
    item.querySelector('.dot').classList.add(ok ? 'ok' : 'bad');
    item.querySelector('.sub span:last-child').textContent = ok
      ? `valid solid${run.print_ready ? ' · print ready' : ''}`
      : run.status && run.status !== 'failed' ? run.status : 'run failed';
    item.addEventListener('click', () => selectRun(run.run_id));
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

function renderRunFailure(receipt) {
  state.receipt = receipt;
  state.messages = [...(receipt.metadata?.messages || [])];
  const title = receipt.metadata?.title || 'Untitled part';
  const error = receipt.execution?.error;
  $('partName').textContent = title;
  $('partMeta').textContent = 'run failed · no renderable geometry';
  $('revPill').textContent = 'rev —';
  $('viewportStatus').textContent = 'run failed';
  $('viewportStatus').parentElement.dataset.tone = 'fail';
  $('partChecks').replaceChildren();
  const dot = document.createElement('span');
  dot.className = 'dot';
  $('partChecks').dataset.tone = 'fail';
  $('partChecks').append(dot, document.createTextNode(error?.code || 'Run failed'));
  $('judgeMessage').textContent = error?.message || 'The run did not produce a valid solid.';
  $('judgeReceipt').replaceChildren();
  $('exportStepBtn').removeAttribute('href');
  $('exportStepBtn').setAttribute('aria-disabled', 'true');
  setSliceReady(false);
  setDashboardReady(false);
}

function renderChat(receipt) {
  $('chatScroll').replaceChildren();
  const messages = receipt.metadata?.messages || [];
  for (const message of messages) appendMessage(message.role, message.content);
  if (receipt.execution?.ok === true) {
    appendMessage('stark', 'Generated part.step. Geometry and judge evidence are measured locally.');
  } else {
    const error = receipt.execution?.error;
    appendMessage('stark', `${error?.code || 'run_failed'}: ${error?.message || 'Generation failed'}`);
  }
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

  state.messages = [...(receipt.metadata?.messages || [])];
  $('exportStepBtn').href = artifactUrl(receipt.run_id, 'part.step');
  renderJudgeReceipt(receipt, evidence);
}

function clearEvidence() {
  state.receipt = null;
  state.geometryGeneration = null;
  state.mockSliced = false;
  setSliceReady(false);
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
  renderSidebar([]);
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
    validateReceipt(receipt);
    if (!state.viewer) throw new Error('The CAD viewer is unavailable.');
    await state.viewer.loadStep(`${SAMPLE_BASE}part.step`);
    assertCurrentLoad(generation);
    renderReceipt(receipt);
    renderSidebar([mockRunSummary(receipt)]);
    clearViewerError();
    state.geometryGeneration = generation;
    setSliceReady(true);
    setDashboardReady(true);
    return true;
  } catch (error) {
    if (state.disposed || error?.name === 'AbortError' || generation !== state.loadGeneration) return null;
    setDashboardReady(false);
    showViewerError(error?.message || 'The sample could not be loaded.');
    return false;
  }
}

async function loadRecentRuns() {
  const response = await fetch('/api/runs?limit=20');
  if (!response.ok) return;
  const payload = await response.json();
  if (!Array.isArray(payload.runs)) return;
  renderSidebar(payload.runs);
}

async function selectRun(runId) {
  if (state.mode === 'live') await loadRun(runId);
}

function closeEventSource() {
  if (state.eventSource) {
    state.eventSource.close();
    state.eventSource = null;
  }
}

function subscribeToRun(runId) {
  closeEventSource();
  state.activeRunId = runId;
  const source = new EventSource(`/api/runs/${runId}/events`);
  state.eventSource = source;
  source.addEventListener('stage', (event) => {
    let payload;
    try {
      payload = JSON.parse(event.data);
    } catch {
      return;
    }
    $('viewportStatus').textContent = payload.message;
    const measuringText = $('chatScroll').querySelector('.measuring .t');
    if (measuringText) measuringText.textContent = payload.message;
    if (payload.stage === 'completed') {
      closeEventSource();
      loadRun(runId).catch(() => {});
    }
    if (payload.stage === 'failed') {
      closeEventSource();
      loadRun(runId, payload.message).catch(() => {});
    }
  });
  source.onerror = () => {
    $('viewportStatus').textContent = 'reconnecting…';
    fetch(`/api/runs/${runId}`)
      .then((response) => response.ok ? response.json() : null)
      .then((payload) => {
        if (payload?.status === 'completed' || payload?.status === 'failed') {
          closeEventSource();
          loadRun(runId).catch(() => {});
        }
      })
      .catch(() => {});
  };
}

async function createRun() {
  const response = await fetch('/api/runs', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      messages: state.messages,
      parent_run_id: state.activeRunId,
      slice: false,
    }),
  });
  if (!response.ok) throw new Error(`Run creation failed: ${response.status}`);
  const payload = await response.json();
  state.activeRunId = payload.run_id;
  subscribeToRun(payload.run_id);
  return payload.run_id;
}

async function loadRun(runId, eventError = '') {
  closeEventSource();
  state.activeRunId = runId;
  const generation = ++state.loadGeneration;
  clearEvidence();
  clearViewerError();
  setDashboardReady(false);
  $('viewportStatus').textContent = 'loading run…';
  try {
    const response = await fetch(`/api/runs/${runId}`);
    assertCurrentLoad(generation);
    if (!response.ok) throw new Error(`Run request failed: ${response.status}`);
    const payload = await response.json();
    assertCurrentLoad(generation);
    if (!payload.receipt) {
      $('viewportStatus').textContent = payload.status || 'run active';
      if (['queued', 'generating', 'executing', 'retrying', 'slicing'].includes(payload.status)) {
        subscribeToRun(runId);
      }
      return null;
    }

    const receipt = payload.receipt;
    if (receipt.execution?.ok !== true) {
      renderRunFailure(receipt);
      renderChat(receipt);
      if (eventError) appendMessage('stark', eventError);
      await loadRecentRuns();
      return false;
    }

    validateReceipt(receipt);
    if (!state.viewer) throw new Error('The CAD viewer is unavailable.');
    await state.viewer.loadStep(artifactUrl(runId, 'part.step'));
    assertCurrentLoad(generation);
    renderReceipt(receipt);
    renderChat(receipt);
    if (eventError) appendMessage('stark', eventError);
    clearViewerError();
    state.geometryGeneration = generation;
    setSliceReady(true);
    setDashboardReady(true);
    await loadRecentRuns();
    return true;
  } catch (error) {
    if (state.disposed || error?.name === 'AbortError' || generation !== state.loadGeneration) return null;
    setDashboardReady(false);
    showViewerError(error?.message || 'The run could not be loaded.');
    return false;
  }
}

function showViewerError(message) {
  state.lastError = message;
  state.geometryGeneration = null;
  setSliceReady(false);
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

function setupChat() {
  const send = async () => {
    if (state.disposed || !state.viewer) return;
    const input = $('composerInput');
    const content = input.value.trim();
    if (!content) return;
    input.value = '';
    appendMessage('user', content);
    const measuring = appendMeasuring();
    try {
      if (state.mode === 'live') {
        state.messages.push({ role: 'user', content });
        await createRun();
      } else {
        await new Promise((resolve) => setTimeout(resolve, 900));
        if (state.disposed) return;
        measuring.remove();
        const loaded = await loadSample();
        if (loaded === null) return;
        appendMessage('stark', loaded
          ? 'Generated part.step. Geometry and judge evidence are measured locally.'
          : `Generation failed: ${state.lastError || 'the STEP model could not be loaded.'}`);
      }
    } catch (error) {
      measuring.remove();
      showViewerError(error.message);
    }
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
  const href = state.mode === 'live' && state.activeRunId
    ? artifactUrl(state.activeRunId, 'part.gcode')
    : `${SAMPLE_BASE}part.gcode`;
  const link = document.createElement('a');
  link.href = href;
  link.download = 'part.gcode';
  link.click();
}

function setSliceReady(ready) {
  const button = $('sliceBtn');
  button.disabled = !ready;
  button.setAttribute('aria-disabled', String(!ready));
  if (!ready) button.querySelector('span').textContent = 'Slice';
}

function setupActions() {
  $('sliceBtn').addEventListener('click', async () => {
    const generation = state.loadGeneration;
    if (
      state.disposed || !state.receipt || state.geometryGeneration !== generation
      || generation !== state.loadGeneration
    ) return;
    if (state.mode === 'live') {
      if (state.receipt.print_verdict?.print_ready === true) {
        downloadGcode();
        return;
      }
      if (!state.activeRunId) return;
      $('sliceBtn').disabled = true;
      $('sliceBtn').querySelector('span').textContent = 'Slicing…';
      try {
        const response = await fetch(`/api/runs/${state.activeRunId}/slice`, { method: 'POST' });
        if (!response.ok) throw new Error(`Slice request failed: ${response.status}`);
        subscribeToRun(state.activeRunId);
      } catch (error) {
        if (state.receipt && state.geometryGeneration === state.loadGeneration) {
          setSliceReady(true);
        }
        showViewerError(error.message);
      }
      return;
    }
    if (state.mockSliced) {
      downloadGcode();
      return;
    }
    $('sliceBtn').disabled = true;
    $('sliceBtn').querySelector('span').textContent = 'Slicing…';
    await new Promise((resolve) => setTimeout(resolve, 900));
    if (
      state.disposed || generation !== state.loadGeneration
      || state.geometryGeneration !== generation || !state.receipt
    ) return;
    state.mockSliced = true;
    setSliceReady(true);
    $('sliceBtn').querySelector('span').textContent = 'Download G-code';
  });

  document.querySelector('.new-part').addEventListener('click', () => {
    closeEventSource();
    state.activeRunId = null;
    state.messages = [];
    state.receipt = null;
    $('chatScroll').replaceChildren();
    $('composerInput').value = '';
    $('composerInput').focus();
  });
}

async function detectMode() {
  if (location.pathname !== '/') return 'mock';
  try {
    const response = await fetch('/api/health');
    if (!response.ok) return 'mock';
    const health = await response.json();
    return health.ok ? 'live' : 'mock';
  } catch {
    return 'mock';
  }
}

export function disposeDashboard() {
  state.disposed = true;
  state.loadGeneration += 1;
  closeEventSource();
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
    state.mode = await detectMode();
    setupViewerControls();
    setupChat();
    setupActions();
    window.addEventListener('pagehide', (event) => {
      if (!event.persisted) disposeDashboard();
    });
    document.body.dataset.dashboardMode = state.mode;

    if (state.mode === 'live') {
      await loadRecentRuns();
      const requestedRun = new URLSearchParams(location.search).get('run');
      if (requestedRun) return loadRun(requestedRun);
      $('partName').textContent = 'New part';
      $('partMeta').textContent = 'describe a part to begin';
      return false;
    }

    return loadSample();
  } catch (error) {
    state.loadGeneration += 1;
    state.viewer?.dispose();
    state.viewer = null;
    showViewerError(error?.message || 'The CAD viewer could not be initialized.');
    disableViewerControls();
    return false;
  }
}
