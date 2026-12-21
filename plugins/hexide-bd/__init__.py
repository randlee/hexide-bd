"""Hexide phase profile."""

import time
from typing import ClassVar

from atm_bd.profile import CoreProfile


def _review_modes(checks):
    from .plan_modes import check_review_modes

    return check_review_modes(checks)


class PhaseProfile(CoreProfile):
    """Use the framework defaults for install and phase lifecycle."""

    container_stage = "wave"
    plan_checks: ClassVar[dict] = {"review-modes": _review_modes}

    def queue_warnings(self, ctx):
        from .simple_cron import BUDGET_S, plan_assignments

        assert ctx.config is not None
        repo, phase = ctx.beads_repo, ctx.config.phase
        envelope = {"team": ctx.team, "caller": {"identity": ctx.identity}}
        _, skips = plan_assignments(
            envelope, repo, phase, time.monotonic() + BUDGET_S, ctx.profile
        )
        return [skip["body"] for skip in skips]
