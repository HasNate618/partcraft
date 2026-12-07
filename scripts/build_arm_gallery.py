"""Build the visual half of the argument: what each arm actually produced, side by side.

A benchmark table is easy to disbelieve. A page where the base model's failure and the tuned model's
part sit next to each other, under the same prompt, with the kernel's own measurements printed
beneath each, is not.

The gallery is generated, never hand-curated, so it cannot drift from the numbers. It renders each
program through the same executor the judge uses, embeds the SVG inline, and labels every card with
the verdicts that produced the table -- including the cases where the tuned model is worse, which a
portfolio piece is tempted to leave out.

Usage (on the machine that has CadQuery):

    python scripts/build_arm_gallery.py --arms base-qwen35-4b tuned-qwen35-4b-repair3 \
        --out results/gallery.html
"""

from __future__ import annotations

import argparse
import html
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from partcraft.compare import CaseVerdict, verdicts_for
from partcraft.evaluation import load_cases

DEFAULT_CASES = (
    "data/cases/eval.jsonl",
    "data/cases/eval_open_ended.jsonl",
    "data/cases/eval_sampled.jsonl",
)


def outcome_of(left: CaseVerdict | None, right: CaseVerdict | None) -> str:
    """Label one case by the judge's verdicts. The gallery never forms its own opinion."""
    if left is None or right is None:
        return "missing"
    if right.exec_ok and not left.exec_ok:
        return "improved"
    if left.exec_ok and not right.exec_ok:
        return "regressed"
    return "both_pass" if left.exec_ok and right.exec_ok else "both_fail"


def _last_attempt(results_root: Path, case_id: str) -> dict | None:
    path = results_root / "runs" / case_id / "attempts.jsonl"
    if not path.is_file():
        return None
    last = None
    for line in path.read_text().splitlines():
        if line.strip():
            last = json.loads(line)
    return last


def _render(program: str, path: Path) -> tuple[str, str]:
    """Execute and render one program; return (svg markup, note)."""
    from partcraft.executor import execute

    # The recorded program is already the extracted body of the one fenced block, so it must not be
    # re-parsed as a model reply -- doing so rejected every stored program as "prose outside it".
    result = execute(
        program,
        timeout_s=120,
        export_stl=False,
        render_path=path,
        model_output=False,
    )
    if result.ok and path.is_file():
        return path.read_text(), ""
    message = (result.error or {}).get("message") or (
        "the program did not produce a solid"
    )
    return "", str(message)[:400]


def _card(
    case_id: str,
    prompt: str,
    tier: int,
    arms: list[str],
    attempt: dict,
    svgs: dict[str, str],
    notes: dict[str, str],
    verdicts: dict[str, CaseVerdict],
    outcomes: dict[str, str],
) -> str:
    panels = []
    for name in arms:
        svg = svgs.get(name, "")
        note = notes.get(name, "")
        verdict = verdicts.get(name)
        chips = []
        if verdict is not None:
            chips.append(("executes", verdict.exec_ok))
            chips.append(("geometry", verdict.geometry_pass))
            chips.append(("printable", verdict.print_ready))
        rendered = "".join(
            f'<span class="chip {"ok" if value else "bad"}">{label}</span>'
            for label, value in chips
        )
        program = (attempt.get(name) or {}).get("program") or ""
        body = (
            f'<div class="svg">{svg}</div>'
            if svg
            else f'<div class="failed">{html.escape(note or "no answer")}</div>'
        )
        panels.append(
            f'<div class="panel"><h4>{html.escape(name)}</h4>{body}'
            f'<div class="chips">{rendered}</div>'
            f"<details><summary>program</summary><pre>"
            f"{html.escape(program[:4000])}</pre></details></div>"
        )
    outcome = outcomes.get("__case__", "")
    return (
        f'<article class="card" data-outcome="{html.escape(outcome)}" '
        f'data-tier="{tier}">'
        f'<header><span class="tier">tier {tier}</span>'
        f'<code>{html.escape(case_id)}</code></header>'
        f'<p class="prompt">{html.escape(prompt)}</p>'
        f'<div class="panels">{"".join(panels)}</div></article>'
    )


def build(arms: list[str], results_root: Path, cases, limit: int | None) -> str:
    verdict_maps = {name: verdicts_for(results_root / name, cases) for name in arms}
    chosen = cases[:limit] if limit else cases
    rendered_dir = results_root / ".gallery"
    chosen_attempts = {
        case.case_id: {name: _last_attempt(results_root / name, case.case_id) for name in arms}
        for case in chosen
    }

    jobs = []
    for case in chosen:
        for name in arms:
            attempt = chosen_attempts[case.case_id].get(name) or {}
            program = attempt.get("program")
            if program:
                jobs.append((case.case_id, name, program))

    def work(job):
        case_id, name, program = job
        path = rendered_dir / f"{case_id}-{name}.svg"
        if path.is_file():
            return (case_id, name), (path.read_text(), "")
        return (case_id, name), _render(program, path)

    results: dict[tuple[str, str], tuple[str, str]] = {}
    with ThreadPoolExecutor(max_workers=6) as pool:
        for key, value in pool.map(work, jobs):
            results[key] = value

    cards = []
    for case in chosen:
        svgs = {name: results.get((case.case_id, name), ("", ""))[0] for name in arms}
        notes = {name: results.get((case.case_id, name), ("", ""))[1] for name in arms}
        verdicts = {name: verdict_map[case.case_id] for name, verdict_map in verdict_maps.items()
                    if case.case_id in verdict_map}
        first, second = arms[0], arms[-1]
        outcome = outcome_of(verdicts.get(first), verdicts.get(second))
        cards.append(
            _card(
                case.case_id,
                case.prompt,
                case.tier,
                arms,
                {name: chosen_attempts[case.case_id].get(name) or {} for name in arms},
                svgs,
                notes,
                verdicts,
                {"__case__": outcome},
            )
        )

    counts = {}
    for card in cards:
        key = card.split('data-outcome="')[1].split('"')[0]
        counts[key] = counts.get(key, 0) + 1
    summary = "  ".join(f"{key}: {value}" for key, value in sorted(counts.items()))
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>PartCraft: {" vs ".join(arms)}</title>
<style>
:root {{ color-scheme: dark; }}
body {{ font: 15px/1.5 system-ui, sans-serif; margin: 0 auto; max-width: 1400px;
        padding: 2rem; background: #0f1115; color: #e6e9ef; }}
h1 {{ font-size: 1.6rem; margin: 0 0 .25rem; }}
.meta {{ color: #8b93a1; margin-bottom: 1.5rem; }}
.controls {{ display: flex; gap: .5rem; flex-wrap: wrap; margin-bottom: 1.5rem; }}
button {{ background: #1b1f27; color: #e6e9ef; border: 1px solid #2b313d;
          border-radius: 6px; padding: .4rem .8rem; cursor: pointer; }}
button[aria-pressed="true"] {{ background: #2b6cff; border-color: #2b6cff; }}
.card {{ border: 1px solid #232833; border-radius: 10px; padding: 1rem; margin-bottom: 1.25rem;
         background: #141821; }}
.card header {{ display: flex; gap: .75rem; align-items: center; color: #8b93a1; }}
.tier {{ background: #232833; border-radius: 999px; padding: .1rem .6rem; font-size: .8rem; }}
.prompt {{ font-size: 1rem; margin: .6rem 0 1rem; }}
.panels {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 1rem; }}
.panel h4 {{ margin: 0 0 .4rem; font-size: .9rem; color: #9aa4b2; font-weight: 600; }}
.svg svg {{ width: 100%; height: auto; background: #fff; border-radius: 6px; }}
.failed {{ border: 1px dashed #6b2b2b; background: #1c1414; color: #ffb4b4;
           border-radius: 6px; padding: .75rem; font-family: ui-monospace, monospace;
           font-size: .8rem; white-space: pre-wrap; }}
.chips {{ margin-top: .5rem; display: flex; gap: .35rem; flex-wrap: wrap; }}
.chip {{ font-size: .75rem; border-radius: 999px; padding: .1rem .5rem; }}
.chip.ok {{ background: #14351f; color: #6fe49b; }}
.chip.bad {{ background: #35171a; color: #ff9aa2; }}
details {{ margin-top: .6rem; }}
pre {{ background: #0b0e13; padding: .75rem; border-radius: 6px; overflow: auto;
       font-size: .78rem; }}
</style></head>
<body>
<h1>PartCraft &mdash; {" vs ".join(html.escape(a) for a in arms)}</h1>
<p class="meta">{len(chosen)} cases &middot; {summary} &middot; rendered by the same executor
and slicer that produced the benchmark</p>
<div class="controls" id="filters">
<button data-filter="all" aria-pressed="true">all</button>
<button data-filter="improved">{"last"} improved</button>
<button data-filter="regressed">regressed</button>
<button data-filter="both_pass">both pass</button>
<button data-filter="both_fail">both fail</button>
<button data-filter="1">tier 1</button>
<button data-filter="2">tier 2</button>
<button data-filter="3">tier 3</button>
</div>
{"".join(cards)}
<script>
const cards = [...document.querySelectorAll('.card')];
for (const button of document.querySelectorAll('#filters button')) {{
  button.addEventListener('click', () => {{
    for (const other of document.querySelectorAll('#filters button'))
      other.setAttribute('aria-pressed', 'false');
    button.setAttribute('aria-pressed', 'true');
    const want = button.dataset.filter;
    for (const card of cards) {{
      const show = want === 'all' || card.dataset.outcome === want
                   || card.dataset.tier === want;
      card.style.display = show ? '' : 'none';
    }}
  }});
}}
</script>
</body></html>
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arms", nargs="+")
    parser.add_argument("--results-root", type=Path, default=Path("results/arms"))
    parser.add_argument("--cases", type=Path, nargs="+", default=[Path(p) for p in DEFAULT_CASES])
    parser.add_argument("--out", type=Path, default=Path("results/gallery.html"))
    parser.add_argument("--limit", type=int, default=None)
    arguments = parser.parse_args(argv)

    cases = []
    for path in arguments.cases:
        cases.extend(load_cases(path))
    document = build(arguments.arms, arguments.results_root, cases, arguments.limit)
    arguments.out.parent.mkdir(parents=True, exist_ok=True)
    arguments.out.write_text(document)
    print(f"wrote {arguments.out} ({len(document) / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
