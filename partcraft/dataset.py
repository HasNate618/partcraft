"""Deterministic training manifests built from checkpointed curated runs.

Each complete case under ``runs_dir/<case_id>/`` becomes one ``ManifestRecord``
labelled with exactly one bucket. Buckets, highest precedence first, are:

``failed``
    No attempt produced an acceptable result: execution never succeeded, or the
    final attempt did not execute.
``valid_but_wrong``
    The final attempt executed but its required spec check failed. These are
    hard-negative candidates, never ordinary SFT targets.
``teacher_repaired``
    An earlier attempt failed a spec or print check and the final attempt
    reached a correctness-gold result.
``runtime_repair_pair``
    An earlier attempt failed with a repairable execution error (the runtime
    retry taxonomy plus the offline-repairable contract violation) and the
    final attempt reached a correctness-gold result.
``printable_gold``
    The final attempt executed, passed its spec check, had no slice error, and
    ``print_ready`` is true.
``gold``
    The final attempt executed and passed its spec check with no slice error,
    but no print verdict was recorded.
``spec_correct_unprintable``
    The final attempt executed and passed its spec check but is not print-ready:
    a print failure or a slice error. Still useful geometry, not a printable
    SFT target.
``execution_only``
    The final attempt executed with no required check failing, but it has no
    spec (open-ended) or an ``unasserted`` spec check. Correctness was not
    verified, so this is never a training gold row.

A repair bucket requires the final attempt to reach ``gold``-level correctness
(execution ok, spec pass, no slice error) or ``printable_gold``; a final print
failure is ``spec_correct_unprintable``, never a repair. A repair that only
reaches execution-only evidence stays ``execution_only``.

Nothing on the runtime path imports this module. The manifest is a pure
function of the curated artifacts: records are deduplicated on
``(spec_hash, prompt_hash, program_hash)``, sorted by ``(family, case_id)``,
and written as JSONL with sorted keys and a trailing newline, so two builds
from the same inputs are byte-identical.
"""

from __future__ import annotations

import hashlib
import json
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path

from partcraft.evaluation import (
    FAMILIES,
    SPLITS,
    TIERS,
    Case,
    normalize_prompt,
    numeric_signature,
)
from partcraft.retry import RETRYABLE

ATTEMPTS_FILE = "attempts.jsonl"
INDEX_FILE = "curation.json"
SIMILARITY_THRESHOLD = 0.92
# The curated corpus is train data. The frozen case bank keeps its narrower vocabulary so a train
# case can never be authored into the eval bank, but a manifest has to be able to say "train".
MANIFEST_SPLITS = (*SPLITS, "train")

FAILED = "failed"
VALID_BUT_WRONG = "valid_but_wrong"
TEACHER_REPAIRED = "teacher_repaired"
RUNTIME_REPAIR_PAIR = "runtime_repair_pair"
# A spec verifies geometry against hand-authored numbers. Open-ended cases have none, so the
# strongest assertion available is the set of dimensions the prompt itself stated: a part that
# matches every number it was asked for, and slices, is not gold — but it is not unverified
# either, and lumping it with "no spec" hid the whole open-ended line from the corpus.
PROMPT_VERIFIED = "prompt_verified"
PRINTABLE_GOLD = "printable_gold"
GOLD = "gold"
SPEC_CORRECT_UNPRINTABLE = "spec_correct_unprintable"
EXECUTION_ONLY = "execution_only"
# An impossible request has a right answer: say so. The prose is the assistant turn the runtime has
# to imitate, so a correct decline is training data rather than a failure. Building the impossible
# anyway is its own bucket, because it is a different mistake from a part that does not fit.
REFUSED_CORRECTLY = "refused_correctly"
IGNORED_IMPOSSIBLE = "ignored_impossible"

# Highest precedence first; a case gets exactly one bucket.
BUCKETS = (
    FAILED,
    VALID_BUT_WRONG,
    REFUSED_CORRECTLY,
    IGNORED_IMPOSSIBLE,
    TEACHER_REPAIRED,
    RUNTIME_REPAIR_PAIR,
    PROMPT_VERIFIED,
    PRINTABLE_GOLD,
    GOLD,
    SPEC_CORRECT_UNPRINTABLE,
    EXECUTION_ONLY,
)

# The authored case ids use ``dev-lbracket-001``/``dev-ubracket-001`` and
# ``dev-open-001``; splitting on "-" is why the bracket keys carry no
# underscore. Used only when the caller does not pass the case bank.
FAMILY_PREFIXES = {
    "req": "open_ended",
    "plate": "plate",
    "block": "block",
    "lbracket": "l_bracket",
    "ubracket": "u_bracket",
    "open": "open_ended",
    "open_ended": "open_ended",
}

# The curation loop repairs contract violations offline, so a repaired contract
# failure is a runtime repair pair even though the runtime retry arm is
# terminal for it. ``retry.RETRYABLE`` stays runtime-only.
REPAIRABLE_EXECUTION_ERRORS = frozenset(RETRYABLE) | {"contract_violation"}

TEACHER_FIELDS = (
    "model",
    "endpoint",
    "temperature",
    "seed",
    "max_tokens",
    "reasoning_effort",
    "print_constraints",
)


@dataclass(frozen=True)
class Classification:
    """The one bucket a case belongs to, its reasons, and the paired failure.

    ``repair_used`` is provenance, not quality: a part that took a repair and then printed is a
    printable gold part that happens to have a repair pair attached. Folding that into the bucket
    threw away the gold label for the most instructive cases in the corpus.
    """

    bucket: str
    reasons: tuple[str, ...]
    failed_index: int | None = None
    repair_used: bool = False
    repair_kind: str | None = None


@dataclass(frozen=True)
class ManifestRecord:
    """One curated case as training data, with provenance and bucket reasons.

    ``program`` is ``None`` only when the final attempt produced no extractable
    program (for example a contract violation); ``failed_program`` and
    ``feedback`` are set only for repair buckets.
    """

    case_id: str
    split: str
    family: str
    tier: int
    bucket: str
    bucket_reasons: tuple[str, ...]
    prompt: str
    program: str | None
    failed_program: str | None
    feedback: dict | None
    spec_hash: str | None
    prompt_hash: str
    program_hash: str
    measurement: dict | None
    print_verdict: dict | None
    provenance: dict
    repair_used: bool = False
    repair_kind: str | None = None
    # A revision is two turns. Pairing the first prompt with the second program would teach the
    # model to answer a request with a change nobody asked for, so the history travels with the row.
    turn: int = 1
    # The reply as the teacher sent it. ``program`` is the extracted code, which is what a repair
    # pairs with; a decline has no code, so its prose only exists here.
    response: str | None = None
    followup: str | None = None
    history_program: str | None = None
    refusal: dict | None = None

    def to_dict(self) -> dict:
        return {
            "case_id": self.case_id,
            "split": self.split,
            "family": self.family,
            "tier": self.tier,
            "bucket": self.bucket,
            "bucket_reasons": list(self.bucket_reasons),
            "prompt": self.prompt,
            "program": self.program,
            "failed_program": self.failed_program,
            "feedback": self.feedback,
            "spec_hash": self.spec_hash,
            "prompt_hash": self.prompt_hash,
            "program_hash": self.program_hash,
            "measurement": self.measurement,
            "print_verdict": self.print_verdict,
            "provenance": self.provenance,
            "repair_used": self.repair_used,
            "repair_kind": self.repair_kind,
            "turn": self.turn,
            "response": self.response,
            "followup": self.followup,
            "history_program": self.history_program,
            "refusal": self.refusal,
        }


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _number(attempt: dict) -> int | str:
    return attempt.get("attempt", "?")


def _execution(attempt: dict) -> dict:
    execution = attempt.get("execution")
    return execution if isinstance(execution, dict) else {}


def _execution_ok(attempt: dict) -> bool:
    return _execution(attempt).get("ok") is True


def _error_code(attempt: dict) -> str | None:
    error = _execution(attempt).get("error")
    if isinstance(error, dict) and isinstance(error.get("code"), str):
        return error["code"]
    return None


def _repairable_error(attempt: dict) -> str | None:
    code = _error_code(attempt)
    return code if code in REPAIRABLE_EXECUTION_ERRORS else None


def _prompt_checks(attempt: dict) -> list[dict]:
    return [check for check in attempt.get("prompt_checks") or () if isinstance(check, dict)]


def _spec_status(attempt: dict) -> str | None:
    check = attempt.get("spec_check")
    if isinstance(check, dict):
        status = check.get("status")
        if status in ("pass", "fail", "unasserted"):
            return status
    return None


def load_rejudged(path: Path) -> dict[tuple[str, int], dict]:
    """Corrected print verdicts from ``scripts/rejudge_prints.py``, keyed by case and attempt.

    A run can be judged against a profile the slicer never loaded: the verdict then looks ordinary
    and measures a printer that does not exist. Re-judging cannot rewrite history, so the correction
    is carried alongside and applied when the manifest is built.
    """
    corrected: dict[tuple[str, int], dict] = {}
    for line in Path(path).read_text().splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if row.get("new_ready") is None:
            continue
        corrected[(row["case_id"], int(row["attempt"]))] = {
            "print_ready": row["new_ready"],
            "hard_warnings": list(row.get("new_warnings") or []),
        }
    return corrected


def _apply_rejudged(
    attempts: list[dict], case_id: str, rejudged: dict[tuple[str, int], dict] | None
) -> list[dict]:
    """Overlay corrected print verdicts onto a case's attempts, leaving everything else alone."""
    if not rejudged:
        return attempts
    patched = []
    for attempt in attempts:
        correction = rejudged.get((case_id, int(attempt.get("attempt") or 0)))
        if correction is None:
            patched.append(attempt)
            continue
        original = attempt.get("print_verdict")
        merged = {**(original if isinstance(original, dict) else {}), **correction}
        patched.append({**attempt, "print_verdict": merged})
    return patched


def _print_ready(attempt: dict) -> bool | None:
    verdict = attempt.get("print_verdict")
    if isinstance(verdict, dict):
        ready = verdict.get("print_ready")
        if isinstance(ready, bool):
            return ready
    return None


def _slice_error(attempt: dict) -> str | None:
    error = attempt.get("error")
    if isinstance(error, dict) and error.get("code") == "slice_error":
        return "slice_error"
    return None


def _program(attempt: dict) -> str | None:
    program = attempt.get("program")
    return program if isinstance(program, str) else None


def _repair_classification(attempts: Sequence[dict]) -> Classification | None:
    """Classify a repaired case whose final attempt reached correctness gold."""
    final_ready = _print_ready(attempts[-1])
    if final_ready is False:
        # The final attempt did not pass the print check, so it reached neither
        # gold nor printable_gold; routing belongs to the print branch.
        return None
    spec_failure: int | None = None
    print_failure: int | None = None
    runtime_failure: int | None = None
    for index in range(len(attempts) - 2, -1, -1):
        attempt = attempts[index]
        if _execution_ok(attempt):
            status = _spec_status(attempt)
            if status == "fail" and spec_failure is None:
                spec_failure = index
            elif status == "pass" and _print_ready(attempt) is False and print_failure is None:
                print_failure = index
        elif _repairable_error(attempt) is not None and runtime_failure is None:
            runtime_failure = index

    teacher_failure = spec_failure
    if print_failure is not None and final_ready is True:
        teacher_failure = (
            print_failure if teacher_failure is None else max(teacher_failure, print_failure)
        )
    if teacher_failure is not None:
        attempt = attempts[teacher_failure]
        check = "spec" if _spec_status(attempt) == "fail" else "print"
        return Classification(
            TEACHER_REPAIRED,
            (
                f"attempt {_number(attempt)} failed the {check} check and a later attempt passed",
            ),
            teacher_failure,
        )
    if runtime_failure is not None:
        attempt = attempts[runtime_failure]
        return Classification(
            RUNTIME_REPAIR_PAIR,
            (
                f"attempt {_number(attempt)} failed with repairable execution error "
                f"{_repairable_error(attempt)} and a later attempt passed",
            ),
            runtime_failure,
        )
    return None


def classify_attempts(attempts: Sequence[dict]) -> Classification:
    """Assign one bucket to the ordered attempt sequence of a curated case.

    The bucket reports the weakest property that is actually known, so a case is never labelled
    by its strongest claim. Verified geometry that did not slice is unprintable, not verified;
    a part that took a repair and then printed is still printable gold, with the repair recorded
    as provenance.
    """
    if not attempts:
        raise ValueError("cannot classify a case with no attempts")
    final = attempts[-1]
    number = _number(final)
    refusal = final.get("refusal") or {}
    if refusal.get("expected"):
        if refusal.get("observed"):
            return Classification(
                REFUSED_CORRECTLY,
                (f"final attempt {number} declined a request that cannot be met",),
            )
        return Classification(
            IGNORED_IMPOSSIBLE,
            (f"final attempt {number} built a request it was asked to decline",),
        )
    repair = _repair_classification(attempts)
    repair_fields = {
        "repair_used": repair is not None,
        "repair_kind": None if repair is None else repair.bucket,
        "failed_index": None if repair is None else repair.failed_index,
    }

    if not _execution_ok(final):
        code = _error_code(final)
        reason = f"final attempt {number} did not execute"
        if code is not None:
            reason += f" ({code})"
        return Classification(FAILED, (reason,), **repair_fields)

    status = _spec_status(final)
    if status == "fail":
        return Classification(
            VALID_BUT_WRONG,
            (f"final attempt {number} executed but spec_status=fail",),
            **repair_fields,
        )

    prompt_checks = _prompt_checks(final)
    prompt_failures = [check for check in prompt_checks if check.get("status") == "fail"]
    passes = sum(1 for check in prompt_checks if check.get("status") == "pass")
    if prompt_failures:
        return Classification(
            VALID_BUT_WRONG,
            (
                f"final attempt {number} executed but {len(prompt_failures)} prompt-stated "
                "dimension(s) do not match",
            ),
            **repair_fields,
        )

    shape_failures = [
        check
        for check in final.get("archetype_checks") or []
        if check.get("status") == "fail"
    ]
    if shape_failures:
        return Classification(
            VALID_BUT_WRONG,
            (
                f"final attempt {number} executed but "
                f"{len(shape_failures)} shape check(s) the object implies do not hold",
            ),
            **repair_fields,
        )

    prompt_verified = status in (None, "unasserted") and passes > 0
    spec_verified = status == "pass"
    if not (prompt_verified or spec_verified):
        label = "no spec" if status is None else "spec_status=unasserted"
        return Classification(
            EXECUTION_ONLY,
            (f"final attempt {number} executed with {label}; correctness not verified",),
            **repair_fields,
        )

    verified_by = "spec_status=pass" if spec_verified else "prompt-stated dimensions"
    if _slice_error(final) is not None:
        return Classification(
            SPEC_CORRECT_UNPRINTABLE,
            (f"final attempt {number} executed with {verified_by} but slice_error",),
            **repair_fields,
        )
    ready = _print_ready(final)
    if ready is False:
        return Classification(
            SPEC_CORRECT_UNPRINTABLE,
            (f"final attempt {number} executed with {verified_by} but print_ready=false",),
            **repair_fields,
        )
    reasons = [f"final attempt {number} executed with {verified_by}"]
    if ready is True:
        reasons.append("print_ready=true")
    else:
        reasons.append("no print verdict recorded")
    if spec_verified and ready is not True:
        bucket = GOLD
    elif spec_verified:
        bucket = PRINTABLE_GOLD
    else:
        bucket = PROMPT_VERIFIED
    return Classification(bucket, tuple(reasons), **repair_fields)


def _load_index(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path}: corrupt curation index: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"{path}: curation index must be a JSON object")
    return data


def _load_attempts(path: Path) -> list[dict]:
    if not path.exists():
        return []
    attempts = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            data = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{line_number}: corrupt attempt record: {exc}") from exc
        if not isinstance(data, dict):
            raise ValueError(f"{path}:{line_number}: attempt record must be a JSON object")
        attempts.append(data)
    return attempts


def _family_from_case_id(case_id: str) -> str:
    for segment in case_id.lower().split("-"):
        family = FAMILY_PREFIXES.get(segment)
        if family is not None:
            return family
    raise ValueError(
        f"cannot derive a family from case id {case_id!r}; pass cases= with the authored case bank"
    )


def _reject_servo(case_id: str, family: str) -> None:
    if "servo" in case_id.lower() or "servo" in family.lower():
        raise ValueError(f"servo case {case_id!r} cannot enter a dataset manifest")


def _identity(
    case_id: str, index: dict, prompt: str, case: Case | None
) -> tuple[str, int, str]:
    """Resolve split, tier, and family, preferring the authored case bank."""
    provenance = index.get("provenance") or {}
    if case is not None:
        if case.prompt != prompt:
            raise ValueError(
                f"case {case_id!r} prompt does not match the curated prompt"
            )
        split, tier, family = case.split, case.tier, case.family
    else:
        split = provenance.get("split")
        tier = provenance.get("tier")
        family = _family_from_case_id(case_id)
    if split not in MANIFEST_SPLITS:
        raise ValueError(f"case {case_id!r}: unsupported split {split!r}")
    if tier not in TIERS:
        raise ValueError(f"case {case_id!r}: unsupported tier {tier!r}")
    _reject_servo(case_id, family)
    if family not in FAMILIES:
        raise ValueError(f"case {case_id!r}: unsupported family {family!r}")
    return split, tier, family


class _SkipCase(Exception):
    """A curated case that cannot become a training row, reported rather than raised."""


def _turns(attempts: Sequence[dict]) -> tuple[list[dict], list[dict], bool]:
    """Split a case into its first-turn and follow-up attempts.

    Returns the two lists plus whether the case has a second turn at all. A revision row is only
    usable when the first turn produced a program to revise: without one the follow-up refers to a
    part that does not exist.
    """
    first = [attempt for attempt in attempts if attempt.get("turn", 1) == 1]
    second = [attempt for attempt in attempts if attempt.get("turn", 1) == 2]
    return first, second, bool(second)


def _record(
    case_id: str,
    index: dict,
    attempts: Sequence[dict],
    case: Case | None,
) -> ManifestRecord:
    prompt = attempts[0].get("prompt")
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError(f"case {case_id!r}: curated attempts carry no prompt")
    split, tier, family = _identity(case_id, index, prompt, case)
    first_turn, second_turn, two_turn = _turns(attempts)
    history_program = None
    followup = None
    if two_turn:
        accepted = [attempt for attempt in first_turn if _program(attempt)]
        if not accepted:
            raise _SkipCase(
                "a revision whose first turn produced no program has nothing to revise"
            )
        history_program = _program(accepted[-1])
        followup = _followup(second_turn, case)
        if followup is None or followup.strip() == prompt.strip():
            # Evidence from before an attempt recorded the prompt it answered: turn two carries
            # turn one's text, so the transcript would say the same request twice.
            raise _SkipCase(
                "turn two repeats the request: curated before attempts recorded their own prompt"
            )
        attempts = second_turn
    classification = classify_attempts(attempts)
    final = attempts[-1]
    failed_program = None
    feedback = None
    if classification.failed_index is not None:
        failed_program = _program(attempts[classification.failed_index])
        next_attempt = attempts[classification.failed_index + 1]
        feedback = next_attempt.get("feedback")
        if not isinstance(feedback, dict):
            feedback = None
    program = _program(final)
    metadata = final.get("metadata") or {}
    spec_hash = metadata.get("spec_hash")
    if spec_hash is None:
        spec_hash = (index.get("provenance") or {}).get("spec_hash")
    measurement = _execution(final).get("measurement")
    response = final.get("response")
    print_verdict = final.get("print_verdict")
    return ManifestRecord(
        case_id=case_id,
        split=split,
        family=family,
        tier=tier,
        bucket=classification.bucket,
        bucket_reasons=classification.reasons,
        prompt=prompt,
        program=program,
        failed_program=failed_program,
        feedback=feedback,
        spec_hash=spec_hash if isinstance(spec_hash, str) else None,
        prompt_hash=_sha256_text(prompt),
        program_hash=_sha256_text(program or ""),
        measurement=measurement if isinstance(measurement, dict) else None,
        print_verdict=print_verdict if isinstance(print_verdict, dict) else None,
        provenance={field: metadata.get(field) for field in TEACHER_FIELDS},
        repair_used=classification.repair_used,
        repair_kind=classification.repair_kind,
        response=response if isinstance(response, str) else None,
        turn=2 if two_turn else 1,
        followup=followup,
        history_program=history_program,
        refusal=final.get("refusal") if isinstance(final.get("refusal"), dict) else None,
    )


def _followup(attempts: Sequence[dict], case: Case | None) -> str | None:
    """The second user turn, which ``curation.json`` does not store.

    The prompt on a turn-two attempt is the follow-up, so it is read from there when the authored
    case bank is not at hand.
    """
    if case is not None and case.followup:
        return case.followup
    for attempt in attempts:
        if attempt.get("turn", 1) == 2 and isinstance(attempt.get("prompt"), str):
            return attempt["prompt"]
    return None


def _report_skip(case_id: str, reason: str) -> None:
    print(f"dataset: skipping case {case_id!r}: {reason}", file=sys.stderr)


def build_manifest(
    runs_dir: Path,
    output_path: Path,
    *,
    cases: Sequence[Case] | None = None,
    rejudged: dict[tuple[str, int], dict] | None = None,
) -> tuple[ManifestRecord, ...]:
    """Build, deduplicate, sort, and write the manifest from curated runs.

    Only complete cases with at least one attempt are manifested; anything else
    is reported on stderr and skipped so a partially curated case can never
    reach a split guard or a training gate. A servo case id or family aborts
    the build, while a prompt that mentions "servo" only skips that case. When
    ``cases`` is given it is the authoritative identity source and every
    curated case id must appear in it.
    """
    runs_dir = Path(runs_dir)
    if not runs_dir.is_dir():
        raise ValueError(f"{runs_dir}: no curated case directories")
    bank = None
    if cases is not None:
        bank = {case.case_id: case for case in cases}
        for case in cases:
            _reject_servo(case.case_id, case.family)

    collected = []
    for case_dir in sorted(path for path in runs_dir.iterdir() if path.is_dir()):
        case_id = case_dir.name
        if "servo" in case_id.lower():
            raise ValueError(f"servo case {case_id!r} cannot enter a dataset manifest")
        index_path = case_dir / INDEX_FILE
        if not index_path.is_file():
            _report_skip(case_id, "no curation.json")
            continue
        index = _load_index(index_path)
        if index.get("complete") is not True:
            _report_skip(case_id, f"curation incomplete (status={index.get('status')!r})")
            continue
        attempts = _apply_rejudged(
            _load_attempts(case_dir / ATTEMPTS_FILE), case_id, rejudged
        )
        if not attempts:
            _report_skip(case_id, "no attempt records")
            continue
        prompt = attempts[0].get("prompt")
        if isinstance(prompt, str) and "servo" in prompt.lower():
            _report_skip(case_id, "prompt mentions servo")
            continue
        case = None
        if bank is not None:
            case = bank.get(case_id)
            if case is None:
                raise ValueError(
                    f"case id {case_id!r} is missing from the supplied case bank"
                )
        try:
            collected.append(_record(case_id, index, attempts, case))
        except _SkipCase as exc:
            _report_skip(case_id, str(exc))

    ordered = tuple(
        sorted(deduplicate(collected), key=lambda record: (record.family, record.case_id))
    )
    _write_manifest(output_path, ordered)
    return ordered


def deduplicate(records: Sequence[ManifestRecord]) -> tuple[ManifestRecord, ...]:
    """Keep the first record for each exact ``(spec, prompt, program)`` hash.

    The follow-up is part of the key: the same first prompt with two different revisions is two
    different conversations, not a duplicate.
    """
    seen: set[tuple] = set()
    kept = []
    for record in records:
        key = (
            record.spec_hash,
            record.prompt_hash,
            record.program_hash,
            record.followup,
        )
        if key in seen:
            continue
        seen.add(key)
        kept.append(record)
    return tuple(kept)


def assert_no_split_leakage(
    train: Sequence[ManifestRecord], held_out: Sequence[ManifestRecord]
) -> None:
    """Reject any train/held-out pair that overlaps by prompt, numbers, or wording."""
    held = [(record, normalize_prompt(record.prompt)) for record in held_out]
    for train_record in train:
        train_prompt = normalize_prompt(train_record.prompt)
        for held_record, held_prompt in held:
            if train_prompt == held_prompt:
                raise ValueError(
                    f"split leakage: train case {train_record.case_id!r} and held-out "
                    f"case {held_record.case_id!r} have an identical normalized prompt"
                )
            if numeric_signature(train_record.family, train_record.prompt) == numeric_signature(
                held_record.family, held_record.prompt
            ):
                raise ValueError(
                    f"split leakage: train case {train_record.case_id!r} and held-out "
                    f"case {held_record.case_id!r} have an identical numeric signature"
                )
            ratio = SequenceMatcher(None, train_prompt, held_prompt).ratio()
            if ratio >= SIMILARITY_THRESHOLD:
                raise ValueError(
                    f"split leakage: train case {train_record.case_id!r} and held-out "
                    f"case {held_record.case_id!r} have prompt similarity {ratio:.3f} "
                    f"at or above {SIMILARITY_THRESHOLD}"
                )


def _write_manifest(output_path: Path, records: Sequence[ManifestRecord]) -> None:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    text = "".join(
        json.dumps(record.to_dict(), sort_keys=True, allow_nan=False) + "\n"
        for record in records
    )
    output_path.write_text(text, encoding="utf-8")
