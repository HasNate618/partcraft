"""Which measurements must hold for which kind of part.

A hollowness check is decisive for a bottle and wrong for a bracket: a bracket is *supposed* to be
solid, so asserting ``fill_ratio < 0.45`` on every solid would reject correct work. The archetype
is what the object is, and it decides which of the geometry probes become assertions.

Assertions are declarative dicts evaluated against ``measure.py`` output, never code. Each carries
its provenance so a check derived from the object's own kind can never be mistaken for a number
the user stated.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping

VESSEL_CLOSED = "vessel_closed"
VESSEL_OPEN = "vessel_open"
PANEL = "panel"
SOLID = "solid"

# Objects from partcraft.requests, grouped by what shape they must be.
OBJECT_ARCHETYPES: dict[str, str] = {
    "housing": VESSEL_CLOSED,
    "tray": VESSEL_OPEN,
    "rack": VESSEL_OPEN,
    "cradle": VESSEL_OPEN,
    "chute": VESSEL_OPEN,
    "spool": VESSEL_OPEN,
    "bracket": PANEL,
    "divider": PANEL,
    "cover": PANEL,
    "cap": PANEL,
    "spacer": PANEL,
    "adaptor": SOLID,
    "clamp": SOLID,
    "clip": SOLID,
    "dial": SOLID,
    "guide": SOLID,
    "hinge": SOLID,
    "hook": SOLID,
    "jig": SOLID,
    "knob": SOLID,
    "latch": SOLID,
    "sleeve": SOLID,
    "spindle": SOLID,
    "stand": SOLID,
    "mount": PANEL,
    "foot": SOLID,
    "stopper": SOLID,
    "ferrule": SOLID,
    "bushing": SOLID,
    "collar": SOLID,
    "shim": PANEL,
    "fixture": PANEL,
    "sled": SOLID,
    "roller": SOLID,
    "pulley": SOLID,
    "coupler": SOLID,
    "nozzle": SOLID,
    "grille": PANEL,
    "caddy": VESSEL_OPEN,
    "shelf": PANEL,
    "grommet": SOLID,
    "gland": SOLID,
    "wedge": SOLID,
    "key": SOLID,
    "ring": SOLID,
    # Everyday vessels and mounts, so a bottle is checked for being hollow and a handle is not.
    "bottle": VESSEL_CLOSED,
    "cup": VESSEL_OPEN,
    "funnel": VESSEL_OPEN,
    "planter": VESSEL_OPEN,
    "organizer": VESSEL_OPEN,
    "enclosure": VESSEL_OPEN,
    "case": VESSEL_OPEN,
    "handle": SOLID,
    "dock": SOLID,
}

_TOLERANCE = 0.05


def _check(metric: str, op: str, target: object, reason: str) -> dict:
    return {
        "metric": metric,
        "op": op,
        "target": target,
        "provenance": "inferred_from_object",
        "reason": reason,
    }


ARCHETYPE_CHECKS: dict[str, tuple[dict, ...]] = {
    VESSEL_CLOSED: (
        _check("has_cavity", "eq", True, "a container with no cavity is a solid block"),
        _check("fill_ratio", "lt", 0.85, "a hollow vessel cannot fill most of its bounding box"),
        _check("min_wall_mm", "gte", 1.0, "below 1 mm the wall will not survive printing"),
    ),
    VESSEL_OPEN: (
        _check("has_cavity", "eq", True, "an open tray or rack must have an opening"),
    ),
    PANEL: (),
    SOLID: (),
}


def classify_object(obj: str) -> str:
    """The archetype for one sampled object, defaulting to solid rather than inventing a rule."""
    return OBJECT_ARCHETYPES.get(obj, SOLID)


def checks_for(archetype: str) -> tuple[dict, ...]:
    if archetype not in ARCHETYPE_CHECKS:
        raise ValueError(f"unknown archetype: {archetype!r}")
    return ARCHETYPE_CHECKS[archetype]


def _measure(measurement: Mapping[str, object], metric: str) -> object:
    if metric in measurement:
        return measurement[metric]
    for section_key in ("sections",):
        for section in measurement.get(section_key) or ():
            if isinstance(section, Mapping) and metric in section:
                values = [
                    item[metric]
                    for item in measurement.get(section_key) or ()
                    if isinstance(item, Mapping) and item.get(metric) is not None
                ]
                if values:
                    return min(values)
    return None


def evaluate(
    checks: Iterable[Mapping[str, object]], measurement: Mapping[str, object]
) -> list[dict]:
    """Evaluate declarative checks against a measurement dict; every result keeps its origin."""
    results: list[dict] = []
    for check in checks:
        metric = str(check["metric"])
        op = str(check["op"])
        target = check.get("target")
        actual = _measure(measurement, metric)
        status, detail = _compare(op, actual, target)
        results.append(
            {
                "metric": metric,
                "op": op,
                "target": target,
                "actual": actual,
                "status": status,
                "provenance": check.get("provenance", "model_default"),
                "reason": check.get("reason"),
                "detail": detail,
            }
        )
    return results


def _compare(op: str, actual: object, target: object) -> tuple[str, str]:
    if actual is None:
        return "unasserted", "not measured"
    if op == "eq":
        ok = bool(actual) == bool(target) if isinstance(target, bool) else actual == target
    elif op == "lt":
        ok = float(actual) < float(target)
    elif op == "lte":
        ok = float(actual) <= float(target)
    elif op == "gt":
        ok = float(actual) > float(target)
    elif op == "gte":
        ok = float(actual) >= float(target)
    elif op == "approx":
        ok = abs(float(actual) - float(target)) <= _TOLERANCE * max(abs(float(target)), 1.0)
    else:
        raise ValueError(f"unsupported comparison: {op!r}")
    return ("pass" if ok else "fail"), f"{actual} {op} {target}"
