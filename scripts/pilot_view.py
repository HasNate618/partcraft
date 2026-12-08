"""One page per pilot run: what was asked, what was built, and whether it passed.

The existing dataset viewer reads the older curation tree. An agent run is a different shape --
conversations, tool calls, attempts -- so this reads what is actually on disk and shows it with the
gate verdict the run itself recorded, rather than re-deriving one.
"""

from __future__ import annotations

import html
import json
import os
import sys
from pathlib import Path

STATUS = {"printable": ("pass", "#1f7a4d"), "built": ("fail", "#a33"), "none": ("none", "#777")}


def read_case(case_dir: Path) -> dict | None:
    path = case_dir / "conversation.json"
    if not path.is_file():
        return None
    record = json.loads(path.read_text())
    tools = [str(m.get("content")) for m in record["messages"] if m.get("role") == "tool"]
    verdict = "none"
    if any("PASS: printable" in t or "verdict: printable" in t for t in tools):
        verdict = "printable"
    elif any("ok=True" in t for t in tools):
        verdict = "built"
    pngs = sorted(case_dir.glob("attempt-*.png"))
    return {
        "id": record.get("case_id") or case_dir.name,
        "prompt": record.get("prompt") or "",
        "verdict": verdict,
        "calls": record.get("tool_calls") or 0,
        "turns": len(record.get("train_on") or []),
        "png": pngs[-1].name if pngs else None,
        "dir": case_dir.name,
        "tokens": record.get("conversation_tokens_estimate") or 0,
    }


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    run = Path(argv[0]) if argv else Path("results/runs/v2-overnight")
    out = Path(argv[1]) if len(argv) > 1 else Path("results/pilot-view.html")
    cases = [c for c in (read_case(d) for d in sorted(run.iterdir()) if d.is_dir()) if c]
    counts = {k: sum(1 for c in cases if c["verdict"] == k) for k in STATUS}

    cards = []
    for case in cases:
        label, colour = STATUS[case["verdict"]]
        image = ""
        if case["png"]:
            # Relative to the page, not to the run: the page is written outside the run tree, and a
            # src that only works from one directory shows as a broken image with no error.
            src = os.path.relpath(run / case["dir"] / case["png"], out.parent)
            image = f'<img loading="lazy" src="{src}">'
        cards.append(
            f'<figure><figcaption><b style="color:{colour}">{label}</b> '
            f'<span class="id">{html.escape(case["id"])}</span> '
            f'<span class="m">{case["calls"]} calls · {case["turns"]} trained · '
            f'{case["tokens"]} tok</span><p>{html.escape(case["prompt"])}</p></figcaption>'
            f"{image}</figure>"
        )

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        f"""<!doctype html><meta charset="utf-8"><title>pilot · {run.name}</title>
<style>
 body{{background:#0f1216;color:#dfe6ef;font:15px/1.5 system-ui;margin:0;padding:24px}}
 h1{{font-size:18px;margin:0 0 4px}} .sub{{color:#8b98a8;margin-bottom:20px}}
 main{{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:18px}}
 figure{{margin:0;background:#171c22;border:1px solid #232a33;border-radius:10px;overflow:hidden}}
 figcaption{{padding:10px 12px;font-size:13px}} .id{{color:#8b98a8}} .m{{color:#5f6b7a}}
 p{{margin:8px 0 0;color:#c3ccd8}} img{{width:100%;display:block;border-top:1px solid #232a33;
 background:#fff}}
</style>
<h1>{len(cases)} cases · {counts['printable']} printable · {counts['built']} built but failed ·
 {counts['none']} no build</h1>
<div class="sub">{html.escape(str(run))}</div><main>{''.join(cards)}</main>""",
        encoding="utf-8",
    )
    print(f"{len(cases)} cases ({counts['printable']} printable) -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
