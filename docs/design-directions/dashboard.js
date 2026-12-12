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
  sidebarRuns: [],
  eventSource: null,
  eventCursor: 0,
  runStatus: null,
  messages: [],
  modelLabel: 'PartCraft',
  modelSettings: null,
  modelKeyConfigured: false,
  modelKeyCleared: false,
  modelListRequest: 0,
  streamMessage: null,
  turn: null,
  evidenceHost: null,
};

function formatTokens(value) {
  return Number.isFinite(value) ? Math.round(value).toLocaleString('en-US') : '—';
}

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

function receiptEvidence(receipt, status = 'completed') {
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
  const sliced = status !== 'slicing' && verdict?.slicer?.returncode === 0
    && Number.isFinite(verdict?.print_time_seconds)
    && Boolean(verdict?.slicer?.stl_sha256)
    && Boolean(verdict?.slicer?.gcode_sha256);
  const printValid = status !== 'slicing' && verdict?.print_ready === true && sliced;

  if (status === 'slicing') return { label: 'Slicing…', tone: 'pending', kernelValid, sliced, printValid };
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

function sidebarStatusText(run, status = run.status) {
  if (run.execution_ok !== true) return status && status !== 'failed' ? status : 'run failed';
  if (status === 'slicing') return 'valid solid · slicing';
  return `valid solid${run.print_ready ? ' · print ready' : ''}`;
}

function syncActiveSidebar() {
  for (const item of $('sessionList').children) {
    item.classList.toggle('active', item.dataset.runId === state.activeRunId);
  }
}

function updateSidebarRunStatus(runId, status) {
  if (!state.sidebarRuns.some((run) => run.run_id === runId)) return;
  state.sidebarRuns = state.sidebarRuns.map((run) =>
    run.run_id === runId ? { ...run, status } : run);
  renderSidebar(state.sidebarRuns);
}

function renderSidebar(runs) {
  const list = $('sessionList');
  state.sidebarRuns = runs;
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
    item.querySelector('.sub span:last-child').textContent = sidebarStatusText(run);
    item.addEventListener('click', () => selectRun(run.run_id));
    list.append(item);
  }
  $('sessionCount').textContent = String(list.children.length);
}

function renderJudgeReceipt(receipt, evidence, status) {
  const host = state.evidenceHost;
  if (!host) return;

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
  const duration = status === 'slicing'
    ? 'slicing…'
    : formatDuration(receipt.print_verdict?.print_time_seconds);
  const code = details.querySelector('.receipt-code');
  code.innerHTML = `
    <div><span class="k">{</span></div>
    <div>&nbsp; <span class="k">"artifact":</span> <span class="v">part.step</span>,</div>
    <div>&nbsp; <span class="k">"kernel":</span> { <span class="k">"valid_solid":</span> <span class="v">${evidence.kernelValid}</span>, <span class="k">"volume_cm3":</span> <span class="v" id="judgeVolume">${volume} cm³</span> },</div>
    <div>&nbsp; <span class="k">"slicer":</span> { <span class="k">"printable":</span> <span class="v">${evidence.printValid}</span>, <span class="k">"est_time_min":</span> <span class="v" id="judgePrintTime">${duration}</span> }</div>
    <div><span class="k">}</span></div>
  `;
  host.replaceChildren(details);
}

function renderRunFailure(receipt) {
  state.receipt = receipt;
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
  const stage = typeof error?.stage === 'string' && error.stage.trim()
    ? error.stage
    : 'unknown stage';
  $('partChecks').append(dot, document.createTextNode(`${error?.code || 'run_failed'} · ${stage}`));
  if (state.evidenceHost) state.evidenceHost.replaceChildren();
  appendTrace(
    state.turn,
    `${error?.code || 'run_failed'} · ${stage}: ${error?.message || 'The run did not produce a valid solid.'}`,
    'fail',
  );
  $('exportStepBtn').removeAttribute('href');
  $('exportStepBtn').setAttribute('aria-disabled', 'true');
  setSliceReady(false);
  setDashboardReady(false);
}

function ensureTurnParts(message) {
  const body = message.querySelector('.message-body');
  let bubble = body.querySelector('.bubble');
  if (!bubble) {
    bubble = document.createElement('div');
    bubble.className = 'bubble';
    body.append(bubble);
  }
  // Chronological flow above the reply: thinking segment, tool step, thinking segment,
  // tool step, ... The reply bubble comes after the flow, so the answer lands below the
  // working where a reader finishes. `trace` remains the flow element for callers that
  // append plain trace lines.
  let flow = body.querySelector('.turn-flow');
  if (!flow) {
    flow = document.createElement('div');
    flow.className = 'turn-flow';
    bubble.before(flow);
  }
  let tokens = bubble.querySelector('.stream-tokens');
  if (!tokens) {
    const existing = bubble.textContent || '';
    bubble.replaceChildren();
    tokens = document.createElement('pre');
    tokens.className = 'stream-tokens';
    bubble.append(tokens);
    if (existing) tokens.textContent = existing;
  }
  let receipt = body.querySelector('.turn-receipt');
  if (!receipt) {
    receipt = document.createElement('div');
    receipt.className = 'turn-receipt';
    body.append(receipt);
  }
  return { body, bubble, tokens, trace: flow, receipt };
}

function closeThinkingPanel(panel) {
  if (!panel) return;
  const text = panel.querySelector('.thinking-body')?.textContent || '';
  panel.open = false;
  panel.dataset.closed = 'true';
  if (text.trim()) {
    panel.querySelector('summary').textContent =
      `Thought process \u00b7 ${formatTokens(text.length)} chars`;
  } else {
    panel.hidden = true;
  }
}

function currentThinkingPanel(message) {
  let panel = message._currentThinking;
  if (panel && (panel.dataset.closed === 'true' || !panel.isConnected)) panel = null;
  if (panel) return panel;
  const parts = ensureTurnParts(message);
  panel = document.createElement('details');
  panel.className = 'thinking';
  panel.open = true;
  const summary = document.createElement('summary');
  summary.textContent = 'Thinking\u2026';
  // Record manual collapse at click time (before the default toggle runs) so streaming
  // appends never force the panel back open on the next token. Programmatic open/close
  // (segment start, tool call, finalize) does not go through this handler.
  summary.addEventListener('click', () => {
    panel._userCollapsed = panel.open;
  });
  const thinkingBody = document.createElement('pre');
  thinkingBody.className = 'thinking-body';
  panel.append(summary, thinkingBody);
  parts.trace.append(panel);
  message._currentThinking = panel;
  return panel;
}

function finishThinkingSegment(message) {
  if (!message) return;
  closeThinkingPanel(message._currentThinking);
  message._currentThinking = null;
}

function appendReasoning(message, text) {
  if (!message || !text) return;
  const panel = currentThinkingPanel(message);
  panel.hidden = false;
  if (!panel._userCollapsed) panel.open = true;
  const thinkingBody = panel.querySelector('.thinking-body');
  thinkingBody.append(document.createTextNode(text));
  // The panel scrolls internally as it streams; the chat follows only because the panel
  // itself is in the flow, but its capped height bounds how far the view has to move.
  if (panel.open) {
    thinkingBody.scrollTop = thinkingBody.scrollHeight;
  }
  $('chatScroll').scrollTop = $('chatScroll').scrollHeight;
}

function upsertToolStep(message, key, text, tone = '') {
  if (!message || !text) return;
  const { trace } = ensureTurnParts(message);
  let line = [...trace.children].find((child) => child.dataset.stepKey === String(key));
  if (!line) {
    line = document.createElement('div');
    line.className = 'turn-line';
    line.dataset.stepKey = String(key);
    trace.append(line);
  }
  line.textContent = text;
  if (tone) line.dataset.tone = tone;
  else delete line.dataset.tone;
  $('chatScroll').scrollTop = $('chatScroll').scrollHeight;
}

function appendTrace(message, text, tone = '') {
  if (!message || !text) return;
  const { trace } = ensureTurnParts(message);
  const last = trace.lastElementChild;
  if (last && last.textContent === text) return;
  const line = document.createElement('div');
  line.className = 'turn-line';
  if (tone) line.dataset.tone = tone;
  line.textContent = text;
  trace.append(line);
  $('chatScroll').scrollTop = $('chatScroll').scrollHeight;
}

function resetTranscript() {
  state.messages = [];
  state.streamMessage = null;
  state.turn = null;
  state.evidenceHost = null;
  state.pendingFinalText = null;
  state._replayingStored = false;
  $('chatScroll').replaceChildren();
}

// New part: a whole-session reset, not just a cleared transcript. The geometry in the
// viewport, the receipt/evidence readouts and the token meter all describe the previous
// part, so they go too; beginRunTransition invalidates any in-flight load or stream.
function startNewPart() {
  beginRunTransition();
  state.viewer?.clear?.();
  resetTranscript();
  $('partName').textContent = 'New part';
  $('partMeta').textContent = 'describe a part to begin';
  $('revPill').textContent = 'rev —';
  $('composerInput').value = '';
  $('composerInput').style.height = 'auto';
  $('composerInput').placeholder = 'Describe a part to build…';
  $('composerInput').focus();
}

function renderReceiptlessFailure(message) {
  $('partName').textContent = 'Untitled part';
  $('partMeta').textContent = 'run failed · no receipt';
  $('revPill').textContent = 'rev —';
  $('viewportStatus').textContent = 'run failed';
  $('viewportStatus').parentElement.dataset.tone = 'fail';
  $('partChecks').replaceChildren();
  const dot = document.createElement('span');
  dot.className = 'dot';
  $('partChecks').dataset.tone = 'fail';
  $('partChecks').append(dot, document.createTextNode('Run failed'));
  if (state.evidenceHost) state.evidenceHost.replaceChildren();
  appendTrace(state.turn, message, 'fail');
  $('exportStepBtn').removeAttribute('href');
  $('exportStepBtn').setAttribute('aria-disabled', 'true');
  setSliceReady(false);
  setDashboardReady(false);
}

function renderStoredTranscript(receipt) {
  resetTranscript();
  const messages = receipt.metadata?.messages || [];
  for (const message of messages) {
    appendMessage(message.role, message.content);
  }
  const summary = receipt.metadata?.summary || '';
  const turn = appendMessage('assistant', '');
  turn.dataset.streaming = 'true';
  state.streamMessage = turn;
  state.turn = turn;
  state.evidenceHost = ensureTurnParts(turn).receipt;
  state.activeRunId = receipt.run_id;
  state.messages = messages.map((message) => ({ role: message.role, content: message.content }));
  if (summary) state.messages.push({ role: 'assistant', content: summary });
  // Replay the persisted event stream so thinking segments and tool steps rebuild
  // exactly as they streamed live; the terminal replay finalizes the bubble with the
  // model's real summary (persisted in receipt metadata) instead of a canned line.
  state._replayingStored = true;
  state.pendingFinalText = summary || (receipt.execution?.ok === true
    ? 'Generated part.step. Geometry and judge evidence are measured locally.'
    : `${receipt.execution?.error?.code || 'run_failed'}: ${receipt.execution?.error?.message || 'Generation failed'}`);
  subscribeToRun(receipt.run_id, 0);
}

function renderReceipt(receipt, status = 'completed') {
  state.receipt = receipt;
  const measurement = receipt.execution?.measurement;
  const evidence = receiptEvidence(receipt, status);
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
  $('viewportPrintTime').textContent = status === 'slicing'
    ? 'slicing…'
    : formatDuration(receipt.print_verdict?.print_time_seconds);

  $('exportStepBtn').href = artifactUrl(receipt.run_id, 'part.step');
  $('exportStepBtn').setAttribute('aria-disabled', 'false');
  renderJudgeReceipt(receipt, evidence, status);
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
  if (state.evidenceHost) state.evidenceHost.replaceChildren();
  $('exportStepBtn').removeAttribute('href');
  $('exportStepBtn').setAttribute('aria-disabled', 'true');
}

function clearViewerError() {
  state.lastError = '';
  $('viewerError').textContent = '';
  $('viewerError').classList.remove('visible');
}

function ensureEvidenceTurn() {
  const turn = state.streamMessage || state.turn || appendMessage('assistant', '');
  const parts = ensureTurnParts(turn);
  state.turn = turn;
  state.evidenceHost = parts.receipt;
  return turn;
}

async function loadSample() {
  const generation = ++state.loadGeneration;
  clearEvidence();
  clearViewerError();
  ensureEvidenceTurn();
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

function isCurrentRun(generation, runId) {
  return !state.disposed
    && generation === state.loadGeneration
    && state.activeRunId === runId;
}

function beginRunTransition(keepSource = false) {
  // A stored-run replay (selectRun -> renderStoredTranscript -> loadRun) must not have its
  // EventSource closed here: that killed the replay before any steps rendered.
  if (!keepSource) closeEventSource();
  const generation = ++state.loadGeneration;
  state.activeRunId = null;
  syncActiveSidebar();
  state.eventCursor = 0;
  state.runStatus = null;
  clearEvidence();
  clearViewerError();
  setDashboardReady(false);
  return generation;
}

async function loadRecentRuns() {
  const generation = state.loadGeneration;
  const runId = state.activeRunId;
  const requestedStatus = state.runStatus;
  const requestedCursor = state.eventCursor;
  try {
    const response = await fetch('/api/runs?limit=20');
    if (!isCurrentRun(generation, runId)) return;
    if (!response.ok) return;
    const payload = await response.json();
    if (!isCurrentRun(generation, runId)) return;
    if (state.runStatus !== requestedStatus || state.eventCursor !== requestedCursor) return;
    if (Array.isArray(payload.runs)) {
      const runs = runId
        ? payload.runs.map((run) => run.run_id === runId
          ? { ...run, status: state.runStatus ?? run.status }
          : run)
        : payload.runs;
      renderSidebar(runs);
      return runs;
    }
  } catch {
    // Sidebar refresh is ancillary to the selected run's evidence.
  }
}

function scheduleSidebarRefresh() {
  for (const delay of [250, 1000, 2500]) {
    setTimeout(() => {
      if (!state.disposed) loadRecentRuns();
    }, delay);
  }
}

async function selectRun(runId) {
  if (state.mode !== 'live') return;
  try {
    const response = await fetch(`/api/runs/${runId}`);
    if (response.ok) {
      const payload = await response.json();
      if (payload.receipt) renderStoredTranscript(payload.receipt);
    }
  } catch {
    // The viewer load below reports the real failure.
  }
  await loadRun(runId);
}

function closeEventSource(source = state.eventSource) {
  if (!source) return;
  source.close();
  if (state.eventSource === source) state.eventSource = null;
}

function isTerminalEvent(payload) {
  if (payload?.terminal === false) return false;
  if (payload?.terminal === true) return true;
  return payload?.stage === 'completed' || payload?.stage === 'failed';
}

function subscribeToRun(runId, afterEventId = state.eventCursor) {
  closeEventSource();
  if (state.activeRunId !== runId) return null;
  const cursor = Number.isInteger(afterEventId) && afterEventId >= 0 ? afterEventId : 0;
  state.eventCursor = cursor;
  const query = cursor > 0 ? `?after=${cursor}` : '';
  const source = new EventSource(`/api/runs/${runId}/events${query}`);
  state.eventSource = source;
  const isCurrent = () => state.eventSource === source && state.activeRunId === runId;
  source.addEventListener('stage', (event) => {
    if (!isCurrent()) return;
    let payload;
    try {
      payload = JSON.parse(event.data);
    } catch {
      return;
    }
    if (!isCurrent()) return;
    const eventId = Number(event.lastEventId || payload.id);
    if (Number.isInteger(eventId) && eventId >= 0) state.eventCursor = eventId;
    syncStopButton();
    // Native thinking goes to its own collapsible panel, never the trace: reasoning chunks
    // arrive by the thousand and would otherwise flood the chat as trace lines.
    if (payload.stage === 'reasoning') {
      appendReasoning(state.turn, payload.message || '');
      return;
    }
    if (payload.stage === 'tool' || payload.stage === 'tool_result') {
      let data;
      try {
        data = JSON.parse(payload.message || '{}');
      } catch {
        return;
      }
      const key = data.call ?? payload.attempt ?? '';
      const label = data.note || (data.name ? `${data.name} call` : 'Tool call');
      if (payload.stage === 'tool') {
        // This turn's thinking is done: fold its panel away and focus the tool step;
        // the next model turn opens a fresh thinking segment below it.
        finishThinkingSegment(state.turn);
        upsertToolStep(state.turn, key, `${label} — running…`, 'running');
      } else if (data.passed) {
        upsertToolStep(state.turn, key, `${label} — passed`, 'pass');
      } else if (data.ok) {
        upsertToolStep(state.turn, key, `${label} — built (checks failed)`, '');
      } else {
        upsertToolStep(state.turn, key, `${label} — failed${data.code ? ` · ${data.code}` : ''}`, 'fail');
      }
      return;
    }
    // The generated CadQuery streams as `delta`. That is the harness doing its job, not the
    // conversation, so it belongs in the trace, never in the reply text.
    if (payload.stage === 'delta') return;
    state.runStatus = payload.stage;
    // Routine stage chatter (queued/generating/executing/…) stays out of the chat: the
    // thinking panel already shows the model working, and the header shows the stage.
    if (payload.stage === 'failed') {
      appendTrace(state.turn, payload.message, 'fail');
    }
    $('viewportStatus').textContent = payload.message;
    if (payload.stage === 'slicing') {
      setSliceReady(false, 'Slicing…');
      if (state.receipt?.run_id === runId) renderReceipt(state.receipt, 'slicing');
      updateSidebarRunStatus(runId, 'slicing');
    }
    if (isTerminalEvent(payload)) {
      closeEventSource(source);
      if (state._replayingStored) {
        // End of a stored-event replay: fold the segments and land the real summary.
        state._replayingStored = false;
        const finalText = state.pendingFinalText || '';
        state.pendingFinalText = null;
        finalizeAssistantStream(state.turn, finalText);
      } else if (state.turn) {
        // Replay already landed its summary via loadRun's fallback: still fold the last
        // thinking segment the replay opened after that finalize.
        finishThinkingSegment(state.turn);
      }
      loadRun(runId, payload.stage === 'failed' ? payload.message : '').catch(() => {});
    }
  });
  source.onerror = () => {
    if (!isCurrent()) return;
    $('viewportStatus').textContent = 'reconnecting…';
    fetch(`/api/runs/${runId}`)
      .then((response) => {
        if (!isCurrent()) return null;
        return response.ok ? response.json() : null;
      })
      .then((payload) => {
        if (!isCurrent()) return;
        if (payload?.status === 'completed' || payload?.status === 'failed') {
          closeEventSource(source);
          loadRun(runId, payload.error || '').catch(() => {});
        }
      })
      .catch(() => {});
  };
  return source;
}

async function chatTurn(parentRunId, generation, measuring) {
  if (state.loadGeneration !== generation) return null;
  const response = await fetch('/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      messages: state.messages,
      parent_run_id: parentRunId,
      reasoning_effort: $('reasoningSelect')?.value || 'high',
    }),
  });
  if (!response.ok || !response.body) {
    throw new Error(`Chat failed: ${response.status}`);
  }
  return readChatStream(response, generation, measuring);
}

async function readChatStream(response, generation, measuring) {
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  const stream = beginAssistantStream(measuring);
  let buffer = '';
  let text = '';
  let runId = null;

  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    let split;
    while ((split = buffer.indexOf('\n\n')) >= 0) {
      const chunk = buffer.slice(0, split);
      buffer = buffer.slice(split + 2);
      const line = chunk.split('\n').find((item) => item.startsWith('data: '));
      if (!line) continue;
      let event;
      try {
        event = JSON.parse(line.slice(6));
      } catch {
        continue;
      }
      if (event.stage === 'delta') {
        text += event.message || '';
        updateAssistantDelta(stream, event.message || '');
      } else if (event.stage === 'reasoning') {
        appendReasoning(stream, event.message || '');
      } else if (event.stage === 'stage' || event.stage === 'tool') {
        const message = event.message || 'Working…';
        if (message.startsWith('Build failed')) appendTrace(stream, message, 'fail');
      } else if (event.stage === 'run' && event.run_id) {
        runId = event.run_id;
        state.activeRunId = runId;
        state.runStatus = 'generating';
        syncStopButton();
        syncActiveSidebar();
        loadRecentRuns();
        subscribeToRun(runId, 0);
      } else if (event.stage === 'done') {
        if (event.run_id) runId = event.run_id;
        if (event.message) text = event.message;
      } else if (event.stage === 'failed') {
        text = event.message || 'The turn failed.';
        appendTrace(stream, text, 'fail');
      }
    }
  }

  finalizeAssistantStream(stream, text);
  const reply = text.trim();
  if (reply) state.messages.push({ role: 'assistant', content: reply });
  if (runId) scheduleSidebarRefresh();
  return runId;
}

async function loadRun(runId, eventError = '') {
  const keepReplay = state._replayingStored && state.activeRunId === runId;
  const generation = beginRunTransition(keepReplay);
  state.activeRunId = runId;
  syncActiveSidebar();
  $('viewportStatus').textContent = 'loading run…';
  try {
    const response = await fetch(`/api/runs/${runId}`);
    if (!isCurrentRun(generation, runId)) return null;
    if (!response.ok) throw new Error(`Run request failed: ${response.status}`);
    const payload = await response.json();
    if (!isCurrentRun(generation, runId)) return null;
    state.runStatus = payload.status;
    syncStopButton();
    if (payload.status === 'slicing') updateSidebarRunStatus(runId, 'slicing');
    state.eventCursor = Number.isInteger(payload.last_event_id) && payload.last_event_id >= 0
      ? payload.last_event_id
      : state.eventCursor;
    if (!payload.receipt) {
      if (payload.status === 'failed') {
        renderReceiptlessFailure(payload.error || eventError || 'The run failed without a receipt.');
        await loadRecentRuns();
        return false;
      }
      $('viewportStatus').textContent = payload.status || 'run active';
      if (payload.status === 'slicing') setSliceReady(false, 'Slicing…');
      if (['queued', 'generating', 'executing', 'retrying', 'slicing'].includes(payload.status)) {
        // Resuming (page reload or sidebar click mid-run): rebuild the conversation and an
        // empty streaming turn, then replay the run's events from the start so the thinking
        // panel refills instead of sitting empty while the model keeps working.
        if (!document.querySelector('#chatScroll .message')) {
          const history = Array.isArray(payload.messages) ? payload.messages : [];
          for (const message of history) appendMessage(message.role, message.content);
          if (history.length) {
            state.messages = history.map((m) => ({ role: m.role, content: m.content }));
          }
          state.turn = appendMessage('assistant', '');
          state.turn.dataset.streaming = 'true';
          state.streamMessage = state.turn;
        }
        subscribeToRun(runId, 0);
      }
      await loadRecentRuns();
      return null;
    }

    const receipt = payload.receipt;
    if (receipt.execution?.ok !== true) {
      const error = receipt.execution?.error;
      const stage = typeof error?.stage === 'string' && error.stage.trim()
        ? error.stage
        : 'unknown stage';
      const failure = `${error?.code || 'run_failed'} · ${stage}: ${error?.message || 'Generation failed'}`;
      renderRunFailure(receipt);
      appendTrace(state.turn, eventError || failure, 'fail');
      await loadRecentRuns();
      return false;
    }

    validateReceipt(receipt);
    if (!state.viewer) throw new Error('The CAD viewer is unavailable.');
    await state.viewer.loadStep(artifactUrl(runId, 'part.step'));
    if (!isCurrentRun(generation, runId)) return null;
    renderReceipt(receipt, payload.status);
    if (state._replayingStored) {
      // No terminal event in the stored stream (legacy run): land the summary now
      // rather than leaving an invisible empty bubble. The replay's own terminal
      // handler is disarmed by clearing the flag.
      state._replayingStored = false;
      const finalText = state.pendingFinalText || '';
      state.pendingFinalText = null;
      finalizeAssistantStream(state.turn, finalText);
    }
    if (eventError) appendTrace(state.turn, eventError, 'fail');
    clearViewerError();
    state.geometryGeneration = generation;
    setDashboardReady(true);
    if (payload.status === 'slicing') {
      setSliceReady(false, 'Slicing…');
      subscribeToRun(runId);
    } else {
      setSliceReady(
        true,
        receipt.print_verdict?.print_ready === true ? 'Download G-code' : 'Slice',
      );
    }
    await loadRecentRuns();
    return true;
  } catch (error) {
    if (!isCurrentRun(generation, runId) || error?.name === 'AbortError') return null;
    setDashboardReady(false);
    showViewerError(error?.message || 'The run could not be loaded.');
    return false;
  }
}

function showSliceActionError(message) {
  $('viewerError').textContent = message;
  $('viewerError').classList.add('visible');
}

function restoreSliceAction(generation, runId) {
  if (
    !isCurrentRun(generation, runId)
    || state.geometryGeneration !== generation
    || state.receipt?.run_id !== runId
  ) return;
  setSliceReady(
    true,
    state.receipt.print_verdict?.print_ready === true ? 'Download G-code' : 'Slice',
  );
  setDashboardReady(true);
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

function escapeHtml(text) {
  return String(text)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function inlineMarkdown(escaped) {
  const codeSpans = [];
  let out = escaped.replace(/`([^`\n]+)`/g, (match, code) => {
    codeSpans.push(code);
    return `\u0000${codeSpans.length - 1}\u0000`;
  });
  out = out.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g,
    '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
  out = out.replace(/\*\*([^*\n]+)\*\*/g, '<strong>$1</strong>');
  out = out.replace(/(^|[^*])\*([^\n*]+)\*/g, '$1<em>$2</em>');
  out = out.replace(/(^|[^_])_([^\n_]+)_/g, '$1<em>$2</em>');
  out = out.replace(/\u0000(\d+)\u0000/g, (match, index) => `<code>${codeSpans[Number(index)]}</code>`);
  return out;
}

// A small, safe markdown subset for assistant replies: the source is escaped first and only
// http(s) links are honoured, so model output can never inject markup into the page.
function renderMarkdown(source) {
  const root = document.createElement('div');
  root.className = 'md';
  const inline = (text) => inlineMarkdown(escapeHtml(text));
  const cells = (line) => line.trim().replace(/^\||\|$/g, '').split('|').map((cell) => cell.trim());
  const lines = String(source || '').replace(/\r\n?/g, '\n').split('\n');
  let i = 0;
  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) { i += 1; continue; }
    if (/^```/.test(line)) {
      i += 1;
      const buf = [];
      while (i < lines.length && !/^```/.test(lines[i])) buf.push(lines[i++]);
      i += 1;
      const pre = document.createElement('pre');
      const code = document.createElement('code');
      code.textContent = buf.join('\n');
      pre.append(code);
      root.append(pre);
      continue;
    }
    const heading = line.match(/^(#{1,6})\s+(.*)$/);
    if (heading) {
      const el = document.createElement(`h${heading[1].length}`);
      el.innerHTML = inline(heading[2]);
      root.append(el);
      i += 1;
      continue;
    }
    if (/^---+$/.test(line.trim())) {
      root.append(document.createElement('hr'));
      i += 1;
      continue;
    }
    if (/^\s*>\s?/.test(line)) {
      const buf = [];
      while (i < lines.length && /^\s*>\s?/.test(lines[i])) buf.push(lines[i++].replace(/^\s*>\s?/, ''));
      const quote = document.createElement('blockquote');
      quote.innerHTML = buf.map(inline).join('<br>');
      root.append(quote);
      continue;
    }
    if (line.includes('|') && i + 1 < lines.length && /^\s*\|?[\s:|-]+\|?\s*$/.test(lines[i + 1]) && lines[i + 1].includes('-')) {
      const table = document.createElement('table');
      const headRow = document.createElement('tr');
      for (const cell of cells(line)) {
        const th = document.createElement('th');
        th.innerHTML = inline(cell);
        headRow.append(th);
      }
      const thead = document.createElement('thead');
      thead.append(headRow);
      table.append(thead);
      i += 2;
      const tbody = document.createElement('tbody');
      while (i < lines.length && lines[i].trim() && lines[i].includes('|')) {
        const row = document.createElement('tr');
        for (const cell of cells(lines[i++])) {
          const td = document.createElement('td');
          td.innerHTML = inline(cell);
          row.append(td);
        }
        tbody.append(row);
      }
      table.append(tbody);
      root.append(table);
      continue;
    }
    const bullet = line.match(/^\s*[-*+]\s+(.*)$/);
    const numbered = line.match(/^\s*\d+[.)]\s+(.*)$/);
    if (bullet || numbered) {
      const list = document.createElement(bullet ? 'ul' : 'ol');
      const pattern = bullet ? /^\s*[-*+]\s+/ : /^\s*\d+[.)]\s+/;
      while (i < lines.length && pattern.test(lines[i])) {
        const item = document.createElement('li');
        item.innerHTML = inline(lines[i++].replace(pattern, ''));
        list.append(item);
      }
      root.append(list);
      continue;
    }
    const buf = [line];
    i += 1;
    while (
      i < lines.length && lines[i].trim()
      && !/^```/.test(lines[i]) && !/^#{1,6}\s/.test(lines[i])
      && !/^\s*>\s?/.test(lines[i]) && !/^\s*[-*+]\s+/.test(lines[i])
      && !/^\s*\d+[.)]\s+/.test(lines[i]) && !/^---+$/.test(lines[i].trim())
    ) buf.push(lines[i++]);
    const paragraph = document.createElement('p');
    paragraph.innerHTML = buf.map(inline).join('<br>');
    root.append(paragraph);
  }
  return root;
}

function appendMessage(role, content) {
  const message = document.createElement('div');
  message.className = `message ${role}`;
  const body = document.createElement('div');
  body.className = 'message-body';
  const who = document.createElement('div');
  who.className = 'who';
  who.textContent = role === 'user' ? 'You' : state.modelLabel;
  const bubble = document.createElement('div');
  bubble.className = 'bubble';
  if (role === 'assistant' && content) bubble.append(renderMarkdown(content));
  else bubble.textContent = content;
  body.append(who, bubble);
  message.append(body);
  $('chatScroll').append(message);
  $('chatScroll').scrollTop = $('chatScroll').scrollHeight;
  return message;
}

function appendMeasuring() {
  const message = document.createElement('div');
  message.className = 'message assistant';
  message.innerHTML = `
    <div class="message-body">
      <div class="who"></div>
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
  message.querySelector('.who').textContent = state.modelLabel;
  $('chatScroll').append(message);
  $('chatScroll').scrollTop = $('chatScroll').scrollHeight;
  return message;
}

function beginAssistantStream(measuring) {
  const message = measuring?.isConnected
    ? measuring
    : appendMessage('assistant', '');
  const body = message.querySelector('.message-body');
  body.querySelector('.bubble')?.replaceChildren();
  const parts = ensureTurnParts(message);
  // No "Thinking…" label in the bubble: the thinking panel above it already shows the
  // model working, and the bubble stays empty until the reply itself streams in.
  message.dataset.streaming = 'true';
  state.streamMessage = message;
  state.turn = message;
  state.evidenceHost = parts.receipt;
  $('chatScroll').scrollTop = $('chatScroll').scrollHeight;
  return message;
}

function updateAssistantDelta(message, text) {
  const tokens = message?.querySelector('.stream-tokens');
  if (!tokens || !text) return;
  tokens.append(document.createTextNode(text));
  $('chatScroll').scrollTop = $('chatScroll').scrollHeight;
}

function finalizeAssistantStream(message, content) {
  const turn = message?.isConnected ? message : appendMessage('assistant', '');
  const parts = ensureTurnParts(turn);
  const next = content || '';
  if (next) parts.bubble.replaceChildren(renderMarkdown(next));
  // The turn is done: fold every thinking segment away (the answer below them is the
  // point now) and hide any segment that never produced reasoning.
  for (const panel of turn.querySelectorAll('.thinking')) closeThinkingPanel(panel);
  turn._currentThinking = null;
  delete turn.dataset.streaming;
  syncStopButton();
  if (state.streamMessage === turn) state.streamMessage = null;
  state.turn = turn;
  $('chatScroll').scrollTop = $('chatScroll').scrollHeight;
  return turn;
}

function syncStopButton() {
  const stop = $('stopBtn');
  if (!stop) return;
  const active = Boolean(state.activeRunId)
    && ['queued', 'generating', 'executing', 'retrying', 'slicing'].includes(state.runStatus || '');
  stop.hidden = !active;
}

function growComposer(input) {
  input.style.height = 'auto';
  input.style.height = `${Math.min(input.scrollHeight, 160)}px`;
}

function setupChat() {
  const composerInput = $('composerInput');
  composerInput.addEventListener('input', () => growComposer(composerInput));
  growComposer(composerInput);
  const reasoningSelect = $('reasoningSelect');
  const savedLevel = localStorage.getItem('partcraft-reasoning-effort');
  if (savedLevel && ['off', 'low', 'medium', 'high'].includes(savedLevel)) {
    reasoningSelect.value = savedLevel;
  }
  reasoningSelect.addEventListener('change', () => {
    localStorage.setItem('partcraft-reasoning-effort', reasoningSelect.value);
  });
  $('stopBtn').addEventListener('click', async () => {
    const runId = state.activeRunId;
    const stop = $('stopBtn');
    if (!runId || stop.disabled) return;
    stop.disabled = true;
    stop.textContent = 'Stopping…';
    try {
      await fetch(`/api/runs/${runId}/stop`, { method: 'POST' });
    } catch {
      // The run may already have finished; syncing below reflects reality.
    } finally {
      stop.disabled = false;
      stop.textContent = '■ Stop';
      syncStopButton();
    }
  });
  const send = async () => {
    if (state.disposed || !state.viewer) return;
    const input = $('composerInput');
    const content = input.value.trim();
    if (!content) return;
    input.value = '';
    growComposer(input);
    appendMessage('user', content);
    const measuring = appendMeasuring();
    try {
      if (state.mode === 'live') {
        const parentRunId = state.activeRunId;
        state.messages.push({ role: 'user', content });
        const generation = beginRunTransition();
        try {
          await chatTurn(parentRunId, generation, measuring);
        } catch (error) {
          finalizeAssistantStream(measuring, error.message);
          if (state.loadGeneration === generation) showViewerError(error.message);
        }
      } else {
        await new Promise((resolve) => setTimeout(resolve, 900));
        if (state.disposed) return;
        beginAssistantStream(measuring);
        const loaded = await loadSample();
        if (loaded === null) return;
        finalizeAssistantStream(measuring, loaded
          ? 'Generated part.step. Geometry and judge evidence are measured locally.'
          : `Generation failed: ${state.lastError || 'the STEP model could not be loaded.'}`);
      }
    } catch (error) {
      if (measuring.isConnected) finalizeAssistantStream(measuring, error.message);
      if (state.mode !== 'live') showViewerError(error.message);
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
  if (
    state.mode === 'live'
    && (
      !state.activeRunId
      || state.receipt?.run_id !== state.activeRunId
      || state.receipt?.print_verdict?.print_ready !== true
      || state.runStatus === 'slicing'
    )
  ) return;
  const href = state.mode === 'live' && state.activeRunId
    ? artifactUrl(state.activeRunId, 'part.gcode')
    : `${SAMPLE_BASE}part.gcode`;
  const link = document.createElement('a');
  link.href = href;
  link.download = 'part.gcode';
  link.click();
}

function setSliceReady(ready, label = null) {
  const button = $('sliceBtn');
  button.disabled = !ready;
  button.setAttribute('aria-disabled', String(!ready));
  if (label) button.querySelector('span').textContent = label;
  else if (!ready) button.querySelector('span').textContent = 'Slice';
}

function setupActions() {
  $('sliceBtn').addEventListener('click', async () => {
    const generation = state.loadGeneration;
    if (
      state.disposed || !state.receipt || state.geometryGeneration !== generation
      || generation !== state.loadGeneration || state.runStatus === 'slicing'
    ) return;
    if (state.mode === 'live') {
      if (state.receipt.run_id !== state.activeRunId) return;
      if (state.receipt.print_verdict?.print_ready === true) {
        downloadGcode();
        return;
      }
      if (!state.activeRunId) return;
      const runId = state.activeRunId;
      let response;
      $('sliceBtn').disabled = true;
      $('sliceBtn').querySelector('span').textContent = 'Slicing…';
      try {
        response = await fetch(`/api/runs/${runId}/slice`, { method: 'POST' });
        if (!isCurrentRun(generation, runId)) return;
        if (!response.ok) throw new Error(`Slice request failed: ${response.status}`);
        const payload = await response.json();
        if (!isCurrentRun(generation, runId)) return;
        state.runStatus = 'slicing';
        state.eventCursor = Number.isInteger(payload.last_event_id) && payload.last_event_id >= 0
          ? payload.last_event_id
          : state.eventCursor;
        clearViewerError();
        subscribeToRun(runId);
      } catch (error) {
        if (!isCurrentRun(generation, runId)) return;
        showSliceActionError(error.message);
        if (response?.status === 409) {
          await loadRun(runId);
          return;
        }
        restoreSliceAction(generation, runId);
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

  document.querySelector('.new-part').addEventListener('click', startNewPart);
}

function applyModelLabel(label, available = null) {
  const modelLabel = typeof label === 'string' && label.trim() ? label.trim() : 'PartCraft';
  state.modelLabel = modelLabel;
  const sidebarModel = $('sidebarModel');
  if (sidebarModel) sidebarModel.textContent = modelLabel;
  document.querySelectorAll('.message.assistant .who').forEach((node) => {
    node.textContent = modelLabel;
  });
  $('composerInput').placeholder = `Ask ${modelLabel} to change this part…`;
  const dot = $('modelHealthDot');
  if (dot) {
    dot.className = 'dot';
    if (available === true) dot.classList.add('ok');
    else if (available === false) dot.classList.add('bad');
    else dot.classList.add('pending');
  }
}

function setModelSettingsStatus(text, tone = '') {
  const status = $('modelSettingsStatus');
  status.textContent = text;
  status.dataset.tone = tone;
}

function modelDraftPayload() {
  const key = $('modelApiKey').value;
  return {
    base_url: $('modelEndpoint').value.trim(),
    model: $('modelId').value.trim(),
    api_key: key || (state.modelKeyCleared ? '' : null),
  };
}

async function modelRequestError(response, fallback) {
  const payload = await response.json().catch(() => null);
  return typeof payload?.detail === 'string' ? payload.detail : fallback;
}

async function refreshModelOptions() {
  const requestId = ++state.modelListRequest;
  $('refreshModels').disabled = true;
  setModelSettingsStatus('Loading models…');
  try {
    const response = await fetch('/api/models', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(modelDraftPayload()),
    });
    if (!response.ok) {
      throw new Error(await modelRequestError(response, 'Could not load models.'));
    }
    const payload = await response.json();
    if (requestId !== state.modelListRequest) return;
    const models = Array.isArray(payload.models)
      ? payload.models.filter((model) => typeof model === 'string' && model.trim())
      : [];
    const options = $('modelOptions');
    options.replaceChildren();
    const selected = $('modelId').value.trim();
    [...new Set([...models, ...(selected ? [selected] : [])])].forEach((model) => {
      const option = document.createElement('option');
      option.value = model;
      options.append(option);
    });
    if (!models.length) throw new Error('The endpoint returned no models.');
    if (selected && !models.includes(selected)) {
      setModelSettingsStatus('Model list loaded. The current model is not listed; manual IDs are allowed.', 'ok');
    } else {
      setModelSettingsStatus(`${models.length} model${models.length === 1 ? '' : 's'} available.`, 'ok');
    }
  } catch (error) {
    if (requestId === state.modelListRequest) {
      setModelSettingsStatus(`${error.message} Enter a model ID manually if needed.`, 'fail');
    }
  } finally {
    if (requestId === state.modelListRequest) $('refreshModels').disabled = false;
  }
}

async function openModelSettings() {
  const dialog = $('modelSettingsDialog');
  if (dialog.open) return;
  state.modelKeyConfigured = false;
  state.modelKeyCleared = false;
  $('modelApiKey').value = '';
  $('clearApiKey').disabled = true;
  setModelSettingsStatus('Loading settings…');
  dialog.showModal();
  try {
    const response = await fetch('/api/settings');
    if (!response.ok) throw new Error(await modelRequestError(response, 'Could not load settings.'));
    const settings = await response.json();
    state.modelSettings = settings;
    state.modelKeyConfigured = settings.api_key_configured === true;
    $('modelEndpoint').value = settings.model_base_url || '';
    $('modelId').value = settings.model || '';
    $('clearApiKey').disabled = !state.modelKeyConfigured;
    await refreshModelOptions();
  } catch (error) {
    setModelSettingsStatus(error.message, 'fail');
  }
}

function closeModelSettings() {
  $('modelSettingsDialog').close();
}

function setupModelSettings() {
  $('modelSettingsBtn').addEventListener('click', openModelSettings);
  $('closeModelSettings').addEventListener('click', closeModelSettings);
  $('cancelModelSettings').addEventListener('click', closeModelSettings);
  $('refreshModels').addEventListener('click', refreshModelOptions);
  $('clearApiKey').addEventListener('click', () => {
    $('modelApiKey').value = '';
    state.modelKeyConfigured = false;
    state.modelKeyCleared = true;
    $('clearApiKey').disabled = true;
    setModelSettingsStatus('The API key will be cleared when you save.');
  });
  $('modelApiKey').addEventListener('input', () => {
    state.modelKeyCleared = false;
    $('clearApiKey').disabled = !$('modelApiKey').value && !state.modelKeyConfigured;
  });
  $('modelSettingsDialog').addEventListener('click', (event) => {
    if (event.target === $('modelSettingsDialog')) closeModelSettings();
  });
  $('modelSettingsForm').addEventListener('submit', async (event) => {
    event.preventDefault();
    if (!$('modelSettingsForm').reportValidity()) return;
    $('saveModelSettings').disabled = true;
    setModelSettingsStatus('Saving…');
    try {
      const response = await fetch('/api/settings', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(modelDraftPayload()),
      });
      if (!response.ok) {
        throw new Error(await modelRequestError(response, 'Could not save settings.'));
      }
      const settings = await response.json();
      state.modelSettings = settings;
      state.modelKeyConfigured = settings.api_key_configured === true;
      applyModelLabel(settings.model_label || settings.model, null);
      setModelSettingsStatus('Model settings saved.', 'ok');
      closeModelSettings();
      fetch('/api/health')
        .then((healthResponse) => healthResponse.ok ? healthResponse.json() : null)
        .then((health) => {
          if (health?.ok) {
            applyModelLabel(health.model_label || health.model, health.model_available);
          }
        })
        .catch(() => {});
    } catch (error) {
      setModelSettingsStatus(error.message, 'fail');
    } finally {
      $('saveModelSettings').disabled = false;
    }
  });
}

async function detectMode() {
  if (location.pathname !== '/') return 'mock';
  try {
    const response = await fetch('/api/health');
    if (!response.ok) return 'mock';
    const health = await response.json();
    if (!health.ok) return 'mock';
    const modelLabel = typeof health.model_label === 'string' && health.model_label.trim()
      ? health.model_label.trim()
      : typeof health.model === 'string' && health.model.trim()
        ? health.model.trim()
        : 'PartCraft';
    state.modelLabel = modelLabel;
    applyModelLabel(modelLabel, health.model_available);
    $('modelSettingsBtn').hidden = false;
    return 'live';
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
  state.streamMessage = null;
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
    setupModelSettings();
    setupViewerControls();
    setupChat();
    setupActions();
    window.addEventListener('pagehide', (event) => {
      if (!event.persisted) disposeDashboard();
    });
    document.body.dataset.dashboardMode = state.mode;

    if (state.mode === 'live') {
      const runs = await loadRecentRuns();
      const requestedRun = new URLSearchParams(location.search).get('run');
      if (requestedRun) return selectRun(requestedRun);
      // A reload mid-run must reattach to the in-flight run (the server keeps it going)
      // instead of landing on an empty "New part" screen while the model runs on.
      const activeRun = (runs || state.sidebarRuns || []).find((run) =>
        ['queued', 'generating', 'executing', 'retrying', 'slicing'].includes(run.status));
      if (activeRun) return selectRun(activeRun.run_id);
      resetTranscript();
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
