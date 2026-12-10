"""Keep corpus generation running until every prompt has a passing row.

The run has three ways to quietly waste money: the teacher stops answering and the pool burns the
queue, the pool stalls with nothing in flight while the deployment idles, or the run ends and
nobody fills the gap with retries. This watches for all three, restarts what died, raises
concurrency when throughput falls, and only exits when the queue is empty or the deadline passes.

    setsid nohup nix develop -c uv run python scripts/supervise_corpus.py > supervisor.log 2>&1 &

Every decision is logged with the numbers it was based on, so a restart at 03:12 can be explained
later rather than guessed at.
"""

from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import time
from pathlib import Path

RUNS = Path("results/runs")
TEACHER_MARKER = "scripts/pretrial_teacher.py"
VENV_PY = "/home/nate/Projects/PartCraft/.venv/bin/python3 scripts/pretrial_teacher.py"


def log(message: str) -> None:
    print(f"{time.strftime('%H:%M:%S')} {message}", flush=True)


def running_pids() -> list[int]:
    pids = []
    for entry in os.listdir("/proc"):
        if not entry.isdigit():
            continue
        try:
            cmd = Path(f"/proc/{entry}/cmdline").read_bytes().replace(b"\0", b" ").decode().strip()
        except OSError:
            continue
        if cmd.startswith(VENV_PY):
            pids.append(int(entry))
    return pids


def stop_all() -> None:
    for pid in running_pids():
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
    for _ in range(20):
        if not running_pids():
            return
        time.sleep(0.5)


def completed_cases() -> int:
    total = 0
    for path in RUNS.glob("*/v2-*/conversation.json"):
        try:
            json.loads(path.read_text())
        except (OSError, ValueError):
            continue
        total += 1
    return total


def queue_length() -> int:
    path = Path("data/cases/v2_retry.jsonl")
    if not path.exists():
        return 0
    return sum(1 for line in path.read_text().splitlines() if line.strip())


def build_queue() -> int:
    subprocess.run(
        ["uv", "run", "python", "scripts/build_retry_queue.py"],
        check=True,
        capture_output=True,
        text=True,
    )
    return queue_length()


def launch(concurrency: int, rpm: int, out: str) -> None:
    env = dict(os.environ)
    env.update(
        {
            "TEACHER": "vault",
            "CONC": str(concurrency),
            "RPM": str(rpm),
            "JITTER": "20",
            "OUT": out,
            # Every unpassed prompt, not the 4/5 slice: the vault is the only teacher left running,
            # so it has to cover the free tier's share too.
            "PROMPTS": "data/cases/v2_retry.jsonl",
            "PYTHONUNBUFFERED": "1",
        }
    )
    log_path = Path(out).with_suffix(".log")
    with open(log_path, "ab") as handle:
        subprocess.Popen(
            ["nix", "develop", "-c", "bash", "run_corpus.sh"],
            env=env,
            stdout=handle,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    log(f"launched concurrency={concurrency} rpm={rpm} out={out}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hours", type=float, default=8.0, help="give up after this long")
    parser.add_argument("--poll-s", type=float, default=300.0)
    parser.add_argument("--stall-minutes", type=float, default=10.0)
    parser.add_argument("--ladder", default="48,64,80", help="concurrency to try, in order")
    parser.add_argument("--rpm", type=int, default=120)
    parser.add_argument("--out", default="results/runs/corpus-supervised")
    args = parser.parse_args(argv)

    ladder = [int(item) for item in args.ladder.split(",")]
    deadline = time.time() + args.hours * 3600
    attempt = 0
    last_completed = completed_cases()
    last_change = time.time()
    log(f"supervisor start: {last_completed} cases on disk, deadline {args.hours}h")

    while time.time() < deadline:
        if not running_pids():
            queue = build_queue()
            log(f"nothing running; queue={queue}")
            if queue == 0:
                log("corpus complete: every prompt has a passing row")
                return 0
            concurrency = ladder[min(attempt, len(ladder) - 1)]
            launch(concurrency, args.rpm, args.out)
            attempt += 1
            last_change = time.time()
        else:
            done = completed_cases()
            if done > last_completed:
                log(f"progress: {done - last_completed} new cases ({done} on disk)")
                last_completed = done
                last_change = time.time()
            elif (time.time() - last_change) / 60 > args.stall_minutes:
                concurrency = ladder[min(attempt, len(ladder) - 1)]
                log(
                    f"stalled {args.stall_minutes:g} min with pids={running_pids()}; "
                    f"restarting at concurrency={concurrency}"
                )
                stop_all()
                launch(concurrency, args.rpm, args.out)
                attempt += 1
                last_change = time.time()
                last_completed = completed_cases()
        time.sleep(args.poll_s)

    log(f"deadline reached after {args.hours}h; {completed_cases()} cases on disk")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
