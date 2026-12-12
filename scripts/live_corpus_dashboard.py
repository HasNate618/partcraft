"""Live dashboard for running and finished pretrial_teacher.py corpus runs.

Scans a runs root (one directory per run, one subdirectory per case inside each run,
attempt-N.* files appearing as the agent loop produces them) and serves a single HTML page
with a run selector, filters, and cards showing each case's prompt and its latest 4-view
render, newest activity first, refreshed by polling. Stdlib only, so it can run anywhere
python3 exists, next to the runs it watches::

    python3 scripts/live_corpus_dashboard.py \
        --runs-root results/runs \
        --prompts data/cases/v2_bank_ds.jsonl data/cases/v2_bank_rest.jsonl \
        --port 8790

The manifest.jsonl and case.json files are written at the end of a run, so this dashboard
deliberately reads the per-case attempt files instead: a case is "done" once case.json
exists, "generating" once any attempt file exists, and "pending" while its directory is
still empty. A run counts as live when its directory changed in the last two minutes.
"""

# This file is one HTML document, with its CSS and JS, held in Python strings. A 100-column
# limit has no meaning inside them and splitting a template literal would change what it
# renders, so the line-length rule is off for this file only.
# ruff: noqa: E501

from __future__ import annotations

import argparse
import json
import os
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

ATTEMPT_FILE_RE = re.compile(r"^attempt-(\d+)\.(py|png|stl|step|gcode|svg|verdict\.json)$")
DEFAULT_PORT = 8790
DEFAULT_LIMIT = 3000
LIVE_WINDOW_S = 120
STATE_CACHE_S = 1.5

CONTENT_TYPES = {
    ".png": "image/png",
    ".json": "application/json",
    ".py": "text/plain; charset=utf-8",
    ".txt": "text/plain; charset=utf-8",
    ".svg": "image/svg+xml",
    ".html": "text/html; charset=utf-8",
}

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PartCraft corpus — live</title>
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
  #runs { display: flex; flex-wrap: wrap; gap: 6px; padding-bottom: 8px; }
  .run-tab { font: inherit; font-size: 13px; padding: 4px 12px; border-radius: 8px 8px 0 0;
             border: 1px solid var(--line); border-bottom: none; background: var(--panel2);
             color: var(--dim); cursor: pointer; }
  .run-tab:hover { color: var(--text); }
  .run-tab.active { background: var(--bg); color: var(--text); border-color: var(--accent); }
  .run-tab .dot { display: inline-block; width: 7px; height: 7px; border-radius: 50%;
                  background: var(--dim); margin-right: 6px; vertical-align: 1px; }
  .run-tab .dot.live { background: var(--gen); }
  .run-tab .n { color: var(--dim); font-size: 11px; margin-left: 6px; }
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
  .verdict { padding: 0 12px 8px; color: var(--dim); font-size: 12.5px; }
  .verdict .pass { color: var(--ok); } .verdict .fail { color: var(--bad); }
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
    <h1>PartCraft corpus — live</h1>
    <span class="stat"><span id="l-total">cases</span> <b id="s-total">–</b></span>
    <span class="stat"><span id="l-done">done</span> <b class="ok" id="s-done">–</b></span>
    <span class="stat"><span id="l-gen">generating</span> <b class="gen" id="s-gen">–</b></span>
    <span class="stat"><span id="l-fail">failed</span> <b class="bad" id="s-fail">–</b></span>
    <span class="stat">attempts <b id="s-att">–</b></span>
    <span class="stat">renders <b id="s-png">–</b></span>
    <span id="age"></span>
  </div>
  <div id="runs"></div>
  <div id="filters">
    <input type="search" id="f-search" placeholder="search prompt or case id…">
    <label>status <select id="f-status">
      <option value="">all</option><option>done</option><option>generating</option>
      <option>pending</option><option>failed</option></select></label>
    <label>category <select id="f-category"><option value="">all</option></select></label>
    <label>style <select id="f-style"><option value="">all</option></select></label>
    <span class="count" id="f-count"></span>
  </div>
</header>
<div id="grid"></div>
<div id="empty" hidden>no cases match</div>
<script>
const POLL_MS = 4000;
let mode = "runs";
let currentRun = null;
let runs = [];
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
  if (a.verdict && a.verdict.pass === false) return "bad";
  if (a.passes === true) return "ok";
  if (a.passes === false) return "bad";
  if (a.png || a.stl || a.step) return "ok";
  if (a.py) return "bad";
  return "";
}

function cardHTML(c) {
  const atts = c.attempts.map(a => {
    const sel = selected[c.case_id] === a.index ? " sel" : "";
    return `<button class="att ${attemptClass(a)}${sel}" data-case="${esc(c.case_id)}"
      data-att="${a.index}" title="attempt ${a.index}${a.passes === true ? " · gate pass" : a.passes === false ? " · gate fail" : (a.stl || a.step) ? " · executed" : ""}${a.png ? " · rendered" : ""}">A${a.index}</button>`;
  }).join("");
  const selIdx = selected[c.case_id];
  const shown = c.attempts.find(a => a.index === selIdx)
    || c.attempts.find(a => a.index === c.primary)
    || c.attempts.filter(a => a.png).at(-1)
    || c.attempts[c.attempts.length - 1];
  const badge = c.failed ? "failed" : c.passed ? "done" : c.status;
  const badgeLabel = c.failed ? "failed" : c.passed ? "passed" : c.status;
  const fresh = c.fresh ? " fresh" : "";
  const verdict = shown && shown.verdict ? `
    <div class="verdict">judge: <span class="${shown.verdict.pass ? "pass" : "fail"}">${shown.verdict.pass ? "pass" : "fail"}</span>
      ${shown.verdict.brief_critique ? "— " + esc(shown.verdict.brief_critique) : ""}</div>` : "";
  const render = shown && shown.png
    ? `<div class="render"><a href="${esc(shown.png_url)}" target="_blank">
         <img src="${esc(shown.png_url)}" loading="lazy" alt="render"></a></div>`
    : `<div class="render"><div class="none">${c.status === "pending" ? "waiting for first attempt…" : shown && (shown.stl || shown.step) ? "no render yet — sweep is filling this in" : "no render yet"}</div></div>`;
  const progOpen = expanded.has(c.case_id);
  const progSrc = shown && (shown.program_url || shown.py) ? (shown.program_url || `/files/${esc(currentRun)}/${esc(c.case_id)}/${esc(shown.py)}`) : "";
  return `<div class="card${fresh}" data-case="${esc(c.case_id)}">
    <div class="card-head">
      <span class="case-id">${esc(c.case_id)}</span>
      <span class="badge ${badge}">${badgeLabel}</span>
      <span class="attempts">${atts}</span>
    </div>
    <div class="prompt">${c.category ? `<span class="cat">${esc(c.category)} · ${esc(c.prompt_style || "")}</span>` : ""}${esc(c.prompt || "(prompt not found)")}</div>
    ${render}
    ${verdict}
    <details class="prog" ${progOpen ? "open" : ""} data-case="${esc(c.case_id)}">
      <summary>${shown && shown.py ? "program (attempt " + shown.index + ")" : "program"}</summary>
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
  const shown = c?.attempts?.find(a => a.index === selIdx)
    || c?.attempts?.find(a => a.index === c.primary)
    || c?.attempts?.filter(a => a.png).at(-1)
    || c?.attempts?.at(-1);
  if (!shown || !(shown.program_url || shown.py)) { pre.textContent = "(no program yet)"; pre.dataset.loaded = "1"; return; }
  const url = shown.program_url || `/files/${currentRun}/${caseId}/${shown.py}`;
  const res = await fetch(url);
  pre.textContent = res.ok ? await res.text() : `(could not load: HTTP ${res.status})`;
  pre.dataset.loaded = "1";
}

function matches(c) {
  const q = document.getElementById("f-search").value.trim().toLowerCase();
  const st = document.getElementById("f-status").value;
  const cat = document.getElementById("f-category").value;
  const sty = document.getElementById("f-style").value;
  if (st === "rendered" && !c.has_render) return false;
  if (st === "unrendered" && c.has_render) return false;
  if (st && st !== "rendered" && st !== "unrendered" &&
      (st === "failed" ? !c.failed : c.status !== st)) return false;
  if (cat && c.category !== cat) return false;
  if (sty && c.prompt_style !== sty) return false;
  if (q && !(c.case_id.toLowerCase().includes(q) || (c.prompt || "").toLowerCase().includes(q)))
    return false;
  return true;
}

function renderRuns() {
  const el = document.getElementById("runs");
  el.innerHTML = runs.map(r => `
    <button class="run-tab${r.name === currentRun ? " active" : ""}" data-run="${esc(r.name)}">
      <span class="dot${r.live ? " live" : ""}"></span>${esc(r.name)}
      <span class="n">${r.case_dirs} cases${r.done ? " · " + r.done + " done" : ""}</span>
    </button>`).join("");
  el.querySelectorAll(".run-tab").forEach(btn => btn.addEventListener("click", () => {
    if (btn.dataset.run === currentRun) return;
    currentRun = btn.dataset.run;
    expanded = new Set(); selected = {};
    renderRuns();
    tickState(true);
  }));
}

function fillFilterOptions(cases) {
  if (mode === "merged") {
    const runs = [...new Set(cases.map(c => c.category).filter(Boolean))].sort();
    const models = [...new Set(cases.map(c => c.prompt_style).filter(Boolean))].sort();
    setOptions("f-category", runs, "all runs");
    setOptions("f-style", models, "all teachers");
    return;
  }
  const cats = [...new Set(cases.map(c => c.category).filter(Boolean))].sort();
  const sty = [...new Set(cases.map(c => c.prompt_style).filter(Boolean))].sort();
  setOptions("f-category", cats, "all");
  setOptions("f-style", sty, "all");
}

function setOptions(id, values, allLabel) {
  const sel = document.getElementById(id);
  const cur = sel.value;
  sel.innerHTML = `<option value="">${esc(allLabel)}</option>` +
    values.map(v => `<option${v === cur ? " selected" : ""}>${esc(v)}</option>`).join("");
}

function render() {
  const s = state.summary;
  document.getElementById("s-total").textContent = s.case_dirs;
  document.getElementById("s-done").textContent = s.done;
  document.getElementById("s-gen").textContent = s.generating;
  document.getElementById("s-fail").textContent = s.failed;
  document.getElementById("s-att").textContent = s.attempts;
  document.getElementById("s-png").textContent = s.renders;
  if (mode === "merged") {
    document.getElementById("l-total").textContent = "rows";
    document.getElementById("l-done").textContent = "rendered";
    document.getElementById("l-gen").textContent = "missing render";
    document.getElementById("l-fail").textContent = "gate failed";
    document.getElementById("s-done").textContent = s.rendered;
    document.getElementById("s-gen").textContent = s.case_dirs - s.rendered;
    document.getElementById("s-png").textContent = s.rendered;
  }
  document.getElementById("age").textContent =
    "updated " + new Date().toLocaleTimeString() +
    (state.run_age ? " · run age " + state.run_age : "");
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

async function tickRuns() {
  if (mode === "merged") return;
  try {
    const res = await fetch("/api/runs");
    if (res.ok) {
      runs = (await res.json()).runs;
      if (!currentRun || !runs.some(r => r.name === currentRun)) {
        currentRun = runs.find(r => r.live)?.name || runs[0]?.name || null;
      }
      renderRuns();
    }
  } catch (e) { /* server restarting */ }
  setTimeout(tickRuns, 10000);
}

async function tickState(immediate) {
  if (mode === "merged" || currentRun) {
    const url = mode === "merged"
      ? `/api/state?limit=${limit}`
      : `/api/state?run=${encodeURIComponent(currentRun)}&limit=${limit}`;
    try {
      const res = await fetch(url);
      if (res.ok) { state = await res.json(); render(); }
    } catch (e) { /* keep old DOM */ }
  }
  setTimeout(() => tickState(false), POLL_MS);
}

window.addEventListener("scroll", () => { scrollY = window.scrollY; }, { passive: true });
for (const id of ["f-search", "f-status", "f-category", "f-style"]) {
  document.getElementById(id).addEventListener("input", () => { if (state) render(); });
}
(async function boot() {
  try {
    const res = await fetch("/api/mode");
    if (res.ok) mode = (await res.json()).mode || "runs";
  } catch (e) { /* default to runs */ }
  if (mode === "merged") {
    document.getElementById("runs").hidden = true;
    document.querySelector("h1").textContent = "PartCraft corpus — merged";
    document.getElementById("f-status").innerHTML =
      '<option value="">all</option><option value="rendered">rendered</option>' +
      '<option value="unrendered">missing render</option><option value="failed">gate failed</option>';
    document.querySelector('[data-legacy-stats]')?.remove();
  }
  tickRuns().then(() => tickState(true));
})();
</script>
</body>
</html>
"""


def load_prompts(paths: list[Path]) -> dict[str, dict[str, str]]:
    """case_id -> prompt metadata, merged from every JSONL given (files or directories)."""
    prompts: dict[str, dict[str, str]] = {}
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
                if case_id and str(case_id) not in prompts:
                    prompts[str(case_id)] = {
                        "prompt": str(row.get("prompt", "")),
                        "category": str(row.get("category", "")),
                        "prompt_style": str(row.get("prompt_style", "")),
                    }
    return prompts


def _final_program(row: dict) -> str:
    """The program from the row's last ``build`` call, which is what the run kept."""
    program = ""
    for message in row.get("messages") or []:
        for call in message.get("tool_calls") or []:
            function = call.get("function") or {}
            if function.get("name") != "build":
                continue
            try:
                arguments = json.loads(function.get("arguments") or "{}")
            except json.JSONDecodeError:
                continue
            if arguments.get("program"):
                program = str(arguments["program"])
    return program


class MergedCorpus:
    """The merged training file as a single flat list, with renders read from their own tree.

    ``data/sft/corpus-v2.jsonl`` is already the union of every teacher run, so there is no run
    dimension left to pick between: one card per training row, its render looked up in the
    ``--renders`` tree that ``build_merged_corpus_view.py`` fills from the exported STEP files.
    """

    def __init__(self, corpus: Path, renders: Path, runs_root: Path, mirror: Path | None):
        self.corpus = corpus
        self.renders = renders
        self.runs_root = runs_root
        self.mirror = mirror
        self._lock = threading.Lock()
        self._cache: tuple[float, dict] | None = None
        self._rows: list[dict] = []
        self._programs: dict[tuple[str, int], Path] = {}
        self._load()

    def _load(self) -> None:
        for line in self.corpus.open():
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            case_id = str(row.get("case_id"))
            source_run = str(row.get("source_run") or "")
            directory = self._case_dir(source_run, case_id)
            attempts: dict[int, dict] = {}
            primary: int | None = None
            if directory is not None:
                wanted = _final_program(row).strip()
                # Only an attempt with an exported STEP can ever be drawn, so the primary card
                # is chosen inside that set; a final build whose export is missing would
                # otherwise sit on an empty cell while a renderable earlier attempt exists.
                drawable = {int(p.stem.split("-", 1)[1])
                            for p in directory.glob("attempt-*.step")
                            if p.stem.split("-", 1)[1].isdigit()}
                for script in directory.glob("attempt-*.py"):
                    try:
                        index = int(script.stem.split("-", 1)[1])
                    except (IndexError, ValueError):
                        continue
                    attempts[index] = {"index": index}
                    self._programs[(case_id, index)] = script
                    if wanted and primary is None and index in drawable:
                        try:
                            if script.read_text().strip() == wanted:
                                primary = index
                        except OSError:
                            pass
                if primary is None and drawable:
                    primary = max(drawable)
            self._rows.append({
                "case_id": case_id,
                "prompt": row.get("prompt"),
                "source_run": source_run,
                "teacher_model": row.get("teacher_model"),
                "failing_checks": [str(c) for c in (row.get("failing_checks") or [])],
                "tokens": row.get("conversation_tokens_estimate"),
                "primary": primary,
                "attempts": [attempts[i] for i in sorted(attempts)],
            })

    def _case_dir(self, run: str, case_id: str) -> Path | None:
        for base in (self.runs_root, self.mirror):
            if base is None:
                continue
            candidate = base / run / case_id
            # An empty directory from a run that never got past the prompt is not geometry:
            # keep looking, since the mirror may hold the same case with its exports.
            if candidate.is_dir() and any(candidate.glob("attempt-*.py")):
                return candidate
        return None

    def state(self, limit: int) -> dict:
        with self._lock:
            if self._cache and time.time() - self._cache[0] < STATE_CACHE_S:
                return self._cache[1]
        cases: list[dict] = []
        rendered = 0
        for row in self._rows:
            render_dir = self.renders / row["case_id"]
            attempts = []
            for attempt in row["attempts"]:
                png = render_dir / f"attempt-{attempt['index']}.png"
                png_name = png.name if png.is_file() else None
                attempts.append({
                    **attempt,
                    "png": png_name,
                    "png_url": (f"/merged/{row['case_id']}/{png_name}"
                                if png_name else None),
                    "program_url": f"/api/program?case={row['case_id']}&att={attempt['index']}",
                })
            has_render = any(a["png"] for a in attempts)
            rendered += 1 if has_render else 0
            cases.append({
                "case_id": row["case_id"],
                "prompt": row["prompt"],
                "source_run": row["source_run"],
                "teacher_model": row["teacher_model"],
                "category": row["source_run"],
                "prompt_style": row["teacher_model"],
                "status": "done",
                "passed": not row["failing_checks"],
                "failed": bool(row["failing_checks"]),
                "failing_checks": row["failing_checks"],
                "has_render": has_render,
                "primary": row["primary"],
                "fresh": False,
                "last_activity": 0,
                "attempts": attempts,
            })
        state = {
            "mode": "merged",
            "summary": {
                "case_dirs": len(cases),
                "done": len(cases),
                "generating": 0,
                "pending": sum(1 for c in cases if not c["attempts"]),
                "failed": sum(1 for c in cases if c["failed"]),
                "rendered": rendered,
                "attempts": sum(len(c["attempts"]) for c in cases),
                "renders": rendered,
            },
            "run_age": "",
            "cases": cases[:limit],
        }
        with self._lock:
            self._cache = (time.time(), state)
        return state

    def program(self, case_id: str, index: int | None) -> Path | None:
        if index is None:
            for row in self._rows:
                if row["case_id"] == case_id:
                    index = row["primary"]
                    break
        key = (case_id, index)
        if key in self._programs:
            return self._programs[key]
        candidates = sorted(k[1] for k in self._programs if k[0] == case_id)
        return self._programs[(case_id, candidates[-1])] if candidates else None


class Scanner:
    """Rescans run directories on demand with a short cache; cheap for a few thousand cases."""

    def __init__(self, runs_root: Path, prompts: dict[str, dict[str, str]]):
        self.runs_root = runs_root
        self.prompts = prompts
        self._lock = threading.Lock()
        self._cache: dict[str, tuple[float, dict]] = {}

    def runs(self) -> list[dict]:
        out: list[dict] = []
        try:
            entries = list(os.scandir(self.runs_root))
        except FileNotFoundError:
            return out
        now = time.time()
        for entry in entries:
            if not entry.is_dir():
                continue
            try:
                stat = entry.stat()
                names = os.listdir(entry.path)
            except OSError:
                continue
            done = sum(1 for n in names if n == "case.json")
            out.append({
                "name": entry.name,
                "case_dirs": sum(1 for n in names if not n.startswith(".")),
                "done": done,
                "live": now - stat.st_mtime < LIVE_WINDOW_S,
                "last_activity": stat.st_mtime,
            })
        out.sort(key=lambda r: r["last_activity"], reverse=True)
        return out

    def state(self, run: str, limit: int) -> dict:
        with self._lock:
            cached = self._cache.get(run)
            if cached and time.time() - cached[0] < STATE_CACHE_S:
                return cached[1]
        state = self._scan(run, limit)
        with self._lock:
            self._cache[run] = (time.time(), state)
        return state

    def _scan(self, run: str, limit: int) -> dict:
        run_dir = self.runs_root / run
        cases: list[dict] = []
        totals = {"done": 0, "generating": 0, "pending": 0, "failed": 0,
                  "attempts": 0, "renders": 0}
        try:
            entries = list(os.scandir(run_dir))
        except FileNotFoundError:
            entries = []
        manifest_gates = _load_manifest_gates(run_dir)
        for entry in entries:
            if not entry.is_dir():
                continue
            case = self._scan_case(entry, manifest_gates)
            totals[case["status"]] = totals.get(case["status"], 0) + 1
            totals["attempts"] += len(case["attempts"])
            totals["renders"] += sum(1 for a in case["attempts"] if a.get("png"))
            cases.append(case)
        cases.sort(key=lambda c: c["last_activity"], reverse=True)
        failed = sum(1 for c in cases if c["failed"])
        try:
            run_age = _human_age(time.time() - run_dir.stat().st_ctime)
        except OSError:
            run_age = ""
        return {
            "run": run,
            "summary": {
                "case_dirs": len(cases),
                "done": totals["done"],
                "generating": totals["generating"],
                "pending": totals["pending"],
                "failed": failed,
                "attempts": totals["attempts"],
                "renders": totals["renders"],
            },
            "run_age": run_age,
            "cases": cases[:limit],
        }

    def _scan_case(self, entry: os.DirEntry,
                   manifest_gates: dict[str, bool] | None = None) -> dict:
        case_id = entry.name
        attempts: dict[int, dict] = {}
        last_activity = entry.stat().st_mtime
        has_case_json = False
        has_conversation = False
        conversation_path: Path | None = None
        for child in os.scandir(entry.path):
            match = ATTEMPT_FILE_RE.match(child.name)
            if match:
                index = int(match.group(1))
                kind = match.group(2)
                slot = attempts.setdefault(index, {"index": index})
                try:
                    last_activity = max(last_activity, child.stat().st_mtime)
                except OSError:
                    pass
                if kind == "py":
                    slot["py"] = child.name
                elif kind == "png":
                    slot["png"] = child.name
                elif kind == "stl":
                    slot["stl"] = child.name
                elif kind == "step":
                    slot["step"] = child.name
                elif kind == "gcode":
                    slot["gcode"] = child.name
                elif kind == "svg":
                    slot["svg"] = child.name
                elif kind == "verdict.json":
                    verdict = _read_verdict(Path(child.path))
                    if verdict is not None:
                        slot["verdict"] = verdict
            elif child.name == "case.json":
                has_case_json = True
                try:
                    last_activity = max(last_activity, child.stat().st_mtime)
                except OSError:
                    pass
            elif child.name == "conversation.json":
                has_conversation = True
                conversation_path = Path(child.path)
        attempt_list = [attempts[i] for i in sorted(attempts)]
        if has_case_json:
            status = "done"
        elif attempt_list or has_conversation:
            status = "generating"
        else:
            status = "pending"
        # Pass/fail comes from the kernel gate's own recorded verdict, never from whether a
        # montage PNG exists: a run launched with --no-montage (the supervised 64-way run, to
        # keep PIL's GIL from serialising the workers) writes no PNGs at all, and reading that
        # as failure marked every finished case failed. Fallback order: manifest passes_gate,
        # then conversation gate_summary, then "did any attempt export geometry".
        gate_map = (_read_gate_summaries(conversation_path)
                    if conversation_path is not None else {})
        for attempt in attempt_list:
            gate = gate_map.get(attempt["index"])
            if gate:
                attempt.update({k: v for k, v in gate.items() if v is not None})
        passed = failed = False
        if status == "done":
            manifest_pass = (manifest_gates or {}).get(case_id)
            if manifest_pass is not None:
                passed = manifest_pass
                failed = not passed
            elif gate_map:
                passed = any(g.get("passes") for g in gate_map.values())
                failed = not passed
            else:
                passed = any(a.get("stl") or a.get("step") or a.get("png")
                             for a in attempt_list)
                failed = not passed
        meta = self.prompts.get(case_id, {})
        return {
            "case_id": case_id,
            "prompt": meta.get("prompt"),
            "category": meta.get("category"),
            "prompt_style": meta.get("prompt_style"),
            "status": status,
            "passed": passed,
            "failed": failed,
            "fresh": last_activity > time.time() - LIVE_WINDOW_S,
            "last_activity": last_activity,
            "attempts": attempt_list,
        }


def _load_manifest_gates(run_dir: Path) -> dict[str, bool]:
    """case_id -> passes_gate from the run's manifest, for cases it has already recorded."""
    gates: dict[str, bool] = {}
    path = run_dir / "manifest.jsonl"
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
                case_id = row.get("case_id")
                if case_id and "passes_gate" in row:
                    gates[str(case_id)] = bool(row["passes_gate"])
    except OSError:
        pass
    return gates


def _read_gate_summaries(path: Path) -> dict[int, dict]:
    """attempt index -> {executable, passes} from conversation.json's gate_summary."""
    try:
        with path.open() as handle:
            record = json.load(handle)
    except (OSError, json.JSONDecodeError):
        return {}
    summary = record.get("gate_summary") if isinstance(record, dict) else None
    if isinstance(summary, dict):
        summary = [summary]
    out: dict[int, dict] = {}
    for entry in summary or []:
        if not isinstance(entry, dict):
            continue
        index = entry.get("index")
        if isinstance(index, int):
            out[index] = {"executable": entry.get("executable"),
                          "passes": entry.get("passes")}
    return out


def _read_verdict(path: Path) -> dict | None:
    try:
        with path.open() as handle:
            verdict = json.load(handle)
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(verdict, dict):
        return None
    return {
        "pass": verdict.get("pass"),
        "brief_critique": verdict.get("brief_critique"),
    }


def _human_age(seconds: float) -> str:
    seconds = int(seconds)
    hours, rem = divmod(seconds, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{hours}h {minutes}m"
    if minutes:
        return f"{minutes}m {secs}s"
    return f"{secs}s"


class Handler(BaseHTTPRequestHandler):
    scanner: Scanner | None = None
    merged: MergedCorpus | None = None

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
        if parsed.path == "/api/runs":
            try:
                payload = {"runs": self.scanner.runs() if self.scanner else []}
            except Exception as error:
                payload = {"runs": [], "error": str(error)}
            self._send(200, json.dumps(payload).encode(), "application/json")
            return
        if parsed.path == "/api/mode":
            mode = "merged" if self.merged is not None else "runs"
            self._send(200, json.dumps({"mode": mode}).encode(), "application/json")
            return
        if parsed.path == "/api/program":
            if self.merged is None:
                self._send(404, b"not found", "text/plain")
                return
            case_id = (query.get("case") or [""])[0]
            try:
                index = int((query.get("att") or [""])[0])
            except ValueError:
                index = None
            path = self.merged.program(case_id, index)
            if path is None or not path.is_file():
                self._send(404, b"no program", "text/plain")
                return
            try:
                self._send(200, path.read_text().encode(), CONTENT_TYPES[".py"])
            except OSError:
                self._send(500, b"read error", "text/plain")
            return
        if parsed.path == "/api/state":
            run = (query.get("run") or [""])[0]
            limit = DEFAULT_LIMIT
            try:
                limit = max(1, min(5000, int((query.get("limit") or [""])[0])))
            except ValueError:
                pass
            try:
                if self.merged is not None:
                    state = self.merged.state(limit)
                else:
                    state = (self.scanner.state(run, limit) if self.scanner and run
                             else {"summary": {}, "cases": []})
            except Exception as error:  # surface scan failures instead of hanging the page
                state = {"summary": {}, "run_age": "?", "cases": [], "error": str(error)}
            self._send(200, json.dumps(state).encode(), "application/json")
            return
        if parsed.path.startswith("/merged/"):
            if self.merged is None:
                self._send(404, b"not found", "text/plain")
                return
            self._send_file(unquote(parsed.path[len("/merged/"):]), self.merged.renders)
            return
        if parsed.path.startswith("/files/"):
            if self.scanner is None:
                self._send(404, b"not found", "text/plain")
                return
            self._send_file(unquote(parsed.path[len("/files/"):]), self.scanner.runs_root)
            return
        self._send(404, b"not found", "text/plain")

    def _send_file(self, relative: str, root: Path) -> None:
        root = root.resolve()
        # Lexical normalisation only: resolve() stats the filesystem, and a target under a
        # directory this process cannot traverse yet resolves to a wrong path that then
        # fails the parent check -- the file 404s even though it exists (seen on the eval box).
        target = Path(os.path.normpath(root / relative))
        if not target.is_file() or root not in target.parents:
            self._send(404, b"not found", "text/plain")
            return
        content_type = CONTENT_TYPES.get(target.suffix, "application/octet-stream")
        try:
            self._send(200, target.read_bytes(), content_type)
        except OSError:
            self._send(500, b"read error", "text/plain")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs-root", type=Path,
                        help="directory containing one subdirectory per run")
    parser.add_argument("--prompts", type=Path, nargs="+",
                        help="prompt JSONL files and/or directories of them (case_id -> prompt)")
    parser.add_argument("--merged", type=Path,
                        help="merged training JSONL (e.g. data/sft/corpus-v2.jsonl); "
                             "serves one flat list with no run picker")
    parser.add_argument("--renders", type=Path, default=Path("results/merged-renders"),
                        help="render tree written by build_merged_corpus_view.py")
    parser.add_argument("--mirror", type=Path, default=Path("results/merged-geometry"),
                        help="mirrored run trees holding STEP files from another machine")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    args = parser.parse_args()

    if args.merged is None and not args.runs_root:
        parser.error("pass --merged or --runs-root")
    runs_root = args.runs_root.resolve() if args.runs_root else Path("results/runs")
    if not runs_root.is_dir() and args.merged is None:
        parser.error(f"runs root does not exist: {runs_root}")

    server = ThreadingHTTPServer((args.host, args.port), Handler)
    if args.merged is not None:
        corpus = args.merged.resolve()
        if not corpus.is_file():
            parser.error(f"merged corpus does not exist: {corpus}")
        Handler.merged = MergedCorpus(corpus, args.renders.resolve(), runs_root,
                                      args.mirror.resolve() if args.mirror else None)
        rows = len(Handler.merged._rows)
        print(f"merged corpus dashboard on http://{args.host}:{args.port} "
              f"serving {rows} rows from {corpus} "
              f"(renders: {args.renders})", flush=True)
    else:
        prompts = load_prompts([p.resolve() for p in args.prompts])
        Handler.scanner = Scanner(runs_root, prompts)
        print(f"live corpus dashboard on http://{args.host}:{args.port} "
              f"watching {runs_root} with {len(prompts)} prompts", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
