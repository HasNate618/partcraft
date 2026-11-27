import { createCadViewer } from '/prototypes/cad-viewer/viewer.js';

const $ = (id) => document.getElementById(id);
const SAMPLE_BASE = '/prototypes/cad-viewer/samples/';
const state = {
  viewer: null,
  receipt: null,
  gridVisible: true,
  factsVisible: true,
  mockSliced: false,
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

function renderSidebar(receipt) {
  const title = receipt.metadata?.title || 'Mounting plate';
  const item = document.createElement('div');
  item.className = 'session active';
  item.innerHTML = `
    <div class="name"></div>
    <div class="sub"><span class="dot ok"></span><span>valid solid · measured</span></div>
  `;
  item.querySelector('.name').textContent = title;
  $('sessionList').replaceChildren(item);
}

function renderReceipt(receipt) {
  state.receipt = receipt;
  const measurement = receipt.execution?.measurement;
  const verdict = receipt.print_verdict;
  const title = receipt.metadata?.title || 'Untitled part';
  const box = bboxText(measurement);

  $('partName').textContent = title;
  $('partMeta').textContent = 'part.step · measured geometry';
  $('revPill').textContent = 'rev 1';
  $('viewportStatus').textContent = receipt.execution?.ok ? 'measured solid' : 'run failed';
  $('partChecks').innerHTML = verdict?.print_ready
    ? '<span class="dot"></span>All checks passed'
    : '<span class="dot" style="background:var(--pending)"></span>Solid valid · not sliced';

  $('factSolid').textContent = `solid ${formatNumber(measurement?.solid_count, 0)}`;
  $('factFaces').textContent = `faces ${formatNumber(measurement?.face_count, 0)}`;
  $('factHoles').textContent = `holes ${formatNumber(measurement?.hole_count, 0)}`;
  $('factBbox').textContent = `${box} mm`;
  $('factVolume').textContent = `volume ${formatNumber(measurement?.volume_mm3)} mm³`;
  $('geometryFacts').dataset.measuredBbox = box;
  $('viewportBbox').textContent = `${box} mm`;
  $('viewportVolume').textContent = `${formatNumber((measurement?.volume_mm3 || 0) / 1000)} cm³`;
  $('viewportPrintTime').textContent = formatDuration(verdict?.print_time_seconds);

  $('exportStepBtn').href = `${SAMPLE_BASE}part.step`;
  renderSidebar(receipt);
}

function clearViewerError() {
  $('viewerError').textContent = '';
  $('viewerError').classList.remove('visible');
}

async function loadSample() {
  clearViewerError();
  delete document.body.dataset.dashboardReady;
  window.__dashboardReady = false;
  $('viewportStatus').textContent = 'loading STEP…';
  try {
    const response = await fetch(`${SAMPLE_BASE}receipt.json`);
    if (!response.ok) throw new Error(`Receipt request failed: ${response.status}`);
    const receipt = await response.json();
    renderReceipt(receipt);
    await state.viewer.loadStep(`${SAMPLE_BASE}part.step`);
    clearViewerError();
    $('viewportStatus').textContent = 'measured solid';
    return true;
  } catch (error) {
    delete document.body.dataset.dashboardReady;
    window.__dashboardReady = false;
    showViewerError(error.message);
    return false;
  }
}

function showViewerError(message) {
  $('viewerError').textContent = message;
  $('viewerError').classList.add('visible');
  $('viewportStatus').textContent = 'viewer error';
}

function setupViewerControls() {
  document.querySelectorAll('[data-view-mode]').forEach((button) => {
    button.addEventListener('click', () => {
      state.viewer.setMode(button.dataset.viewMode);
      document.querySelectorAll('[data-view-mode]').forEach((item) => {
        item.classList.toggle('active', item === button);
      });
    });
  });

  document.querySelectorAll('[data-viewer-action]').forEach((button) => {
    button.addEventListener('click', () => {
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
    if (event.target instanceof HTMLInputElement || event.target instanceof HTMLTextAreaElement) return;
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
    const input = $('composerInput');
    const content = input.value.trim();
    if (!content) return;
    input.value = '';
    appendMessage('user', content);
    const measuring = appendMeasuring();
    await new Promise((resolve) => setTimeout(resolve, 900));
    measuring.remove();
    appendMessage('stark', 'Generated part.step. Geometry and judge evidence are measured locally.');
    if (await loadSample()) {
      document.body.dataset.dashboardReady = 'true';
      window.__dashboardReady = true;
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

export async function initDashboard() {
  state.viewer = createCadViewer($('cadViewport'));
  setupViewerControls();
  setupMockChat();
  setupActions();
  if (await loadSample()) {
    document.body.dataset.dashboardReady = 'true';
    window.__dashboardReady = true;
  }
}
