"""A viewer for the case bank itself: what was asked, what it required, and what was accepted.

The gallery shows what two models did with each prompt. This shows the prompt on its own terms --
the slots it was composed from, the dimensions it asserts, the checks that will be run against the
answer -- so a reader can tell a model failure from a case that asked for something incoherent.

Requests are machine-composed from slots (`partcraft.prompting.render_request`), which is why they
read oddly: "a hook that holds a 350 mm spanner ... It should use a compliant clip". That sentence
is an object, an action, a target, a mechanism and a constraint stapled together, not a person
speaking. Seeing the slots makes the oddness legible instead of mysterious.
"""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

CASES = (
    "train",
    "dev",
    "dev_open_ended",
    "dev_hard",
    "dev_complex",
    "eval",
    "eval_open_ended",
    "eval_sampled",
)


def slots(request: dict | None) -> list[tuple[str, str]]:
    if not request:
        return []
    keys = (
        "object",
        "action",
        "target",
        "mechanism",
        "requirement",
        "constraints",
        "dimensions",
        "rough_size",
        "assembly",
        "material",
        "specificity",
    )
    out = []
    for key in keys:
        value = request.get(key)
        if value in (None, "", (), []):
            continue
        if isinstance(value, (list, tuple)):
            value = ", ".join(str(item) for item in value)
        out.append((key, str(value)))
    return out


def card(row: dict, accepted: str | None) -> str:
    request = row.get("request") or {}
    spec = row.get("spec")
    slot_html = "".join(
        f'<span class="slot"><b>{html.escape(key)}</b> {html.escape(value)}</span>'
        for key, value in slots(request)
    )
    assert_html = ""
    if spec:
        shown = {
            "length_mm",
            "width_mm",
            "height_mm",
            "thickness_mm",
            "hole_count",
            "hole_diameter_mm",
            "wall_mm",
            "longest_mm",
        }
        sizes = ", ".join(f"{n}={v}" for n, v in spec.items() if n in shown)
        assert_html = (
            f'<div class="asserted">asserted: {html.escape(sizes or str(spec)[:200])}</div>'
        )
    program = ""
    if accepted:
        program = (
            "<details><summary>accepted program</summary><pre>"
            f"{html.escape(accepted[:3000])}</pre></details>"
        )
    return (
        f'<article class="card" data-split="{html.escape(row["split"])}" '
        f'data-tier="{row["tier"]}" data-family="{html.escape(str(row.get("family")))}" '
        f'data-asserted="{"1" if spec else "0"}">'
        f'<header><span class="tag">{html.escape(row["split"])}</span>'
        f'<span class="tag">tier {row["tier"]}</span>'
        f'<span class="tag">{html.escape(str(row.get("family")))}</span>'
        f"<code>{html.escape(row['case_id'])}</code></header>"
        f'<p class="prompt">{html.escape(row.get("prompt") or "")}</p>'
        f'<div class="slots">{slot_html}</div>{assert_html}{program}</article>'
    )


def build(cases_paths: list[Path], out: Path) -> int:
    rows: list[dict] = []
    seen: set[str] = set()
    for path in cases_paths:
        for line in path.read_text().splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            if row["case_id"] in seen:
                continue
            seen.add(row["case_id"])
            if hasattr(row.get("request"), "__dict__"):
                row["request"] = row["request"].__dict__
            rows.append(row)

    accepted: dict[str, str] = {}
    for candidate in (
        Path("data/sft/corpus-vault.jsonl"),
        Path("data/manifests/corpus-vault.jsonl"),
    ):
        if not candidate.is_file():
            continue
        for line in candidate.read_text().splitlines():
            if not line.strip():
                continue
            record = json.loads(line)
            program = record.get("program")
            if not program and record.get("messages"):
                for message in reversed(record["messages"]):
                    if message["role"] == "assistant":
                        program = message["content"]
                        break
            if record.get("case_id") and program:
                accepted.setdefault(record["case_id"], program)

    cards = [card(row, accepted.get(row["case_id"])) for row in rows]
    splits = sorted({row["split"] for row in rows})
    document = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>PartCraft case bank</title>
<style>
:root {{ color-scheme: dark; }}
body {{ font: 15px/1.5 system-ui, sans-serif; margin: 0 auto; max-width: 1200px;
        padding: 2rem; background: #0f1115; color: #e6e9ef; }}
h1 {{ font-size: 1.5rem; margin: 0 0 .25rem; }}
.meta {{ color: #8b93a1; margin-bottom: 1.25rem; }}
.controls {{ display: flex; gap: .5rem; flex-wrap: wrap; margin-bottom: 1rem; }}
input[type=search] {{ background: #141821; border: 1px solid #2b313d; color: #e6e9ef;
                      border-radius: 6px; padding: .45rem .7rem; min-width: 260px; }}
button {{ background: #1b1f27; color: #e6e9ef; border: 1px solid #2b313d; border-radius: 6px;
          padding: .35rem .7rem; cursor: pointer; }}
button[aria-pressed=true] {{ background: #2b6cff; border-color: #2b6cff; }}
.card {{ border: 1px solid #232833; border-radius: 10px; padding: .9rem 1rem; margin-bottom: 1rem;
         background: #141821; }}
.card header {{ display: flex; gap: .5rem; align-items: center; color: #8b93a1; flex-wrap: wrap; }}
.tag {{ background: #232833; border-radius: 999px; padding: .05rem .55rem; font-size: .75rem; }}
.prompt {{ font-size: 1rem; margin: .6rem 0 .7rem; }}
.slots {{ display: flex; flex-wrap: wrap; gap: .35rem; }}
.slot {{ font-size: .78rem; background: #0b0e13; border: 1px solid #232833; border-radius: 6px;
         padding: .15rem .5rem; color: #aab3c2; }}
.slot b {{ color: #6f7d92; font-weight: 600; }}
.asserted {{ margin-top: .55rem; font-size: .8rem; color: #6fe49b; }}
pre {{ background: #0b0e13; padding: .75rem; border-radius: 6px; overflow: auto;
       font-size: .78rem; }}
</style></head><body>
<h1>PartCraft case bank</h1>
<p class="meta">{len(rows)} cases &middot; prompts are composed from slots by
<code>render_request</code>, so they read like a specification rather than a person asking</p>
<div class="controls">
<input type="search" id="q" placeholder="search prompts and slots">
{"".join(f'<button data-filter="split:{s}" aria-pressed="false">{s}</button>' for s in splits)}
{"".join(
    f'<button data-filter="tier:{t}" aria-pressed="false">tier {t}</button>' for t in (1, 2, 3)
)}
<button data-filter="asserted" aria-pressed="false">asserted only</button>
<button data-filter="all" aria-pressed="true">all</button>
</div>
{"".join(cards)}
<script>
const cards = [...document.querySelectorAll('.card')];
let active = null;
document.querySelector('#q').addEventListener('input', (event) => {{
  const needle = event.target.value.toLowerCase();
  for (const card of cards) {{
    const hay = card.textContent.toLowerCase();
    card.dataset.hidden = needle && !hay.includes(needle) ? '1' : '';
  }}
}});
for (const button of document.querySelectorAll('.controls button')) {{
  button.addEventListener('click', () => {{
    for (const other of document.querySelectorAll('.controls button'))
      other.setAttribute('aria-pressed', 'false');
    button.setAttribute('aria-pressed', 'true');
    active = button.dataset.filter;
  }});
}}
setInterval(() => {{
  for (const card of cards) {{
    let show = true;
    if (active && active.startsWith('split:')) show = card.dataset.split === active.slice(6);
    else if (active && active.startsWith('tier:')) show = card.dataset.tier === active.slice(5);
    else if (active === 'asserted') show = card.dataset.asserted === '1';
    if (card.dataset.hidden === '1') show = false;
    card.style.display = show ? '' : 'none';
  }}
}}, 150);
</script>
</body></html>
"""
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(document)
    print(f"wrote {out} ({len(document) / 1e6:.1f} MB, {len(rows)} cases)")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("results/case-view.html"))
    parser.add_argument("paths", nargs="*", type=Path)
    arguments = parser.parse_args(argv)
    paths = arguments.paths or [Path(f"data/cases/{name}.jsonl") for name in CASES]
    paths = [path for path in paths if path.is_file()]
    return build(paths, arguments.out)


if __name__ == "__main__":
    raise SystemExit(main())
