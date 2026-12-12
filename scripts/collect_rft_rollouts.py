"""Collect on-policy epoch-2 rollouts for rejection-sampled fine-tuning (stage 2B).

Each training prompt is sampled ``k`` times from the epoch-2 model itself at
slightly elevated temperature for diversity. The loop stops at the first
build that clears execution + DfAM (``stop_on_pass``), one short tool-free
summary turn closes the trace, and the full transcript -- thinking included,
which the eval runner discards -- is persisted so ``build_stage2_rft.py`` can
filter winners deterministically. Prompts come from the training corpus and
are asserted disjoint from every eval bank: rollouts may never train on eval
prompts, however clean they look.

Usage (box, two servers serving the epoch-2 Q8_0):
    python scripts/collect_rft_rollouts.py \
      --endpoints http://127.0.0.1:8080/v1 http://127.0.0.1:8081/v1 \
      --count 200 --k 4 --workers 4
"""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import random
import shutil
import sys
import threading
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_eval_subset import _stratum_seed, largest_remainder  # noqa: E402
from build_stage2_rft import normalize_prompt, prompt_style  # noqa: E402

from partcraft.agent_arms import run_conversation  # noqa: E402
from partcraft.agent_loop import assistant_turn  # noqa: E402
from partcraft.arms import Arm, EndpointPool, teacher_for  # noqa: E402

MAX_CALLS = 3


def select_prompts(corpus_rows, eval_texts, *, count, seed):
    """Seeded style-stratified prompt sample, disjoint from eval by normalized text."""
    eval_normalized = {normalize_prompt(text) for text in eval_texts}
    seen: set[str] = set()
    by_style: dict[str, list[dict]] = defaultdict(list)
    for row in corpus_rows:
        prompt = row.get("prompt") or ""
        if not prompt.strip():
            user = next(
                (m for m in row.get("messages") or [] if m.get("role") == "user"), {}
            )
            prompt = user.get("content") or ""
        normalized = normalize_prompt(prompt)
        if not normalized or normalized in eval_normalized or normalized in seen:
            continue
        seen.add(normalized)
        by_style[prompt_style(prompt)].append(
            {"case_id": row.get("case_id"), "prompt": prompt}
        )
    allocation = largest_remainder(
        min(count, sum(len(v) for v in by_style.values())),
        {key: len(v) for key, v in by_style.items()},
    )
    picked = []
    for style, members in by_style.items():
        shuffled = list(members)
        random.Random(_stratum_seed(seed, style)).shuffle(shuffled)
        picked.extend(shuffled[: allocation.get(style, 0)])
    # Styles must interleave, not run in blocks: the sweep is submitted in order, so a style-major
    # list would spend the whole first half of the run on casual prompts and, if stopped early,
    # leave a dataset drawn from one style only.
    random.Random(_stratum_seed(seed, "interleave")).shuffle(picked)
    return picked


def ordered_tasks(prompts, k):
    """Sample-major tasks: consecutive submissions are different prompts.

    Prompt-major order puts all k samples of one prompt next to each other, so a 16-worker sweep
    works through ~4 prompts at a time and each prompt's winners arrive late. Sample-major means
    one pass over every prompt, then a second, so any prefix of the run is representative.
    """
    return [(row, sample) for sample in range(k) for row in prompts]


class _Capture:
    """Wrap a chat client and keep each reply's reasoning, in call order."""

    def __init__(self, client):
        self.client = client
        self.reasonings: list[str] = []

    def __call__(self, messages, *, tools=None):
        reply = self.client.chat(messages, tools=tools)
        self.reasonings.append(getattr(reply, "reasoning_content", "") or "")
        return reply


class _RecordingExecute:
    """Wrap the executor, remembering the result object per program text."""

    def __init__(self, execute):
        self.execute = execute
        self.by_program: dict[str, object] = {}

    def __call__(self, program):
        result = self.execute(program)
        self.by_program[program] = result
        return result


def _inject_reasoning(messages, reasonings):
    assistant_at = [
        i for i, message in enumerate(messages) if message.get("role") == "assistant"
    ]
    for ordinal, index in enumerate(assistant_at):
        if ordinal < len(reasonings) and reasonings[ordinal]:
            messages[index]["reasoning_content"] = reasonings[ordinal]


def _default_judge():
    if shutil.which("prusa-slicer") is None:
        return None
    from partcraft.print_judge import judge_print  # noqa: PLC0415 - optional dependency

    return judge_print


def collect_one(client, prompt, *, source_case_id, sample, execute, judge=None, tmpdir=None):
    """One rollout: stop on first pass, close with a summary turn, persist everything."""
    capture = _Capture(client)
    recorder = _RecordingExecute(execute)
    result = run_conversation(
        capture, prompt, max_calls=MAX_CALLS, stop_on_pass=True, execute=recorder
    )
    messages = result.messages
    _inject_reasoning(messages, capture.reasonings)

    record = {
        "source_case_id": source_case_id,
        "sample": sample,
        "prompt": prompt,
        "messages": messages,
        "train_on": [],
        "passed": False,
        "stopped": result.stopped,
        "calls": result.calls,
        "program": result.program,
        "measurement": None,
        "dfam": None,
        "print_verdict": None,
        "tool_tokens": result.tool_tokens,
    }
    if result.stopped != "passed" or not result.program:
        return record

    built = recorder.by_program.get(result.program)
    if built is not None:
        record["measurement"] = getattr(built, "measurement", None)
        record["dfam"] = getattr(built, "dfam", None)

    reply = capture(messages, tools=None)
    turn = assistant_turn(
        {
            "content": getattr(reply, "content", "") or "",
            "reasoning_content": capture.reasonings[-1] if capture.reasonings else "",
            "tool_calls": None,
        }
    )
    messages.append(turn)
    build_at = max(
        i
        for i, message in enumerate(messages[:-1])
        if message.get("role") == "assistant" and message.get("tool_calls")
    )
    record["train_on"] = [build_at, len(messages) - 1]
    record["passed"] = True

    stl_path = getattr(built, "stl_path", None) if built is not None else None
    if judge is not None and stl_path and tmpdir is not None:
        gcode = Path(tmpdir) / f"{source_case_id}-{sample}.gcode"
        try:
            record["print_verdict"] = judge(Path(stl_path), record["dfam"] or {}, gcode)
        except Exception:  # noqa: BLE001 - a slicer failure is recorded, not fatal
            record["print_verdict"] = None
    return record


def resolve_prompts(corpus_rows, eval_texts, *, count, seed, prompts_path):
    """The sweep's prompt list, frozen to a file so extensions only append.

    Selection shuffles each stratum with a seed that does not depend on ``count``, so selecting
    at a larger count yields the earlier selection as a prefix per stratum; the extension is
    exactly the new rows, appended in selection order. Completed rollouts keyed by case_id are
    therefore never disturbed by widening the sweep.
    """
    path = Path(prompts_path)
    if not path.is_file():
        prompts = select_prompts(corpus_rows, eval_texts, count=count, seed=seed)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w") as handle:
            for row in prompts:
                handle.write(json.dumps(row, sort_keys=True) + "\n")
        print(f"froze {len(prompts)} prompts -> {path}")
        return prompts
    pinned = [
        json.loads(line) for line in path.read_text().splitlines() if line.strip()
    ]
    if count <= len(pinned):
        return pinned[:count]
    chosen = select_prompts(corpus_rows, eval_texts, count=count, seed=seed)
    pinned_ids = {row["case_id"] for row in pinned}
    added = [row for row in chosen if row["case_id"] not in pinned_ids]
    with path.open("a") as handle:
        for row in added:
            handle.write(json.dumps(row, sort_keys=True) + "\n")
    print(f"extended frozen prompt list: +{len(added)} prompts -> {len(pinned) + len(added)}")
    return pinned + added


def _default_execute():
    from partcraft.executor import execute  # noqa: PLC0415 - needs cadquery on the box

    return execute


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", default="data/sft/corpus-v2-clean.jsonl")
    parser.add_argument(
        "--eval-prompts",
        nargs="+",
        default=[
            "data/cases/eval-v3/prompts-150.jsonl",
            "data/cases/eval-v3/prompts.jsonl",
            "data/cases/eval-v2/prompts.jsonl",
        ],
    )
    parser.add_argument("--count", type=int, default=200)
    parser.add_argument("--k", type=int, default=4)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--endpoints", nargs="+", required=True)
    parser.add_argument("--model", default="partcraft")
    parser.add_argument("--temperature", type=float, default=0.75)
    parser.add_argument("--seed", type=int, default=20261212)
    parser.add_argument("--out", default="data/rft/epoch2-rollouts.jsonl")
    parser.add_argument("--prompts", default="data/rft/prompts.jsonl")
    args = parser.parse_args(argv)

    corpus_rows = [
        json.loads(line) for line in Path(args.corpus).read_text().splitlines() if line.strip()
    ]
    eval_texts = [
        row["prompt"]
        for path in args.eval_prompts
        for row in (
            json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()
        )
        if row.get("prompt")
    ]
    prompts = resolve_prompts(
        corpus_rows, eval_texts, count=args.count, seed=args.seed, prompts_path=args.prompts
    )
    print(f"selected {len(prompts)} prompts -> {len(prompts) * args.k} rollouts")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.is_file():
        for line in out.read_text().splitlines():
            if line.strip():
                held = json.loads(line)
                done.add((held.get("source_case_id"), held.get("sample")))

    pool = EndpointPool(list(args.endpoints))
    lock = threading.Lock()
    execute = _default_execute()
    judge = _default_judge()
    tmpdir = out.parent / "gcode"
    tmpdir.mkdir(exist_ok=True)

    def work(prompt_row, sample):
        key = (prompt_row["case_id"], sample)
        if key in done:
            return "skipped"
        index, endpoint = pool.acquire()
        try:
            arm = Arm(
                name="rft-rollout",
                endpoint=endpoint,
                model=args.model,
                max_tokens=12288,
                temperature=args.temperature,
                top_p=0.95,
                extra_body={"top_k": 20},
            )
            record = collect_one(
                teacher_for(arm, api_key=""),
                prompt_row["prompt"],
                source_case_id=prompt_row["case_id"],
                sample=sample,
                execute=execute,
                judge=judge,
                tmpdir=tmpdir,
            )
        except Exception as error:  # noqa: BLE001 - recorded, the sweep continues
            record = {
                "source_case_id": prompt_row["case_id"],
                "sample": sample,
                "prompt": prompt_row["prompt"],
                "messages": [],
                "train_on": [],
                "passed": False,
                "error": f"{type(error).__name__}: {error}",
            }
        finally:
            pool.release(index)
        with lock, out.open("a") as handle:
            handle.write(json.dumps(record, sort_keys=True) + "\n")
        return "passed" if record.get("passed") else "failed"

    tasks = ordered_tasks(prompts, args.k)
    tally = {"passed": 0, "failed": 0, "skipped": 0}
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = [executor.submit(work, row, sample) for row, sample in tasks]
        for position, future in enumerate(
            concurrent.futures.as_completed(futures), start=1
        ):
            tally[future.result()] += 1
            if position % 25 == 0 or position == len(tasks):
                digest = hashlib.sha256(str(args.seed).encode()).hexdigest()[:6]
                print(
                    f"[{digest}] {position}/{len(tasks)} {tally}", flush=True
                )
    print(f"done: {tally} -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
