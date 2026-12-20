"""Hexide phase profile."""

import time

from atm_bd.profile import CoreProfile


class PhaseProfile(CoreProfile):
    """Use the framework defaults for install and phase lifecycle."""

    container_stage = "wave"

    def queue_warnings(self, ctx):
        from .simple_cron import BUDGET_S, plan_assignments

        assert ctx.config is not None
        repo, phase = ctx.beads_repo, ctx.config.phase
        envelope = {"team": ctx.team, "caller": {"identity": ctx.identity}}
        _, skips = plan_assignments(
            envelope, repo, phase, time.monotonic() + BUDGET_S, ctx.profile
        )
        return [skip["body"] for skip in skips]
