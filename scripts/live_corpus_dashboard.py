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
    <span class="stat">cases <b id="s-total">–</b></span>
    <span class="stat">done <b class="ok" id="s-done">–</b></span>
    <span class="stat">generating <b class="gen" id="s-gen">–</b></span>
    <span class="stat">failed <b class="bad" id="s-fail">–</b></span>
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
  if (a.png) return "ok";
  if (a.py) return "bad";
  return "";
}

function cardHTML(c) {
  const atts = c.attempts.map(a => {
    const sel = selected[c.case_id] === a.index ? " sel" : "";
    return `<button class="att ${attemptClass(a)}${sel}" data-case="${esc(c.case_id)}"
      data-att="${a.index}" title="attempt ${a.index}${a.png ? " · rendered" : ""}${a.py && !a.png ? " · no render" : ""}">A${a.index}</button>`;
  }).join("");
  const selIdx = selected[c.case_id];
  const shown = c.attempts.find(a => a.index === selIdx) || c.attempts[c.attempts.length - 1];
  const badge = c.failed ? "failed" : c.status;
  const fresh = c.fresh ? " fresh" : "";
  const verdict = shown && shown.verdict ? `
    <div class="verdict">judge: <span class="${shown.verdict.pass ? "pass" : "fail"}">${shown.verdict.pass ? "pass" : "fail"}</span>
      ${shown.verdict.brief_critique ? "— " + esc(shown.verdict.brief_critique) : ""}</div>` : "";
  const render = shown && shown.png
    ? `<div class="render"><a href="/files/${esc(currentRun)}/${esc(c.case_id)}/${esc(shown.png)}" target="_blank">
         <img src="/files/${esc(currentRun)}/${esc(c.case_id)}/${esc(shown.png)}" loading="lazy" alt="render"></a></div>`
    : `<div class="render"><div class="none">${c.status === "pending" ? "waiting for first attempt…" : "no render yet"}</div></div>`;
  const progOpen = expanded.has(c.case_id);
  const progSrc = shown && shown.py ? `/files/${esc(currentRun)}/${esc(c.case_id)}/${esc(shown.py)}` : "";
  return `<div class="card${fresh}" data-case="${esc(c.case_id)}">
    <div class="card-head">
      <span class="case-id">${esc(c.case_id)}</span>
      <span class="badge ${badge}">${badge}</span>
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
  const shown = c?.attempts?.find(a => a.index === selIdx) || c?.attempts?.at(-1);
  if (!shown?.py) { pre.textContent = "(no program yet)"; pre.dataset.loaded = "1"; return; }
  const res = await fetch(`/files/${currentRun}/${caseId}/${shown.py}`);
  pre.textContent = res.ok ? await res.text() : `(could not load: HTTP ${res.status})`;
  pre.dataset.loaded = "1";
}

function matches(c) {
  const q = document.getElementById("f-search").value.trim().toLowerCase();
  const st = document.getElementById("f-status").value;
  const cat = document.getElementById("f-category").value;
  const sty = document.getElementById("f-style").value;
  if (st && (st === "failed" ? !c.failed : c.status !== st)) return false;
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
  const cats = [...new Set(cases.map(c => c.category).filter(Boolean))].sort();
  const sty = [...new Set(cases.map(c => c.prompt_style).filter(Boolean))].sort();
  for (const [id, values] of [["f-category", cats], ["f-style", sty]]) {
    const sel = document.getElementById(id);
    const cur = sel.value;
    sel.innerHTML = `<option value="">all</option>` +
      values.map(v => `<option${v === cur ? " selected" : ""}>${esc(v)}</option>`).join("");
  }
}

function render() {
  const s = state.summary;
  document.getElementById("s-total").textContent = s.case_dirs;
  document.getElementById("s-done").textContent = s.done;
  document.getElementById("s-gen").textContent = s.generating;
  document.getElementById("s-fail").textContent = s.failed;
  document.getElementById("s-att").textContent = s.attempts;
  document.getElementById("s-png").textContent = s.renders;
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
  if (currentRun) {
    try {
      const res = await fetch(`/api/state?run=${encodeURIComponent(currentRun)}&limit=${limit}`);
      if (res.ok) { state = await res.json(); render(); }
    } catch (e) { /* keep old DOM */ }
  }
  setTimeout(() => tickState(false), POLL_MS);
}

window.addEventListener("scroll", () => { scrollY = window.scrollY; }, { passive: true });
for (const id of ["f-search", "f-status", "f-category", "f-style"]) {
  document.getElementById(id).addEventListener("input", () => { if (state) render(); });
}
tickRuns().then(() => tickState(true));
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
        for entry in entries:
            if not entry.is_dir():
                continue
            case = self._scan_case(entry)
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

    def _scan_case(self, entry: os.DirEntry) -> dict:
        case_id = entry.name
        attempts: dict[int, dict] = {}
        last_activity = entry.stat().st_mtime
        has_case_json = False
        has_conversation = False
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
        attempt_list = [attempts[i] for i in sorted(attempts)]
        if has_case_json:
            status = "done"
        elif attempt_list or has_conversation:
            status = "generating"
        else:
            status = "pending"
        failed = status == "done" and not any(a.get("png") for a in attempt_list)
        meta = self.prompts.get(case_id, {})
        return {
            "case_id": case_id,
            "prompt": meta.get("prompt"),
            "category": meta.get("category"),
            "prompt_style": meta.get("prompt_style"),
            "status": status,
            "failed": failed,
            "fresh": last_activity > time.time() - LIVE_WINDOW_S,
            "last_activity": last_activity,
            "attempts": attempt_list,
        }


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
    scanner: Scanner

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
                payload = {"runs": self.scanner.runs()}
            except Exception as error:
                payload = {"runs": [], "error": str(error)}
            self._send(200, json.dumps(payload).encode(), "application/json")
            return
        if parsed.path == "/api/state":
            run = (query.get("run") or [""])[0]
            limit = DEFAULT_LIMIT
            try:
                limit = max(1, min(5000, int((query.get("limit") or [""])[0])))
            except ValueError:
                pass
            try:
                state = self.scanner.state(run, limit) if run else {"summary": {}, "cases": []}
            except Exception as error:  # surface scan failures instead of hanging the page
                state = {"summary": {}, "run_age": "?", "cases": [], "error": str(error)}
            self._send(200, json.dumps(state).encode(), "application/json")
            return
        if parsed.path.startswith("/files/"):
            self._send_file(unquote(parsed.path[len("/files/"):]))
            return
        self._send(404, b"not found", "text/plain")

    def _send_file(self, relative: str) -> None:
        root = self.scanner.runs_root.resolve()
        target = (root / relative).resolve()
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
    parser.add_argument("--runs-root", type=Path, required=True,
                        help="directory containing one subdirectory per run")
    parser.add_argument("--prompts", type=Path, nargs="+", required=True,
                        help="prompt JSONL files and/or directories of them (case_id -> prompt)")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    args = parser.parse_args()

    runs_root = args.runs_root.resolve()
    if not runs_root.is_dir():
        parser.error(f"runs root does not exist: {runs_root}")

    prompts = load_prompts([p.resolve() for p in args.prompts])
    Handler.scanner = Scanner(runs_root, prompts)
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"live corpus dashboard on http://{args.host}:{args.port} "
          f"watching {runs_root} with {len(prompts)} prompts", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
