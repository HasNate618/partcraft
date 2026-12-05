"""Offline case loading, validation, normalization, scoring, and pilot reporting.

Case files are hand-authored data: a prompt is written after its reference
``PartSpec`` so the prompt numbers can be checked against the spec. Nothing on
the runtime path imports this module and a case's spec is never produced from a
conversation. ``summarize_pilot`` consumes already-scored per-case dictionaries;
the pilot plan samples fresh specs and excludes every prompt/spec that collides
with the authored dev/eval bank.

``score_case`` is total: it never raises on missing optional evidence and never
drops a failure. ``exec``/``spec_pass``/``print_ready``/``error_code`` summarise
the receipt's final ``execution``/``print_verdict`` (``None`` when that evidence
is absent), and the per-attempt fields are their first/last-attempt equivalents:

- ``attempt_count`` -- ``len(receipt["attempts"])``, 0 when absent or empty;
- ``first_exec``/``final_exec`` -- whether that attempt's execution was ``ok``;
- ``first_spec_pass``/``final_spec_pass`` -- ``check_spec(...).status == "pass"``
  for that attempt, always ``None`` when the attempt did not execute or the
  case is open-ended. A missing measurement can never pass a spec check.

``exec`` and ``spec_pass`` stay the final-evidence summary so a pilot report can
compute execution rate and spec-pass rate as separate numbers.
"""

from __future__ import annotations

import hashlib
import json
import math
import random
import re
import unicodedata
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path

from partcraft.checking import check_spec
from partcraft.requests import RequestSpec
from partcraft.sampler import sample_spec
from partcraft.specs import PartSpec
from partcraft.verbalizer import verbalize

SPLITS = ("dev", "eval")
TIERS = (1, 2, 3)
ASSERTABLE_FAMILIES = ("plate", "block", "l_bracket", "u_bracket")
FAMILIES = (*ASSERTABLE_FAMILIES, "open_ended")

PILOT_SEED = 20261128
PILOT_FAMILIES = ASSERTABLE_FAMILIES
PILOT_PER_FAMILY = 25
PILOT_MAX_ATTEMPTS = 3
PILOT_TIERS = {"plate": 1, "block": 1, "l_bracket": 2, "u_bracket": 2}
PILOT_SIMILARITY_THRESHOLD = 0.92
PILOT_GATE_TIER1_SPEC_PASS = 0.70
PILOT_GATE_EXEC_RATE = 0.90
PILOT_PROMPT_POLICY = "verbatim|noise=False"
REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
PILOT_REFERENCE_CASE_FILES = (
    REPOSITORY_ROOT / "data" / "cases" / "dev.jsonl",
    REPOSITORY_ROOT / "data" / "cases" / "dev_open_ended.jsonl",
    REPOSITORY_ROOT / "data" / "cases" / "eval.jsonl",
    REPOSITORY_ROOT / "data" / "cases" / "eval_open_ended.jsonl",
)

NUMBER_RE = re.compile(r"[-+]?\d+(?:\.\d+)?")
_POLITENESS = re.compile(r"^(?:please|could you|kindly)\b[,\s]*")


@dataclass(frozen=True)
class Case:
    """One hand-authored prompt and, unless open-ended, its reference spec."""

    case_id: str
    split: str
    tier: int
    family: str
    assertable: bool
    spec: PartSpec | None
    prompt: str
    print_intent: bool = False
    # Repair on printing, without making it a gate. A case that wants the teacher to fix a 0.2 mm
    # wall it was never told about sets this; the verdict still measures geometry.
    print_feedback: bool = False
    # The sampled request this prompt was rendered from, when it came from the corpus rather
    # than from a hand-authored spec. Kept so the object, archetype, mechanism and expected
    # refusal survive into scoring: the prompt alone cannot tell a bracket from a bushing.
    request: RequestSpec | None = None
    # The second user turn, when the request is a revision: "Same as before, but 15 mm taller."
    # The teacher answers it after its own program from the first turn, in the same conversation.
    followup: str | None = None


def case_from_spec(
    spec: PartSpec,
    *,
    case_id: str,
    split: str,
    tier: int,
    prompt: str,
) -> Case:
    """Build an assertable case whose family is the spec's kind."""
    return Case(
        case_id=case_id,
        split=split,
        tier=tier,
        family=spec.kind,
        assertable=True,
        spec=spec,
        prompt=prompt,
    )


def load_cases(path: Path) -> tuple[Case, ...]:
    """Parse a JSONL case file, skipping blank lines."""
    cases = []
    for line_number, line in enumerate(Path(path).read_text().splitlines(), start=1):
        if not line.strip():
            continue
        try:
            data = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{line_number}: invalid JSON: {exc}") from exc
        if not isinstance(data, dict):
            raise ValueError(f"{path}:{line_number}: case must be a JSON object")
        try:
            spec_data = data["spec"]
            cases.append(
                Case(
                    case_id=data["case_id"],
                    split=data["split"],
                    tier=data["tier"],
                    family=data["family"],
                    assertable=data["assertable"],
                    spec=None if spec_data is None else PartSpec.from_dict(spec_data),
                    prompt=data["prompt"],
                    print_intent=bool(data.get("print_intent", False)),
                    print_feedback=bool(data.get("print_feedback", False)),
                    request=(
                        None
                        if data.get("request") is None
                        else RequestSpec.from_dict(data["request"])
                    ),
                    followup=data.get("followup"),
                )
            )
        except KeyError as exc:
            raise ValueError(f"{path}:{line_number}: missing case field {exc}") from exc
        except ValueError as exc:
            raise ValueError(f"{path}:{line_number}: invalid case: {exc}") from exc
    return tuple(cases)


def validate_cases(cases: Sequence[Case], *, splits: Sequence[str] = SPLITS) -> None:
    """Reject ids, splits, families, tiers, or spec/prompt shapes a case bank cannot have.

    ``splits`` is a parameter because the curated corpus is built from ``train`` cases, which the
    frozen evaluation bank has no business containing. Widening the module default would let a
    train case into the bank that is supposed to stay untouched.
    """
    seen: set[str] = set()
    for case in cases:
        if not isinstance(case.case_id, str) or not case.case_id.strip():
            raise ValueError("case_id must be a non-empty string")
        if case.case_id in seen:
            raise ValueError(f"case_id must be unique: {case.case_id!r}")
        seen.add(case.case_id)
        if case.split not in splits:
            raise ValueError(
                f"{case.case_id}: unsupported split {case.split!r}; expected one of {tuple(splits)}"
            )
        if case.tier not in TIERS:
            raise ValueError(
                f"{case.case_id}: unsupported tier {case.tier!r}; expected one of {TIERS}"
            )
        if case.family not in FAMILIES:
            raise ValueError(
                f"{case.case_id}: unsupported family {case.family!r}; "
                "servo cases are harness-only"
            )
        if not isinstance(case.prompt, str) or not case.prompt.strip():
            raise ValueError(f"{case.case_id}: prompt must be a non-empty string")
        if case.spec is not None and not isinstance(case.spec, PartSpec):
            raise ValueError(f"{case.case_id}: spec must be a PartSpec or None")
        if case.request is not None:
            if not isinstance(case.request, RequestSpec):
                raise ValueError(f"{case.case_id}: request must be a RequestSpec or None")
            if case.assertable or case.family != "open_ended":
                raise ValueError(
                    f"{case.case_id}: a sampled request is an open-ended, non-assertable case"
                )
        if "servo" in case.family.lower() or "servo" in case.case_id.lower():
            raise ValueError(f"{case.case_id}: servo cases are harness-only")
        if "servo" in case.prompt.lower():
            raise ValueError(f"{case.case_id}: servo cases are harness-only")
        if not isinstance(case.assertable, bool):
            raise ValueError(f"{case.case_id}: assertable must be a boolean")
        if case.assertable and case.spec is None:
            raise ValueError(f"{case.case_id}: assertable cases require a spec")
        if not case.assertable and case.spec is not None:
            raise ValueError(f"{case.case_id}: non-assertable cases must not carry a spec")
        if case.family == "open_ended":
            if case.assertable:
                raise ValueError(f"{case.case_id}: open_ended cases cannot be assertable")
            continue
        if not case.assertable:
            raise ValueError(
                f"{case.case_id}: non-assertable cases must use the open_ended family"
            )
        if case.family not in ASSERTABLE_FAMILIES:
            raise ValueError(f"{case.case_id}: unsupported assertable family {case.family!r}")
        if case.spec is not None and case.spec.kind != case.family:
            raise ValueError(
                f"{case.case_id}: family {case.family!r} does not match "
                f"spec kind {case.spec.kind!r}"
            )


def normalize_prompt(text: str) -> str:
    """NFKC, lowercase, collapsed whitespace, and no leading politeness prefix."""
    normalized = unicodedata.normalize("NFKC", text).lower()
    normalized = " ".join(normalized.split())
    return _POLITENESS.sub("", normalized).strip()


def numeric_signature(family: str, prompt: str) -> tuple[str, tuple[str, ...]]:
    """Return the family and the numeric tokens of a normalized prompt."""
    return (family, tuple(NUMBER_RE.findall(normalize_prompt(prompt))))


def _execution_ok(execution: object) -> bool | None:
    if not isinstance(execution, dict):
        return None
    ok = execution.get("ok")
    return ok if isinstance(ok, bool) else None


def _measurement(execution: object) -> dict | None:
    if not isinstance(execution, dict):
        return None
    measurement = execution.get("measurement")
    return measurement if isinstance(measurement, dict) else None


def _attempt_execution(attempt: object) -> object:
    """Unwrap an attempt record that nests its execution, as the pilot records do.

    ``score_case`` accepts two shapes: a receipt whose ``attempts`` are bare execution dicts, and
    the curated pilot shape where each attempt carries ``execution`` and ``print_verdict``. Reading
    ``ok`` off the wrapper returned ``None`` for every attempt, which turned both spec-pass rates
    into ``None`` and made the gate fail closed at zero on a run where every case passed.
    """
    if isinstance(attempt, dict) and isinstance(attempt.get("execution"), dict):
        return attempt["execution"]
    return attempt


def _attempt_spec_pass(case: Case, execution: object) -> bool | None:
    if not case.assertable or case.spec is None:
        return None
    if _execution_ok(execution) is not True:
        return None
    return check_spec(case.spec, _measurement(execution)).status == "pass"


def _attempts(receipt: dict) -> list:
    attempts = receipt.get("attempts")
    return attempts if isinstance(attempts, list) else []


def score_case(case: Case, receipt: dict) -> dict:
    """Score one case against a harness receipt without dropping failures."""
    receipt = receipt if isinstance(receipt, dict) else {}
    execution = receipt.get("execution")
    execution_ok = _execution_ok(execution)

    if case.assertable and case.spec is not None:
        if execution_ok is True:
            spec_check = check_spec(case.spec, _measurement(execution))
            spec_pass: bool | None = spec_check.status == "pass"
            unasserted_count = len(spec_check.unasserted)
        else:
            spec_pass = False
            unasserted_count = 0
    else:
        spec_pass = None
        unasserted_count = 0

    verdict = receipt.get("print_verdict")
    print_ready = None
    if isinstance(verdict, dict):
        ready = verdict.get("print_ready")
        if isinstance(ready, bool):
            print_ready = ready

    error_code = None
    if isinstance(execution, dict):
        error = execution.get("error")
        if isinstance(error, dict) and isinstance(error.get("code"), str):
            error_code = error["code"]

    attempts = _attempts(receipt)
    first = attempts[0] if attempts else None
    final = attempts[-1] if attempts else None
    return {
        "case_id": case.case_id,
        "tier": case.tier,
        "family": case.family,
        "exec": execution_ok,
        "error_code": error_code,
        "spec_pass": spec_pass,
        "unasserted_count": unasserted_count,
        "print_ready": print_ready,
        "attempt_count": len(attempts),
        "first_exec": None if first is None else _execution_ok(_attempt_execution(first)),
        "first_spec_pass": _attempt_spec_pass(case, _attempt_execution(first)),
        "final_exec": None if final is None else _execution_ok(_attempt_execution(final)),
        "final_spec_pass": _attempt_spec_pass(case, _attempt_execution(final)),
    }


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _spec_hash(spec: PartSpec) -> str:
    return _sha256_text(json.dumps(spec.to_dict(), sort_keys=True))


def _bools(records: Sequence[dict], key: str) -> list[bool]:
    return [value for record in records if isinstance(value := record.get(key), bool)]


def _rate(values: Sequence[bool]) -> float | None:
    return sum(values) / len(values) if values else None


def _int_values(records: Sequence[dict], key: str) -> list[int]:
    return [
        value
        for record in records
        if isinstance(value := record.get(key), int) and not isinstance(value, bool)
    ]


def _repair_flag(record: dict) -> bool | None:
    explicit = record.get("repair_used")
    if isinstance(explicit, bool):
        return explicit
    attempts = record.get("attempt_count")
    if isinstance(attempts, int) and not isinstance(attempts, bool):
        return attempts > 1
    return None


def _nearest_rank(values: Sequence[float], percentile: float) -> float:
    ordered = sorted(values)
    rank = math.ceil(percentile * len(ordered))
    return ordered[max(rank, 1) - 1]


def _usage_totals(records: Sequence[dict]) -> tuple[int | None, int | None]:
    prompt_tokens = 0
    completion_tokens = 0
    seen = False
    for record in records:
        usage = record.get("usage")
        if not isinstance(usage, dict):
            continue
        prompt = usage.get("prompt_tokens")
        completion = usage.get("completion_tokens")
        if isinstance(prompt, int) and not isinstance(prompt, bool):
            prompt_tokens += prompt
            seen = True
        if isinstance(completion, int) and not isinstance(completion, bool):
            completion_tokens += completion
            seen = True
    return (prompt_tokens, completion_tokens) if seen else (None, None)


def _transport_failures(records: Sequence[dict]) -> int:
    return sum(
        1
        for record in records
        if record.get("transport_failure") is True or bool(record.get("transport_error"))
    )


def _metrics(records: Sequence[dict]) -> dict:
    """Compute the report metrics for one group of scored records."""
    repairs = [flag for record in records if (flag := _repair_flag(record)) is not None]
    repaired = [record for record in records if _repair_flag(record) is True]
    repair_successes = [
        record["final_spec_pass"]
        for record in repaired
        if isinstance(record.get("final_spec_pass"), bool)
    ]
    unasserted = _int_values(records, "unasserted_count")
    prompt_tokens, completion_tokens = _usage_totals(records)
    latencies = [
        value
        for record in records
        if isinstance(value := record.get("latency_s"), (int, float))
        and not isinstance(value, bool)
    ]
    error_codes = Counter(
        value
        for record in records
        if isinstance(value := record.get("error_code"), str) and value
    )
    return {
        "cases": len(records),
        "exec_rate_evidence_weighted": _rate(_bools(records, "exec")),
        "first_spec_pass_rate": _rate(_bools(records, "first_spec_pass")),
        "final_spec_pass_rate": _rate(_bools(records, "final_spec_pass")),
        "repair_used_rate": _rate(repairs),
        "repair_success_rate": _rate(repair_successes),
        "print_ready_rate": _rate(_bools(records, "print_ready")),
        "error_classes": dict(sorted(error_codes.items())),
        "unasserted_total": sum(unasserted) if unasserted else None,
        "unasserted_mean": (sum(unasserted) / len(unasserted)) if unasserted else None,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "latency_p50_s": _nearest_rank(latencies, 0.50) if latencies else None,
        "latency_p95_s": _nearest_rank(latencies, 0.95) if latencies else None,
        "transport_failures": _transport_failures(records),
    }


def _grouped(records: Sequence[dict], key: str, predicate) -> dict:
    groups: dict = {}
    for record in records:
        value = record.get(key)
        if predicate(value):
            groups.setdefault(value, []).append(record)
    return {value: _metrics(groups[value]) for value in sorted(groups)}


def _gate_rate(records: Sequence[dict], key: str) -> float | None:
    """Rate over every record, counting absent evidence as not passed."""
    if not records:
        return None
    return sum(1 for record in records if record.get(key) is True) / len(records)


def summarize_pilot(records: Sequence[dict]) -> dict:
    """Summarise scored pilot records without merging first and final attempts.

    ``first_spec_pass_rate`` and ``final_spec_pass_rate`` always come from the
    separate ``first_spec_pass`` and ``final_spec_pass`` fields. ``repair_used``
    is read when present and otherwise derived from ``attempt_count > 1``.
    Rates use only records that carry boolean evidence; a group with no evidence
    reports ``None`` rather than 0 or 1. Those display rates are suffixed
    ``_evidence_weighted`` where they are also gate conditions. Gate conditions
    instead count every record and treat absent evidence as not passed, exposed as
    ``gate_exec_rate`` and ``gate_tier1_final_spec_pass_rate``. Percentiles use the
    nearest rank without interpolation. ``gate_passed`` is measured, never assumed:
    tier-1 final spec pass >= 70%, overall execution >= 90%, every case
    receipt-complete, and zero required unasserted fields on every case.
    """
    records = list(records)
    metrics = _metrics(records)
    tier1 = [record for record in records if record.get("tier") == 1]
    unasserted_values = _int_values(records, "unasserted_count")
    receipts_complete = bool(records) and all(
        record.get("receipt_complete") is True for record in records
    )
    metrics["tier1_final_spec_pass_rate_evidence_weighted"] = _rate(
        _bools(tier1, "final_spec_pass")
    )
    metrics["gate_exec_rate"] = _gate_rate(records, "exec")
    metrics["gate_tier1_final_spec_pass_rate"] = _gate_rate(tier1, "final_spec_pass")
    metrics["receipts_complete"] = receipts_complete
    metrics["unasserted_evidence_complete"] = len(unasserted_values) == len(records)
    metrics["gate_thresholds"] = {
        "tier1_final_spec_pass_rate": PILOT_GATE_TIER1_SPEC_PASS,
        "exec_rate": PILOT_GATE_EXEC_RATE,
        "receipts_complete": True,
        "unasserted_total": 0,
    }
    metrics["gate_passed"] = (
        metrics["gate_tier1_final_spec_pass_rate"] is not None
        and metrics["gate_tier1_final_spec_pass_rate"] >= PILOT_GATE_TIER1_SPEC_PASS
        and metrics["gate_exec_rate"] is not None
        and metrics["gate_exec_rate"] >= PILOT_GATE_EXEC_RATE
        and receipts_complete
        and metrics["unasserted_evidence_complete"]
        and metrics["unasserted_total"] == 0
    )
    metrics["families"] = _grouped(
        records, "family", lambda value: isinstance(value, str) and bool(value)
    )
    metrics["tiers"] = _grouped(
        records, "tier", lambda value: isinstance(value, int) and not isinstance(value, bool)
    )
    return metrics


def sample_pilot_specs(
    *,
    seed: int = PILOT_SEED,
    per_family: int = PILOT_PER_FAMILY,
    families: Sequence[str] = PILOT_FAMILIES,
) -> list[tuple[str, PartSpec]]:
    """Sample the stratified pilot specs from one seeded generator.

    Families are visited in ``PILOT_FAMILIES`` order, so the same seed and
    per-family count always produce the same ordered ``(family, spec)`` list.
    """
    if per_family < 0:
        raise ValueError("per_family must be non-negative")
    rng = random.Random(seed)
    return [
        (family, sample_spec(rng, kind=family))
        for family in families
        for _ in range(per_family)
    ]


def _reference_index(cases: Sequence[Case]) -> dict:
    prompt_hashes: dict[str, str] = {}
    spec_hashes: dict[str, str] = {}
    prompts: list[tuple[str, str, tuple[str, tuple[str, ...]]]] = []
    for case in cases:
        prompt_hashes.setdefault(_sha256_text(case.prompt), case.case_id)
        if case.spec is not None:
            spec_hashes.setdefault(_spec_hash(case.spec), case.case_id)
        prompts.append(
            (
                case.case_id,
                normalize_prompt(case.prompt),
                numeric_signature(case.family, case.prompt),
            )
        )
    return {
        "prompt_hashes": prompt_hashes,
        "spec_hashes": spec_hashes,
        "prompts": prompts,
    }


def _collision_reason(
    family: str,
    prompt: str,
    prompt_hash: str,
    spec_hash: str,
    reference: dict,
) -> str | None:
    matched = reference["prompt_hashes"].get(prompt_hash)
    if matched is not None:
        return f"prompt hash matches {matched}"
    matched = reference["spec_hashes"].get(spec_hash)
    if matched is not None:
        return f"spec hash matches {matched}"
    normalized = normalize_prompt(prompt)
    signature = numeric_signature(family, prompt)
    for other_id, other_prompt, other_signature in reference["prompts"]:
        if normalized == other_prompt:
            return f"normalized prompt matches {other_id}"
        if signature == other_signature:
            return f"numeric signature matches {other_id}"
    for other_id, other_prompt, _ in reference["prompts"]:
        ratio = SequenceMatcher(None, normalized, other_prompt).ratio()
        if ratio >= PILOT_SIMILARITY_THRESHOLD:
            return f"near-duplicate of {other_id} (ratio {ratio:.3f})"
    return None


def build_pilot_plan(
    case_files: Sequence[Path] | None = None,
    *,
    seed: int = PILOT_SEED,
    per_family: int = PILOT_PER_FAMILY,
    max_attempts: int = PILOT_MAX_ATTEMPTS,
) -> dict:
    """Build the deterministic 100-request pilot plan without writing anything.

    The plan names every sampled spec and the family/tier it was assigned to so
    a reviewer can replay the sample. A candidate is excluded when its prompt
    hash, spec hash, normalized prompt, or numeric signature matches an authored
    dev/eval case, or when its normalized prompt is a near-duplicate at or above
    the split-guard threshold.
    """
    paths = PILOT_REFERENCE_CASE_FILES if case_files is None else tuple(case_files)
    reference_cases: list[Case] = []
    for path in paths:
        reference_cases.extend(load_cases(path))
    validate_cases(reference_cases)
    reference = _reference_index(reference_cases)

    strata = {
        family: {"tier": PILOT_TIERS[family], "sampled": 0, "candidates": 0}
        for family in PILOT_FAMILIES
    }
    candidates: list[dict] = []
    excluded: list[dict] = []
    sampled = sample_pilot_specs(seed=seed, per_family=per_family)
    for family, spec in sampled:
        strata[family]["sampled"] += 1
        index = strata[family]["sampled"]
        case_id = f"pilot-{family.replace('_', '')}-{index:03d}"
        prompt = verbalize(spec, noise=False)
        prompt_hash = _sha256_text(prompt)
        spec_hash = _spec_hash(spec)
        reason = _collision_reason(family, prompt, prompt_hash, spec_hash, reference)
        if reason is not None:
            excluded.append(
                {
                    "case_id": case_id,
                    "prompt_hash": prompt_hash,
                    "spec_hash": spec_hash,
                    "reason": reason,
                }
            )
            continue
        strata[family]["candidates"] += 1
        candidates.append(
            {
                "case_id": case_id,
                "split": "dev",
                "family": family,
                "tier": PILOT_TIERS[family],
                "prompt": prompt,
                "spec": spec.to_dict(),
                "spec_hash": spec_hash,
                "prompt_hash": prompt_hash,
            }
        )

    return {
        "schema_version": 1,
        "seed": seed,
        "prompt_policy": PILOT_PROMPT_POLICY,
        "spec_count": len(sampled),
        "per_family": per_family,
        "family_strata": strata,
        "candidate_count": len(candidates),
        "max_attempts": max_attempts,
        "estimated_max_generations": len(candidates) * max_attempts,
        "excluded_hashes": sorted(excluded, key=lambda entry: entry["case_id"]),
        "candidates": candidates,
    }


def _read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path}: corrupt JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a JSON object")
    return data


def _read_jsonl(path: Path) -> list[dict]:
    records = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            data = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{line_number}: corrupt JSON: {exc}") from exc
        if not isinstance(data, dict):
            raise ValueError(f"{path}:{line_number}: expected a JSON object")
        records.append(data)
    return records


def _receipt_is_complete(path: Path) -> bool:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    return isinstance(data, dict) and bool(data)


def _receipts_complete(case_dir: Path, index: dict, attempts: Sequence[dict]) -> bool:
    if index.get("complete") is not True:
        return False
    for attempt in attempts:
        run_id = attempt.get("run_id")
        if not isinstance(run_id, str) or not run_id:
            return False
        if not _receipt_is_complete(case_dir / "runs" / run_id / "receipt.json"):
            return False
    return True


def _degraded_record(case: Case, index: dict) -> dict:
    """Represent a case whose first teacher call never produced an attempt."""
    tier = index.get("tier")
    if not isinstance(tier, int) or isinstance(tier, bool):
        tier = case.tier
    family = index.get("family")
    if not isinstance(family, str) or not family:
        family = case.family
    return {
        "case_id": case.case_id,
        "tier": tier,
        "family": family,
        "exec": None,
        "spec_pass": None,
        "first_spec_pass": None,
        "final_spec_pass": None,
        "repair_used": False,
        "attempt_count": 0,
        "receipt_complete": False,
        "transport_failure": True,
    }


def load_pilot_records(results_dir: Path, cases: Sequence[Case]) -> list[dict]:
    """Score every completed pilot case under ``results_dir/runs/<case_id>``.

    The records have the same shape as ``score_case`` plus the pilot-only fields
    ``repair_used``, ``usage``, ``latency_s``, ``transport_failure``, and
    ``receipt_complete``. A missing ``curation.json`` is an error. A case whose
    first teacher call failed before producing an attempt is represented as a
    degraded record so a transport failure fails the gate instead of aborting the
    report.
    """
    records = []
    for case in cases:
        case_dir = Path(results_dir) / "runs" / case.case_id
        index_path = case_dir / "curation.json"
        attempts_path = case_dir / "attempts.jsonl"
        if not index_path.is_file():
            raise ValueError(f"{index_path}: pilot case has no curation.json")
        index = _read_json(index_path)
        attempts = _read_jsonl(attempts_path) if attempts_path.is_file() else []
        if not attempts:
            records.append(_degraded_record(case, index))
            continue
        final = attempts[-1]
        receipt = {
            "execution": final.get("execution"),
            "print_verdict": final.get("print_verdict"),
            "attempts": [
                {
                    "execution": attempt.get("execution"),
                    "print_verdict": attempt.get("print_verdict"),
                }
                for attempt in attempts
            ],
        }
        record = score_case(case, receipt)
        prompt_tokens = 0
        completion_tokens = 0
        latency_s = 0.0
        for attempt in attempts:
            usage = attempt.get("usage") or {}
            prompt_tokens += int(usage.get("prompt_tokens") or 0)
            completion_tokens += int(usage.get("completion_tokens") or 0)
            latency_s += float(attempt.get("latency_s") or 0.0)
        record["repair_used"] = len(attempts) > 1
        record["usage"] = {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
        }
        record["latency_s"] = latency_s
        record["transport_failure"] = bool(index.get("transport_error"))
        record["receipt_complete"] = _receipts_complete(case_dir, index, attempts)
        records.append(record)
    return records


def _format_rate(value: float | None) -> str:
    return "n/a" if value is None else f"{value * 100:.1f}%"


def _format_value(value: object) -> str:
    return "n/a" if value is None else str(value)


def _metrics_table(metrics: dict) -> list[str]:
    exec_rate = _format_rate(metrics["exec_rate_evidence_weighted"])
    return [
        "| Metric | Value |",
        "|---|---|",
        f"| Cases | {metrics['cases']} |",
        f"| Execution rate (evidence-weighted) | {exec_rate} |",
        f"| First-attempt spec pass rate | {_format_rate(metrics['first_spec_pass_rate'])} |",
        f"| Final spec pass rate | {_format_rate(metrics['final_spec_pass_rate'])} |",
        f"| Repair usage rate | {_format_rate(metrics['repair_used_rate'])} |",
        f"| Repair success rate | {_format_rate(metrics['repair_success_rate'])} |",
        f"| Print-ready rate | {_format_rate(metrics['print_ready_rate'])} |",
        f"| Unasserted fields (total) | {_format_value(metrics['unasserted_total'])} |",
        f"| Unasserted fields (mean per case) | {_format_value(metrics['unasserted_mean'])} |",
        f"| Prompt tokens | {_format_value(metrics['prompt_tokens'])} |",
        f"| Completion tokens | {_format_value(metrics['completion_tokens'])} |",
        f"| Latency p50 (s) | {_format_value(metrics['latency_p50_s'])} |",
        f"| Latency p95 (s) | {_format_value(metrics['latency_p95_s'])} |",
        f"| Transport failures | {metrics['transport_failures']} |",
    ]


def _group_table(groups: dict) -> list[str]:
    lines = [
        "| Group | Cases | Execution (evidence-weighted) | First spec pass | Final spec pass "
        "| Repair used | Repair success | Print-ready |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for name, metrics in groups.items():
        exec_rate = _format_rate(metrics["exec_rate_evidence_weighted"])
        lines.append(
            f"| {name} | {metrics['cases']} | {exec_rate} "
            f"| {_format_rate(metrics['first_spec_pass_rate'])} "
            f"| {_format_rate(metrics['final_spec_pass_rate'])} "
            f"| {_format_rate(metrics['repair_used_rate'])} "
            f"| {_format_rate(metrics['repair_success_rate'])} "
            f"| {_format_rate(metrics['print_ready_rate'])} |"
        )
    return lines


def _yes_no(value: bool) -> str:
    return "yes" if value else "no"


def _markdown(summary: dict) -> str:
    error_classes = summary["error_classes"]
    tier1_threshold = summary["gate_thresholds"]["tier1_final_spec_pass_rate"]
    exec_threshold = summary["gate_thresholds"]["exec_rate"]
    tier1_measured = summary["gate_tier1_final_spec_pass_rate"]
    exec_measured = summary["gate_exec_rate"]
    unasserted_pass = (
        summary["unasserted_evidence_complete"] and summary["unasserted_total"] == 0
    )
    lines = [
        "# Teacher pilot results",
        "",
        "Measured tables only. The go/no-go decision is recorded by hand below.",
        "",
        "## Overall",
        "",
        *_metrics_table(summary),
        "",
        "## By family",
        "",
        *_group_table(summary["families"]),
        "",
        "## By tier",
        "",
        *_group_table(summary["tiers"]),
        "",
        "## Error classes",
        "",
        "| Error class | Count |",
        "|---|---|",
    ]
    if error_classes:
        lines.extend(f"| {name} | {count} |" for name, count in error_classes.items())
    else:
        lines.append("| none | 0 |")
    lines.extend(
        [
            "",
            "## Gate",
            "",
            "| Condition | Threshold | Measured | Passed |",
            "|---|---|---|---|",
            "| Tier-1 final spec pass | "
            f"{_format_rate(tier1_threshold)} "
            f"| {_format_rate(tier1_measured)} "
            f"| {_yes_no(tier1_measured is not None and tier1_measured >= tier1_threshold)} |",
            "| Overall execution | "
            f"{_format_rate(exec_threshold)} "
            f"| {_format_rate(exec_measured)} "
            f"| {_yes_no(exec_measured is not None and exec_measured >= exec_threshold)} |",
            "| Complete receipts | every case "
            f"| {_yes_no(summary['receipts_complete'])} "
            f"| {_yes_no(summary['receipts_complete'])} |",
            "| Required unasserted fields | 0 "
            f"| {_format_value(summary['unasserted_total'])} "
            f"| {_yes_no(unasserted_pass)} |",
            "",
            f"**Computed gate_passed:** `{str(summary['gate_passed']).lower()}`",
            "",
            "## Decision",
            "",
            "<!-- GO/NO-GO: record the human decision here. -->",
            "",
        ]
    )
    return "\n".join(lines)


def write_pilot_report(
    records: Sequence[dict],
    *,
    summary_path: Path,
    doc_path: Path,
) -> dict:
    """Write ``summary.json`` and the measured Markdown tables for a pilot."""
    summary = summarize_pilot(records)
    summary_path = Path(summary_path)
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(
        json.dumps(summary, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    doc_path = Path(doc_path)
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text(_markdown(summary), encoding="utf-8")
    return summary
