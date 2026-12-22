"""Project-specific numeric checks. Never treat a missing measurement as a pass."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mcp" / "kicad-quality"))
from quality_core import digest, local_path, number, read_json

# Projects set their own limits and may require multiple cases per domain.
DOMAINS = {"spice": "Works", "assembly": "Fits", "return_path": "Craft"}


def project_gate(review, board, plan):
    sha = digest(board)
    checks = [
        dict(
            pillar="Builds",
            name=name,
            status="PASS" if review[name]["clean"] else "FAIL",
        )
        for name in ("erc", "drc")
    ]
    pending = set(DOMAINS)
    if plan:
        specs = read_json(plan)["checks"]
        if not isinstance(specs, dict):
            raise ValueError("checks must be an object keyed by measurement name")
        for key, rule in specs.items():
            domain = rule["domain"]
            lower, upper = rule.get("min"), rule.get("max")
            unit = rule["unit"]
            if (
                set(rule) - {"domain", "file", "unit", "min", "max"}
                or not key.strip()
                or not isinstance(unit, str)
                or not unit.strip()
                or not any(k in rule for k in ("min", "max"))
                or any(not number(rule[k]) for k in ("min", "max") if k in rule)
                or (lower is not None and upper is not None and lower > upper)
            ):
                raise ValueError(f"Invalid measurement limits: {key}")
            row = dict(pillar=DOMAINS[domain], name=key, rule=rule, status="BLOCKED")
            checks.append(row)
            pending.discard(domain)
            try:
                path = local_path(plan.parent, rule["file"])
                evidence = read_json(path)
            except FileNotFoundError:
                row["reason"] = "missing evidence"
                continue
            row["evidence_sha256"] = digest(path)
            if evidence["board_sha256"] != sha:
                row["reason"] = "different board revision"
                continue
            sample = evidence["measurements"].get(key)
            if sample is None:
                row["reason"] = "missing measurement"
                continue
            value = sample["value"]
            if not number(value) or sample["unit"] != unit:
                raise ValueError(f"Bad value or unit: {key}")
            row["value"] = value
            ok = (lower is None or value >= lower) and (upper is None or value <= upper)
            row["status"] = "PASS" if ok else "FAIL"
    for domain in sorted(pending):
        checks.append(
            dict(
                pillar=DOMAINS[domain],
                name=domain,
                status="BLOCKED",
                reason="no checks specified",
            )
        )
    states = {c["status"] for c in checks}
    status = (
        "BLOCKED" if "BLOCKED" in states else "FAIL" if "FAIL" in states else "PASS"
    )
    return dict(
        scope="project",
        board_sha256=sha,
        status=status,
        checks=checks,
        release_allowed=False,
    )
