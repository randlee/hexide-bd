"""Review mode per wave, checked by `atm-bd verify` through PhaseProfile.plan_checks (plan check C18)."""

from __future__ import annotations

import tomllib
from typing import Literal

from pydantic import BaseModel, ValidationError


class Wave(BaseModel):
    n: int
    mode: Literal["aggressive", "normal", "conservative"]


class _Plan(BaseModel):
    waves: list[Wave] | None = None


def check_review_modes(checks) -> list[str]:
    plan = f"docs/plans/phase-{checks.phase}/plan.toml"
    path = checks.repo / plan
    if not path.is_file():
        return []
    try:
        waves = _Plan.model_validate(tomllib.loads(path.read_text(encoding="utf-8"))).waves
    except (OSError, tomllib.TOMLDecodeError, ValidationError) as error:
        return [f"{plan}: [[waves]] needs integer n and mode aggressive, normal or conservative: {error}"]
    if not waves:
        return []
    issues: list[str] = []
    planned: dict[int, str] = {}
    for wave in waves:
        if wave.n in planned:
            issues.append(f"{plan}: wave {wave.n} is listed twice")
        planned[wave.n] = wave.mode
    for n, mode in sorted(planned.items()):
        if mode == "aggressive" and (n > 2 or (n == 2 and len(planned) < 3)):
            issues.append(
                f"{plan}: wave {n} is aggressive; aggressive is for wave 1, and wave 2 only when 3+ waves are planned"
            )
    last = max(planned)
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
        if n in planned and meta["mode"] != planned[n]:
            issues.append(f"{bead.get('id')}: wave-end mode {meta['mode']} but wave {n} is planned as {planned[n]}")
    return issues
