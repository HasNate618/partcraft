"""Reword request prompts with an LLM, and refuse to keep a rewrite that changes the request.

Run against a case bank or the SFT corpus. Every accepted rewrite passed ``partcraft.reword.check``:
same quantities, same stated sizes, same material, mechanism and constraints. Rejected rewrites are
counted by reason so a bad prompt template cannot quietly produce a bank of paraphrases that all
mean something slightly different.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from partcraft.reword import check

SYSTEM = """\
You rewrite short 3D-printing requests. Given one request, write a version that asks for \
exactly the same physical part in a different, natural voice.

Rules, all of them strict:
- Keep every number and every unit exactly as given. Do not round, convert, add or drop any number.
- Keep every dimension, tolerance, clearance, mechanism, material, constraint and stated use.
- Do not add a requirement that was not there, and do not remove one.
- Do not make the request easier, more specific, or more feasible. If it contradicts itself, keep
  the contradiction.
- Vary sentence order and phrasing. Sound like a person typing a request, not a specification sheet.
- If the request names a constraint or mechanism, keep its words: no supports, food contact,
  prints in place, must come apart, zip-tied, nut traps, flush, clearance, tolerance.
- No code, no explanations, no lists of rules.

Reply with a JSON array of exactly {count} strings and nothing else.\
"""


def _request(endpoint: str, model: str, content: str, temperature: float, timeout: int) -> str:
    body = json.dumps(
        {
            "model": model,
            "messages": [
                {"role": "system", "content": SYSTEM.format(count=_COUNT)},
                {"role": "user", "content": content},
            ],
            "temperature": temperature,
            "max_tokens": 600,
        }
    ).encode()
    request = urllib.request.Request(
        f"{endpoint.rstrip('/')}/chat/completions",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = json.loads(response.read().decode())
    return payload["choices"][0]["message"]["content"]


_COUNT = 2


def _parse(text: str) -> list[str]:
    """Read the model's JSON array, tolerating a fenced or prefaced reply."""
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = stripped.split("```")[1]
        stripped = stripped.split("\n", 1)[1] if "\n" in stripped else stripped
    start, end = stripped.find("["), stripped.rfind("]")
    if start == -1 or end == -1:
        return []
    try:
        parsed = json.loads(stripped[start : end + 1])
    except json.JSONDecodeError:
        return []
    return [item for item in parsed if isinstance(item, str) and item.strip()]


def reword_one(args, prompt: str) -> tuple[list[str], list[str]]:
    """Up to ``args.variants`` accepted rewrites, plus the reasons the rest were refused."""
    accepted: list[str] = []
    reasons: list[str] = []
    for attempt in range(args.retries + 1):
        try:
            reply = _request(
                args.endpoint, args.model, prompt, args.temperature + 0.1 * attempt, args.timeout
            )
        except Exception as error:  # a gateway hiccup must not end the batch
            reasons.append(f"transport: {type(error).__name__}")
            continue
        for candidate in _parse(reply):
            verdict = check(prompt, candidate)
            if verdict.ok and candidate not in accepted:
                accepted.append(candidate)
            elif not verdict.ok:
                reasons.extend(verdict.reasons)
        if len(accepted) >= args.variants:
            break
    return accepted[: args.variants], reasons


def main(argv: list[str] | None = None) -> int:
    global _COUNT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--in", dest="source", required=True, type=Path)
    parser.add_argument("--out", dest="target", required=True, type=Path)
    parser.add_argument("--endpoint", default="http://bifrost.home.lab/v1")
    parser.add_argument("--model", default="cohere/command-r-08-2024")
    parser.add_argument("--field", default="prompt")
    parser.add_argument("--variants", type=int, default=2)
    parser.add_argument("--temperature", type=float, default=0.8)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--retries", type=int, default=2)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--report", type=Path, default=None)
    args = parser.parse_args(argv)
    _COUNT = max(1, args.variants)

    rows = [json.loads(line) for line in args.source.read_text().splitlines() if line.strip()]
    if args.limit:
        rows = rows[: args.limit]
    prompts = [str(row.get(args.field) or "") for row in rows]

    # Written as they arrive: a long batch that only touches disk at the end loses everything to
    # one hung call, and a half-finished bank is still usable.
    out_rows: list[dict] = []
    rejected: Counter = Counter()
    args.target.parent.mkdir(parents=True, exist_ok=True)
    done = 0
    with args.target.open("w") as sink, ThreadPoolExecutor(
        max_workers=max(1, args.workers)
    ) as pool:
        futures = {
            pool.submit(reword_one, args, prompt): row
            for prompt, row in zip(prompts, rows, strict=True)
        }
        for future in as_completed(futures):
            row = futures[future]
            accepted, reasons = future.result()
            done += 1
            rejected.update(reasons)
            for index, rewrite in enumerate(accepted):
                variant = dict(row)
                variant[args.field] = rewrite
                identity = row.get("case_id") or row.get("id") or row.get("request_id") or ""
                if identity:
                    variant["case_id"] = f"{identity}-rw{index + 1}"
                variant["reworded"] = True
                variant["original_prompt"] = row.get(args.field)
                out_rows.append(variant)
                sink.write(json.dumps(variant) + "\n")
                sink.flush()
            if done % 10 == 0:
                print(f"{done}/{len(prompts)} rows, {len(out_rows)} rewrites kept", flush=True)
    print(f"{len(prompts)} rows, {len(out_rows)} rewrites kept", flush=True)
    summary = {
        "source": str(args.source),
        "rows": len(rows),
        "with_any_rewrite": len({row.get("case_id") for row in out_rows}),
        "emitted": len(out_rows),
        "rejections": dict(rejected.most_common()),
    }
    if args.report:
        args.report.write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    if not out_rows:
        print("no rewrite survived the gate", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
