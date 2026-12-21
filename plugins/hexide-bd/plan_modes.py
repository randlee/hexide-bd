"""Review mode per wave (plan check C18), run by `atm-bd verify` as PhaseProfile.plan_checks."""

import tomllib
from typing import Literal

from pydantic import BaseModel, ValidationError


class Wave(BaseModel):
    n: int
    mode: Literal["aggressive", "normal", "conservative"]


class Plan(BaseModel):
    waves: list[Wave] = []


def check_review_modes(checks) -> list[str]:
    path = checks.repo / f"docs/plans/phase-{checks.phase}/plan.toml"
    try:
        waves = (
            Plan.model_validate(tomllib.loads(path.read_text())).waves
            if path.is_file()
            else []
        )
    except (OSError, tomllib.TOMLDecodeError, ValidationError) as error:
        return [
            f"{path.name}: [[waves]] needs integer n and mode aggressive, normal or conservative: {error}"
        ]
    planned = {w.n: w.mode for w in waves}
    issues = [
        f"plan.toml: wave {n} is listed twice"
        for n in sorted(planned)
        if [w.n for w in waves].count(n) > 1
    ]
    issues += [
        f"plan.toml: wave {n} is aggressive; aggressive is for wave 1, and wave 2 only when 3+ waves are planned"
        for n, m in sorted(planned.items())
        if m == "aggressive" and (n > 2 or (n == 2 and len(planned) < 3))
    ]
    if planned and planned[last := max(planned)] != "conservative":
        issues.append(
            f"plan.toml: last planned wave {last} is {planned[last]}; it must be conservative"
        )
    for bead in checks.beads:
        meta = bead.get("metadata") or {}
        want = (
            planned.get(int(meta["wave"]))
            if meta.get("wave_end_role") and str(meta.get("wave", "")).isdigit()
            else None
        )
        if want and meta.get("mode") not in (None, want):
            issues.append(
                f"{bead.get('id')}: wave-end mode {meta['mode']} but wave {meta['wave']} is planned as {want}"
            )
    return issues
