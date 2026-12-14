"""Conservative geometry preflight. Never a manufacturing release authority."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

MAX_CONFLICTS = 200
# One picometre in sheet coordinates. Treat round-off at a closed boundary
# conservatively in both the X sweep and the final distance comparison.
ROUNDING_MM = 1e-9
PAIRS = {
    "schematic": {frozenset(p) for p in [
        ("body", "body"), ("text", "text"), ("text", "body"), ("text", "wire")
    ]},
    "pcb": {frozenset(p) for p in [
        ("body", "body"), ("courtyard", "courtyard"), ("text", "text"),
        ("text", "body"), ("text", "silk"), ("text", "mask"), ("silk", "silk"),
        ("silk", "mask"), ("body", "keepout"), ("courtyard", "keepout")
    ]},
}
KINDS = {domain: set().union(*pairs) for domain, pairs in PAIRS.items()}
REQUIRED = {
    "schematic": {"symbols", "fields", "labels", "pin_text", "free_text", "wires", "sheet_graphics"},
    "pcb": {"bodies", "courtyards", "footprint_text", "board_text", "silkscreen", "mask_openings", "keepouts"},
}


def local_path(root: Path, value: str) -> Path:
    """Resolve paths including symlinks, while containing access in one project."""
    if not isinstance(value, str) or not value:
        raise ValueError("path must be a non-empty string")
    root = root.resolve(strict=True)
    p = (root / value).resolve(strict=True)
    if not p.is_relative_to(root) or not p.is_file():
        raise ValueError("path must be a regular file inside project root")
    return p


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def fingerprint(root: Path, paths: list[str]) -> dict:
    if not paths:
        raise ValueError("at least one input file is required")
    result = {}
    for name in paths:
        p = local_path(root, name)
        result[p.relative_to(root.resolve()).as_posix()] = digest(p)
    return result


def read_json(path: Path, *, max_bytes: int | None = 16 * 1024 * 1024) -> dict:
    if max_bytes is not None and path.stat().st_size > max_bytes:
        raise ValueError(f"JSON exceeds {max_bytes} bytes")
    def reject_constant(value):
        raise ValueError(f"non-finite JSON value: {value}")
    def unique_pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError(f"duplicate JSON key: {key}")
            result[key] = value
        return result
    with path.open(encoding="utf-8-sig") as stream:
        value = json.load(stream, parse_constant=reject_constant, object_pairs_hook=unique_pairs)
    if not isinstance(value, dict):
        raise ValueError("JSON root must be an object")
    return value


def number(value) -> bool:
    try:
        return type(value) in (int, float) and math.isfinite(value)
    except OverflowError:
        return False


def audit(root: Path, data: dict) -> dict:
    """Audit caller-supplied conservative envelopes; fail closed on unknowns."""
    errors, conflicts = [], []
    base = {"release_allowed": False,
            "scope": "caller-supplied envelopes only; no native extraction or electrical/visual sign-off"}
    if type(data.get("schema_version")) is not int or data.get("schema_version") != 1 or data.get("units") != "mm":
        errors.append("schema_version must be 1 and units must be mm")
    if data.get("geometry_source") != "verified_conservative_envelopes":
        errors.append("geometry must enclose actual rendered shapes, not center/character estimates")
    sources = data.get("sources")
    if not isinstance(sources, dict) or not sources:
        errors.append("non-empty sources SHA-256 map is required")
    else:
        for name, expected in sources.items():
            try:
                if not isinstance(expected, str) or len(expected) != 64 or digest(local_path(root, name)) != expected:
                    errors.append(f"source changed or hash invalid: {name}")
            except (OSError, ValueError, RuntimeError) as exc:
                errors.append(f"source unavailable: {name}: {exc}")
    spaces = data.get("spaces")
    if not isinstance(spaces, list) or not spaces or any(not isinstance(s, str) or not s for s in spaces):
        errors.append("spaces must list every sheet-instance or PCB side to be checked")
        spaces = []
    if len(set(spaces)) != len(spaces):
        errors.append("duplicate space IDs")
    gap = data.get("clearance_mm")
    if not number(gap) or gap < 0:
        errors.append("clearance_mm must be a finite non-negative number")
    objects = data.get("objects")
    if not isinstance(objects, list) or not objects:
        errors.append("non-empty object list required")
        objects = []
    if len(objects) > 10000:
        errors.append("object limit exceeded; use a spatial-index implementation for larger designs")
    ids, by_space = set(), {s: [] for s in spaces}
    for obj in objects:
        if not isinstance(obj, dict):
            errors.append("object entry must be a mapping")
            continue
        oid = obj.get("id")
        if not isinstance(oid, str) or not oid or oid in ids:
            errors.append("object IDs must be non-empty and unique")
        else:
            ids.add(oid)
        space = obj.get("space")
        if not isinstance(space, str) or space not in by_space:
            errors.append(f"unlisted space: {oid}")
        else:
            by_space[space].append(obj)
        box = obj.get("bbox")
        if (not isinstance(box, list) or len(box) != 4 or
                not all(number(n) for n in box) or box[0] > box[2] or box[1] > box[3]):
            errors.append(f"invalid bbox: {oid}")
    coverage = data.get("coverage")
    if not isinstance(coverage, dict):
        errors.append("coverage mapping is required")
        coverage = {}
    if set(coverage) != set(spaces):
        errors.append("coverage must match the complete spaces list")
    for space in spaces:
        c = coverage.get(space, {})
        if not isinstance(c, dict):
            errors.append(f"invalid coverage: {space}")
            continue
        domain = c.get("domain")
        if not isinstance(domain, str) or domain not in REQUIRED:
            errors.append(f"unsupported domain: {space}")
            continue
        for obj in by_space[space]:
            kind = obj.get("kind")
            if not isinstance(kind, str) or kind not in KINDS[domain]:
                errors.append(f"unsupported {domain} object kind: {obj.get('id')}")
        if c.get("complete") is not True or c.get("unknowns") != []:
            errors.append(f"incomplete or unknown geometry: {space}")
        categories = c.get("categories")
        if (not isinstance(categories, list) or any(not isinstance(x, str) for x in categories)
                or not REQUIRED[domain].issubset(categories)):
            errors.append(f"missing coverage categories: {space}")
        count = c.get("expected_count")
        if type(count) is not int or count < 1 or count != len(by_space[space]):
            errors.append(f"object count mismatch or empty space: {space}")
        expected_ids = c.get("expected_ids")
        actual_ids = [o.get("id") for o in by_space[space]]
        if (not isinstance(expected_ids, list) or any(not isinstance(x, str) for x in expected_ids)
                or len(set(expected_ids)) != len(expected_ids)
                or sorted(expected_ids) != sorted(x for x in actual_ids if isinstance(x, str))):
            errors.append(f"object inventory mismatch: {space}")
    if errors:
        return {**base, "status": "BLOCKED", "geometry_clear": False,
                "errors": errors, "conflicts": [], "checked_pairs": 0}
    checked = 0
    limit = gap + ROUNDING_MM
    for space, items in by_space.items():
        domain = coverage[space]["domain"]
        # Sweep along X; conservatively closed boxes (touching is a conflict).
        ordered = sorted(items, key=lambda o: o["bbox"][0])
        for i, a in enumerate(ordered):
            for j in range(i + 1, len(ordered)):
                b = ordered[j]
                if b["bbox"][0] - a["bbox"][2] > limit:
                    break
                if frozenset((a["kind"], b["kind"])) not in PAIRS[domain]:
                    continue
                checked += 1
                aa, bb = a["bbox"], b["bbox"]
                dx = max(aa[0] - bb[2], bb[0] - aa[2], 0)
                dy = max(aa[1] - bb[3], bb[1] - aa[3], 0)
                distance = math.hypot(dx, dy)
                if distance <= limit:
                    if len(conflicts) == MAX_CONFLICTS:
                        return {**base, "status": "BLOCKED", "geometry_clear": False,
                                "errors": [], "conflicts": conflicts, "conflicts_truncated": True,
                                "checked_pairs": checked}
                    conflicts.append({"a": a["id"], "b": b["id"], "space": space,
                                      "kinds": [a["kind"], b["kind"]],
                                      "bbox_a": aa, "bbox_b": bb,
                                      "bbox_distance_mm": round(distance, 6)})
    return {**base, "status": "BLOCKED" if conflicts else "GEOMETRY_PREFLIGHT_CLEAR",
            "geometry_clear": not conflicts, "errors": [], "conflicts": conflicts,
            "checked_pairs": checked}
