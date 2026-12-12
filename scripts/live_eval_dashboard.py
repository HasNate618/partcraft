"""Live dashboard for a running ``run_arm.py`` eval.

Scans ``results/arms/<arm>/runs/<case>/`` and serves one page per arm: a card per frozen eval
case with its prompt, the attempt's render, kernel measurements, and program, newest activity
first, refreshed by polling. Stdlib only, so it runs anywhere python3 does, next to the eval::

    python3 scripts/live_eval_dashboard.py \
        --arms-root results/arms \
        --cases data/cases/eval-v3/cases-150.jsonl \
        --host 127.0.0.1 --port 8790

Binds loopback by default: reach it over an SSH tunnel (``ssh -L 8790:127.0.0.1:8790 host``)
rather than exposing eval cases on a public interface with no auth.

Status is read from the evidence each case already writes: ``attempts.jsonl`` carries the
prompt, program, execution verdict and typed errors per attempt; ``curation.json`` says when
the harness considers a case complete. A case is "failed" only when it is complete and no
attempt ever executed -- a transport or slice error on an executed attempt is shown as that
attempt's note, not as a failed case.
"""

from __future__ import annotations

import argparse
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

DEFAULT_PORT = 8790
DEFAULT_LIMIT = 3000
LIVE_WINDOW_S = 120
STATE_CACHE_S = 1.5

CONTENT_TYPES = {
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".json": "application/json",
    ".py": "text/plain; charset=utf-8",
    ".txt": "text/plain; charset=utf-8",
    ".html": "text/html; charset=utf-8",
}

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PartCraft eval — live</title>
<style>
  :root {
    --bg: #0e1116; --panel: #161b22; --panel2: #1c2129; --line: #2d333b;
    --text: #e6edf3; --dim: #8b949e; --accent: #58a6ff;
    --ok: #3fb950; --warn: #d29922; --bad: #f85149; --gen: #a371f7;
  }
  * { box-sizing: border-box; }
  body { margin: 0; background: var(--bg); color: var(--text);
         font: 14px/1.45 ui-sans-serif, system-ui, "Segoe UI", Helvetica, Arial, sans-serif; }
  header { position: sticky; top: 0; z-index: 5; background: var(--panel);
           border-bottom: 1px solid var(--line); padding: 8px 18px 0; }
  .head-row { display: flex; flex-wrap: wrap; gap: 14px; align-items: baseline; padding-bottom: 8px; }
  header h1 { font-size: 16px; margin: 0; letter-spacing: .3px; }
  .stat { color: var(--dim); font-size: 13px; }
  .stat b { color: var(--text); font-variant-numeric: tabular-nums; }
  .stat b.ok { color: var(--ok); } .stat b.gen { color: var(--gen); } .stat b.bad { color: var(--bad); }
  #age { margin-left: auto; color: var(--dim); font-size: 12px; }
  #arms { display: flex; flex-wrap: wrap; gap: 6px; padding-bottom: 8px; }
  .arm-tab { font: inherit; font-size: 13px; padding: 4px 12px; border-radius: 8px 8px 0 0;
             border: 1px solid var(--line); border-bottom: none; background: var(--panel2);
             color: var(--dim); cursor: pointer; }
  .arm-tab:hover { color: var(--text); }
  .arm-tab.active { background: var(--bg); color: var(--text); border-color: var(--accent); }
  .arm-tab .dot { display: inline-block; width: 7px; height: 7px; border-radius: 50%;
                  background: var(--dim); margin-right: 6px; vertical-align: 1px; }
  .arm-tab .dot.live { background: var(--gen); }
  .arm-tab .n { color: var(--dim); font-size: 11px; margin-left: 6px; }
  #filters { display: flex; flex-wrap: wrap; gap: 8px; align-items: center;
             padding: 8px 0; border-top: 1px solid var(--line); }
  #filters input, #filters select { font: inherit; font-size: 13px; color: var(--text);
             background: var(--panel2); border: 1px solid var(--line); border-radius: 6px;
             padding: 4px 8px; }
  #filters input[type="search"] { width: 260px; }
  #filters label { color: var(--dim); font-size: 12px; }
  #filters .count { margin-left: auto; color: var(--dim); font-size: 12px; }
  #grid { display: grid; gap: 14px; padding: 16px 18px;
          grid-template-columns: repeat(auto-fill, minmax(430px, 1fr)); }
  .card { background: var(--panel); border: 1px solid var(--line); border-radius: 10px;
          overflow: hidden; display: flex; flex-direction: column; }
  .card.fresh { border-color: var(--gen); }
  .card-head { display: flex; align-items: center; gap: 8px; padding: 8px 12px;
               border-bottom: 1px solid var(--line); background: var(--panel2); }
  .case-id { font-family: ui-monospace, monospace; font-size: 13px; color: var(--accent); }
  .badge { font-size: 11px; padding: 1px 8px; border-radius: 10px; border: 1px solid var(--line);
           color: var(--dim); text-transform: uppercase; letter-spacing: .5px; }
  .badge.done { color: var(--ok); border-color: var(--ok); }
  .badge.generating { color: var(--gen); border-color: var(--gen); }
  .badge.pending { color: var(--dim); }
  .badge.failed { color: var(--bad); border-color: var(--bad); }
  .attempts { margin-left: auto; display: flex; gap: 4px; }
  .att { font-size: 11px; padding: 1px 6px; border-radius: 4px; cursor: pointer;
         border: 1px solid var(--line); color: var(--dim); background: none; }
  .att.ok { color: var(--ok); border-color: var(--ok); }
  .att.bad { color: var(--bad); border-color: var(--bad); }
  .att.sel { background: var(--accent); color: #0e1116; border-color: var(--accent); }
  .prompt { padding: 10px 12px 4px; white-space: pre-wrap; }
  .prompt .cat { color: var(--dim); font-size: 11px; text-transform: uppercase;
                 letter-spacing: .5px; display: block; margin-bottom: 3px; }
  .render { padding: 8px 12px; }
  .render img { width: 100%; border-radius: 6px; border: 1px solid var(--line);
                background: #fff; cursor: zoom-in; display: block; }
  .render .none { color: var(--dim); font-style: italic; padding: 26px 0; text-align: center;
                  border: 1px dashed var(--line); border-radius: 6px; }
  .note { padding: 0 12px 8px; color: var(--dim); font-size: 12.5px; }
  .note.bad { color: var(--bad); }
  details.prog { border-top: 1px solid var(--line); }
  details.prog summary { padding: 7px 12px; cursor: pointer; color: var(--dim); font-size: 12.5px;
                         user-select: none; }
  details.prog summary:hover { color: var(--text); }
  details.prog pre { margin: 0; padding: 10px 12px; overflow: auto; max-height: 420px;
                     background: #0d1015; font-size: 12px; line-height: 1.5;
                     font-family: ui-monospace, monospace; white-space: pre; }
  #empty { padding: 40px; color: var(--dim); text-align: center; }
</style>
</head>
<body>
<header>
  <div class="head-row">
    <h1>PartCraft eval — live</h1>
    <span class="stat">cases <b id="s-total">–</b></span>
    <span class="stat">done <b class="ok" id="s-done">–</b></span>
    <span class="stat">generating <b class="gen" id="s-gen">–</b></span>
    <span class="stat">executed <b id="s-exec">–</b></span>
    <span class="stat">failed <b class="bad" id="s-fail">–</b></span>
    <span class="stat">renders <b id="s-png">–</b></span>
    <span id="age"></span>
  </div>
  <div id="arms"></div>
  <div id="filters">
    <input type="search" id="f-search" placeholder="search prompt or case id…">
    <label>status <select id="f-status">
      <option value="">all</option><option>done</option><option>generating</option>
      <option>failed</option><option value="executed">executed</option></select></label>
    <label>family <select id="f-family"><option value="">all</option></select></label>
    <label>tier <select id="f-tier"><option value="">all</option></select></label>
    <span class="count" id="f-count"></span>
  </div>
</header>
<div id="grid"></div>
<div id="empty" hidden>no cases match</div>
<script>
const POLL_MS = 4000;
let currentArm = null;
let arms = [];
let state = null;
let expanded = new Set();
let selected = {};
let scrollY = 0;
let limit = 3000;

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, c =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function attemptClass(a) {
  if (a.execution_ok === true) return "ok";
  if (a.execution_ok === false) return "bad";
  if (a.error) return "bad";
  return "";
}

function fmtNum(x, digits) {
  return x == null || !isFinite(x) ? "—" : Number(x).toFixed(digits);
}

function cardHTML(c) {
  const atts = c.attempts.map(a => {
    const sel = selected[c.case_id] === a.index ? " sel" : "";
    const title = "attempt " + a.index +
      (a.execution_ok === true ? " · executed" : a.error ? " · " + a.error : "");
    return `<button class="att ${attemptClass(a)}${sel}" data-case="${esc(c.case_id)}"
      data-att="${a.index}" title="${esc(title)}">A${a.index}</button>`;
  }).join("");
  const selIdx = selected[c.case_id];
  const shown = c.attempts.find(a => a.index === selIdx) || c.attempts[c.attempts.length - 1];
  const badge = c.failed ? "failed" : c.status;
  const fresh = c.fresh ? " fresh" : "";
  const imgUrl = shown && (shown.img_url || shown.svg_url);
  const render = imgUrl
    ? `<div class="render"><a href="${esc(imgUrl)}" target="_blank">
         <img src="${esc(imgUrl)}" loading="lazy" alt="render"></a></div>`
    : `<div class="render"><div class="none">${c.status === "pending" ? "waiting for first attempt…" : "no render yet"}</div></div>`;
  let note = "";
  if (shown) {
    const bits = [];
    if (shown.bbox) bits.push("bbox " + shown.bbox.map(v => fmtNum(v, 1)).join(" × ") + " mm");
    if (shown.volume_cm3 != null) bits.push("volume " + fmtNum(shown.volume_cm3, 1) + " cm³");
    if (shown.watertight === true) bits.push("watertight");
    if (shown.print_ready === true) bits.push("print-ready");
    else if (shown.print_ready === false) bits.push("not print-ready");
    if (bits.length) note += `<div class="note">${esc(bits.join(" · "))}</div>`;
    const err = shown.error || shown.execution_error;
    if (err) note += `<div class="note bad">${esc(err)}</div>`;
  }
  const progOpen = expanded.has(c.case_id);
  const progSrc = shown ? `/api/program?arm=${encodeURIComponent(currentArm)}&case=${esc(c.case_id)}&att=${shown.index}` : "";
  return `<div class="card${fresh}" data-case="${esc(c.case_id)}">
    <div class="card-head">
      <span class="case-id">${esc(c.case_id)}</span>
      <span class="badge ${badge}">${badge}</span>
      <span class="attempts">${atts}</span>
    </div>
    <div class="prompt">${c.family || c.tier != null ? `<span class="cat">${esc(c.family || "")}${c.tier != null ? " · tier " + esc(c.tier) : ""} · ${esc(c.prompt_style || "")}</span>` : ""}${esc(c.prompt || "(prompt not found)")}</div>
    ${render}
    ${note}
    <details class="prog" ${progOpen ? "open" : ""} data-case="${esc(c.case_id)}">
      <summary>${shown ? "program (attempt " + shown.index + ")" : "program"}</summary>
      <pre>${progSrc ? "" : "…"}</pre>
    </details>
  </div>`;
}

async function loadProgram(details) {
  const pre = details.querySelector("pre");
  if (pre.dataset.loaded) return;
  const caseId = details.dataset.case;
  const c = state?.cases?.find(x => x.case_id === caseId);
  const selIdx = selected[caseId];
  const shown = c?.attempts?.find(a => a.index === selIdx) || c?.attempts?.at(-1);
  if (!shown) { pre.textContent = "(no program yet)"; pre.dataset.loaded = "1"; return; }
  const res = await fetch(`/api/program?arm=${encodeURIComponent(currentArm)}&case=${encodeURIComponent(caseId)}&att=${shown.index}`);
  pre.textContent = res.ok ? await res.text() : `(could not load: HTTP ${res.status})`;
  pre.dataset.loaded = "1";
}

function matches(c) {
  const q = document.getElementById("f-search").value.trim().toLowerCase();
  const st = document.getElementById("f-status").value;
  const fam = document.getElementById("f-family").value;
  const tier = document.getElementById("f-tier").value;
  if (st === "executed") { if (!c.executed) return false; }
  else if (st === "failed") { if (!c.failed) return false; }
  else if (st && c.status !== st) return false;
  if (fam && c.family !== fam) return false;
  if (tier && String(c.tier) !== tier) return false;
  if (q && !(c.case_id.toLowerCase().includes(q) || (c.prompt || "").toLowerCase().includes(q)))
    return false;
  return true;
}

function renderArms() {
  const el = document.getElementById("arms");
  el.innerHTML = arms.map(r => `
    <button class="arm-tab${r.name === currentArm ? " active" : ""}" data-arm="${esc(r.name)}">
      <span class="dot${r.live ? " live" : ""}"></span>${esc(r.name)}
      <span class="n">${r.case_dirs} cases${r.done ? " · " + r.done + " done" : ""}${r.source === "box" ? " · box" : ""}</span>
    </button>`).join("");
  el.querySelectorAll(".arm-tab").forEach(btn => btn.addEventListener("click", () => {
    if (btn.dataset.arm === currentArm) return;
    currentArm = btn.dataset.arm;
    expanded = new Set(); selected = {};
    renderArms();
    tickState(true);
  }));
}

function setOptions(id, values) {
  const sel = document.getElementById(id);
  const cur = sel.value;
  sel.innerHTML = `<option value="">all</option>` +
    values.map(v => `<option${v === cur ? " selected" : ""}>${esc(v)}</option>`).join("");
}

function fillFilterOptions(cases) {
  setOptions("f-family",
    [...new Set(cases.map(c => c.family).filter(Boolean))].sort());
  setOptions("f-tier",
    [...new Set(cases.map(c => c.tier).filter(v => v != null))].sort()
      .map(v => String(v)));
}

function render() {
  const s = state.summary;
  document.getElementById("s-total").textContent = s.case_dirs;
  document.getElementById("s-done").textContent = s.done;
  document.getElementById("s-gen").textContent = s.generating;
  document.getElementById("s-exec").textContent = s.executed;
  document.getElementById("s-fail").textContent = s.failed;
  document.getElementById("s-png").textContent = s.renders;
  document.getElementById("age").textContent =
    "updated " + new Date().toLocaleTimeString() +
    (state.run_age ? " · arm age " + state.run_age : "");
  fillFilterOptions(state.cases);
  const visible = state.cases.filter(matches);
  document.getElementById("f-count").textContent =
    visible.length + " of " + state.cases.length + " cases shown";
  document.getElementById("empty").hidden = visible.length > 0;
  const grid = document.getElementById("grid");
  grid.innerHTML = visible.map(cardHTML).join("");
  grid.querySelectorAll("details.prog[open]").forEach(loadProgram);
  grid.querySelectorAll(".att").forEach(btn => btn.addEventListener("click", () => {
    const id = btn.dataset.case;
    selected[id] = Number(btn.dataset.att);
    render();
  }));
  grid.querySelectorAll("details.prog").forEach(d => d.addEventListener("toggle", () => {
    if (d.open) { expanded.add(d.dataset.case); loadProgram(d); }
    else expanded.delete(d.dataset.case);
  }));
  window.scrollTo(0, scrollY);
}

async function tickArms() {
  try {
    const res = await fetch("/api/arms");
    if (res.ok) {
      arms = (await res.json()).arms;
      if (!currentArm || !arms.some(r => r.name === currentArm)) {
        currentArm = arms.find(r => r.live)?.name || arms[0]?.name || null;
      }
      renderArms();
    }
  } catch (e) { /* server restarting */ }
  setTimeout(tickArms, 10000);
}

async function tickState(immediate) {
  if (currentArm) {
    try {
      const res = await fetch(`/api/state?arm=${encodeURIComponent(currentArm)}&limit=${limit}`);
      if (res.ok) { state = await res.json(); render(); }
    } catch (e) { /* keep old DOM */ }
  }
  setTimeout(() => tickState(false), POLL_MS);
}

window.addEventListener("scroll", () => { scrollY = window.scrollY; }, { passive: true });
for (const id of ["f-search", "f-status", "f-family", "f-tier"]) {
  document.getElementById(id).addEventListener("input", () => { if (state) render(); });
}
tickArms().then(() => tickState(true));
</script>
</body>
</html>
"""


def load_cases(paths: list[Path]) -> dict[str, dict]:
    """case_id -> frozen-case metadata (family/tier/prompt_style), files or directories."""
    cases: dict[str, dict] = {}
    files: list[Path] = []
    for path in paths:
        if path.is_dir():
            files.extend(sorted(path.glob("*.jsonl")))
        elif path.is_file():
            files.append(path)
    for path in files:
        with path.open() as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                case_id = row.get("case_id")
                if case_id and str(case_id) not in cases:
                    cases[str(case_id)] = {
                        "prompt": row.get("prompt"),
                        "family": row.get("family"),
                        "tier": row.get("tier"),
                        "prompt_style": row.get("prompt_style"),
                        "category": row.get("category"),
                    }
    return cases


class EvalScanner:
    """Rescans arm directories on demand with a short cache; arms are small (<= a few hundred)."""

    def __init__(self, arms_root: Path, cases: dict[str, dict],
                 box_root: Path | None = None):
        self.arms_root = arms_root
        self.box_root = box_root
        self.cases_meta = cases
        self._lock = threading.Lock()
        self._cache: dict[str, tuple[float, dict]] = {}

    def _arm_dir(self, arm: str) -> Path:
        """Resolve an arm key (``name`` or ``box/name``) to its directory in either root."""
        if arm.startswith("box/") and self.box_root is not None:
            return self.box_root / arm[len("box/"):]
        local = self.arms_root / arm
        if local.is_dir() or self.box_root is None:
            return local
        return self.box_root / arm

    def arms(self) -> list[dict]:
        out: list[dict] = []
        now = time.time()
        roots: list[tuple[Path, str, str]] = [(self.arms_root, "", "local")]
        if self.box_root is not None:
            roots.append((self.box_root, "box/", "box"))
        seen_plain: set[str] = set()
        for root, prefix, source in roots:
            try:
                entries = list(os.scandir(root))
            except FileNotFoundError:
                continue
            for entry in entries:
                if not entry.is_dir():
                    continue
                key = prefix + entry.name if entry.name in seen_plain else entry.name
                seen_plain.add(entry.name)
                runs_dir = Path(entry.path) / "runs"
                try:
                    stat = entry.stat()
                    case_names = [n for n in os.listdir(runs_dir) if not n.startswith(".")] \
                        if runs_dir.is_dir() else []
                except OSError:
                    continue
                done = 0
                latest = 0.0
                for name in case_names:
                    case_dir = runs_dir / name
                    curation = case_dir / "curation.json"
                    try:
                        latest = max(latest, case_dir.stat().st_mtime)
                    except OSError:
                        continue
                    if _read_json(curation, {}).get("complete"):
                        done += 1
                out.append({
                    "name": key,
                    "source": source,
                    "case_dirs": len(case_names),
                    "done": done,
                    "live": now - max(stat.st_mtime, latest) < LIVE_WINDOW_S,
                    "last_activity": max(stat.st_mtime, latest),
                })
        out.sort(key=lambda r: r["last_activity"], reverse=True)
        return out

    def state(self, arm: str, limit: int) -> dict:
        with self._lock:
            cached = self._cache.get(arm)
            if cached and time.time() - cached[0] < STATE_CACHE_S:
                return cached[1]
        state = self._scan(arm, limit)
        with self._lock:
            self._cache[arm] = (time.time(), state)
        return state

    def _scan(self, arm: str, limit: int) -> dict:
        cases: list[dict] = []
        totals = {"done": 0, "generating": 0, "pending": 0,
                  "executed": 0, "attempts": 0, "renders": 0}
        runs_dir = self._arm_dir(arm) / "runs"
        try:
            entries = list(os.scandir(runs_dir))
        except FileNotFoundError:
            entries = []
        for entry in entries:
            if not entry.is_dir():
                continue
            case = self._scan_case(arm, entry)
            totals[case["status"]] = totals.get(case["status"], 0) + 1
            totals["attempts"] += len(case["attempts"])
            totals["renders"] += sum(1 for a in case["attempts"] if a.get("img_url"))
            if case["executed"]:
                totals["executed"] += 1
            cases.append(case)
        cases.sort(key=lambda c: c["last_activity"], reverse=True)
        failed = sum(1 for c in cases if c["failed"])
        return {
            "arm": arm,
            "summary": {
                "case_dirs": len(cases),
                "done": totals["done"],
                "generating": totals["generating"],
                "pending": totals["pending"],
                "executed": totals["executed"],
                "failed": failed,
                "attempts": totals["attempts"],
                "renders": totals["renders"],
            },
            "run_age": "",
            "cases": cases[:limit],
        }

    def _scan_case(self, arm: str, entry: os.DirEntry) -> dict:
        case_id = entry.name
        case_dir = Path(entry.path)
        last_activity = entry.stat().st_mtime

        attempt_rows = _read_jsonl(case_dir / "attempts.jsonl")
        curation = _read_json(case_dir / "curation.json", {})
        complete = bool(curation.get("complete"))
        meta = self.cases_meta.get(case_id, {})

        attempts: list[dict] = []
        seen_indexes: set[int] = set()
        for row in attempt_rows:
            index = row.get("attempt")
            if not isinstance(index, int):
                continue
            seen_indexes.add(index)
            attempts.append(self._attempt_view(arm, case_id, case_dir, row))
        attempts.sort(key=lambda a: a["index"])

        executed = any(a.get("execution_ok") for a in attempts)
        if complete:
            status = "done"
        elif attempts:
            status = "generating"
        else:
            status = "pending"
        failed = bool(complete and attempts and not executed)
        # An attempts.jsonl row may lag curation.json by one write; a complete case with no
        # parseable attempts is failed evidence-wise (its attempts all errored pre-record).
        failed = failed or bool(complete and not attempts)

        prompt = None
        for row in attempt_rows:
            if row.get("prompt"):
                prompt = str(row["prompt"])
                break
        if not prompt:
            prompt = meta.get("prompt")

        return {
            "case_id": case_id,
            "prompt": prompt,
            "family": meta.get("family") or curation.get("family"),
            "tier": meta.get("tier"),
            "prompt_style": meta.get("prompt_style"),
            "category": meta.get("category"),
            "status": status,
            "executed": executed,
            "failed": failed,
            "fresh": last_activity > time.time() - LIVE_WINDOW_S,
            "last_activity": last_activity,
            "attempts": attempts,
            "_seen": seen_indexes,
        }

    def _attempt_view(self, arm: str, case_id: str, case_dir: Path, row: dict) -> dict:
        index = int(row["attempt"])
        execution = row.get("execution") if isinstance(row.get("execution"), dict) else {}
        measurement = execution.get("measurement") or {}
        bbox = measurement.get("bbox_mm") or {}
        bbox_list = None
        if isinstance(bbox, dict) and all(bbox.get(k) is not None for k in ("x", "y", "z")):
            bbox_list = [bbox["x"], bbox["y"], bbox["z"]]
        elif isinstance(bbox, list) and len(bbox) == 3:
            bbox_list = bbox
        volume = measurement.get("volume_mm3")

        run_id = row.get("run_id")
        svg_url = None
        png_url = None
        if run_id:
            run_dir = case_dir / "runs" / str(run_id)
            # Current attempts render the PNG montage natively; older ones only have the
            # labelled SVG until the backfill sweep draws their part.png from part.step.
            if (run_dir / "part.png").is_file():
                png_url = f"/files/{arm}/runs/{case_id}/runs/{run_id}/part.png"
            elif (run_dir / "part.svg").is_file():
                svg_url = f"/files/{arm}/runs/{case_id}/runs/{run_id}/part.svg"

        error = _error_text(row.get("error"))
        execution_error = _error_text(execution.get("error"))
        return {
            "index": index,
            "run_id": run_id,
            "svg_url": svg_url,
            "png_url": png_url,
            "img_url": png_url or svg_url,
            "execution_ok": execution.get("ok") if execution else None,
            "error": error,
            "execution_error": execution_error,
            "bbox": bbox_list,
            "volume_cm3": (volume / 1000.0 if isinstance(volume, (int, float)) else None),
            "watertight": measurement.get("watertight"),
            "print_ready": row.get("print_verdict"),
        }

    def program(self, arm: str, case_id: str, index: int) -> str | None:
        rows = _read_jsonl(self._arm_dir(arm) / "runs" / case_id / "attempts.jsonl")
        for row in rows:
            if row.get("attempt") == index and row.get("program"):
                return str(row["program"])
        return None


def _error_text(error) -> str | None:
    if not error:
        return None
    if isinstance(error, str):
        return error
    if isinstance(error, dict):
        code = error.get("code")
        message = error.get("message") or error.get("stage") or ""
        return f"{code}: {message}" if code else str(message or error)
    return str(error)


def _read_json(path: Path, default):
    try:
        with path.open() as handle:
            return json.load(handle)
    except (OSError, json.JSONDecodeError):
        return default


def _read_jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    try:
        with path.open() as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(row, dict):
                    rows.append(row)
    except OSError:
        pass
    return rows


class Handler(BaseHTTPRequestHandler):
    scanner: EvalScanner

    def log_message(self, fmt: str, *args) -> None:  # keep stdout quiet
        pass

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)
        if parsed.path == "/":
            self._send(200, PAGE.encode(), CONTENT_TYPES[".html"])
            return
        if parsed.path == "/api/arms":
            try:
                payload = {"arms": self.scanner.arms()}
            except Exception as error:
                payload = {"arms": [], "error": str(error)}
            self._send(200, json.dumps(payload).encode(), "application/json")
            return
        if parsed.path == "/api/state":
            arm = (query.get("arm") or [""])[0]
            limit = DEFAULT_LIMIT
            try:
                limit = max(1, min(5000, int((query.get("limit") or [""])[0])))
            except ValueError:
                pass
            try:
                state = self.scanner.state(arm, limit) if arm else {"summary": {}, "cases": []}
            except Exception as error:  # surface scan failures instead of hanging the page
                state = {"summary": {}, "run_age": "", "cases": [], "error": str(error)}
            # The per-case scratch set is internal bookkeeping, never page payload.
            for case in state.get("cases", []):
                case.pop("_seen", None)
            self._send(200, json.dumps(state).encode(), "application/json")
            return
        if parsed.path == "/api/program":
            arm = (query.get("arm") or [""])[0]
            case_id = (query.get("case") or [""])[0]
            try:
                index = int((query.get("att") or [""])[0])
            except ValueError:
                index = -1
            program = self.scanner.program(arm, case_id, index) if arm and case_id else None
            if program is None:
                self._send(404, b"no program", "text/plain")
            else:
                self._send(200, program.encode(), CONTENT_TYPES[".py"])
            return
        if parsed.path.startswith("/files/"):
            self._send_file(unquote(parsed.path[len("/files/"):]))
            return
        self._send(404, b"not found", "text/plain")

    def _send_file(self, relative: str) -> None:
        # Resolve lexically, without touching the filesystem: resolve() stats the path, and a
        # failed stat silently normalises into a wrong path that then fails the parent check.
        # Plain-named arms may live in either root (local wins, mirroring _arm_dir); a "box/"
        # prefix pins the mirrored root for names that collide between the two machines.
        roots = [self.scanner.arms_root.resolve()]
        path = relative
        if relative.startswith("box/") and self.scanner.box_root is not None:
            roots = [self.scanner.box_root.resolve()]
            path = relative[len("box/"):]
        elif self.scanner.box_root is not None:
            roots.append(self.scanner.box_root.resolve())
        target = None
        for root in roots:
            candidate = Path(os.path.normpath(root / path))
            if candidate.is_file() and root in candidate.parents:
                target = candidate
                break
        if target is None:
            self._send(404, b"not found", "text/plain")
            return
        content_type = CONTENT_TYPES.get(target.suffix, "application/octet-stream")
        try:
            self._send(200, target.read_bytes(), content_type)
        except OSError:
            self._send(500, b"read error", "text/plain")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arms-root", type=Path, default=Path("results/arms"))
    parser.add_argument("--arms-root-box", type=Path, default=None,
                        help="mirrored arms root from another machine (served as box/<arm>)")
    parser.add_argument("--cases", type=Path, nargs="+", default=[],
                        help="frozen case JSONL files/dirs for family/tier metadata")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    args = parser.parse_args()

    arms_root = args.arms_root.resolve()
    if not arms_root.is_dir():
        parser.error(f"arms root does not exist: {arms_root}")

    Handler.scanner = EvalScanner(
        arms_root, load_cases([p.resolve() for p in args.cases]),
        args.arms_root_box.resolve() if args.arms_root_box else None)
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"live eval dashboard on http://{args.host}:{args.port} "
          f"watching {arms_root}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
