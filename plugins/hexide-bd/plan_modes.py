"""Review mode per wave, checked by `atm-bd verify` through PhaseProfile.plan_checks.

Rand (15 Dec): "conservative is used on last round or two to allow phase to close.
aggressive on first round (possibly 2 when 3+ are planned)."
Rand (21 Dec): "aggressive encourages refactoring, which should be done on the first
couple waves.  Normal focuses on bugs and conservative just on changes."
"""

from __future__ import annotations

import tomllib

MODES = ("aggressive", "normal", "conservative")


def plan_waves(checks) -> tuple[list[dict] | None, list[str]]:
    """The [[waves]] of docs/plans/phase-<x>/plan.toml; None when the phase has no plan.toml (hot-fix)."""
    path = checks.repo / "docs" / "plans" / f"phase-{checks.phase}" / "plan.toml"
    if not path.is_file():
        return None, []
    try:
        waves = tomllib.loads(path.read_text(encoding="utf-8")).get("waves")
    except (OSError, tomllib.TOMLDecodeError) as error:
        return None, [f"{path}: cannot read plan.toml: {error}"]
    if not isinstance(waves, list) or not waves:
        return None, [f"{path}: list every planned wave as [[waves]] with n and mode"]
    return waves, []


def check_review_modes(checks) -> list[str]:
    waves, issues = plan_waves(checks)
    if waves is None:
        return issues
    plan = f"docs/plans/phase-{checks.phase}/plan.toml"
    planned: dict[int, str] = {}
    for wave in waves:
        n, mode = wave.get("n"), wave.get("mode")
        if not isinstance(n, int) or mode not in MODES:
            issues.append(f"{plan}: wave {n!r} needs integer n and mode aggressive, normal or conservative")
            continue
        planned[n] = mode
    if issues:
        return issues
    last = max(planned)
    for n, mode in sorted(planned.items()):
        if mode == "aggressive" and (n > 2 or (n == 2 and len(planned) < 3)):
            issues.append(
                f"{plan}: wave {n} is aggressive; aggressive (refactoring) is for wave 1, "
                "and wave 2 only when 3+ waves are planned"
            )
    if planned[last] != "conservative":
        issues.append(f"{plan}: last planned wave {last} is {planned[last]}; it must be conservative")
    for bead in checks.beads:
        meta = bead.get("metadata") or {}
        if not meta.get("wave_end_role") or "mode" not in meta:
            continue
        try:
            n = int(meta.get("wave"))
        except (TypeError, ValueError):
            continue
        want = planned.get(n, "conservative")
        if meta["mode"] != want:
            where = f"planned as {want}" if n in planned else "beyond the plan, so conservative"
            issues.append(f"{bead.get('id')}: wave-end mode {meta['mode']} but wave {n} is {where}")
    return issues
